// Interactive battles: a human (p1) against an AI (p2), kept alive in the bridge between calls.
//
// Fairness: the AI always commits its choice for a turn *before* the human's choice is submitted
// (it chooses as soon as its request appears), so it can never read the human's move. Hints for the
// human run on a clone with the AI's pending choice removed, so hints cannot leak the AI's move either.
const { Battle } = require('pokemon-showdown');
const { toPacked } = require('./runner.cjs');
const { slotActions, switchActions, actionToString } = require('./choices.cjs');
const { makeAgent } = require('./agents/index.cjs');
const { AgentPRNG } = require('./prng.cjs');

const sessions = new Map();
let nextId = 1;

function start({ format, teamA, teamB, agent, seed }) {
  const sd = (seed >>> 0) || Math.floor(Math.random() * 1e9);
  const s = { id: String(nextId++), logIndex: 0, error: null, agentSpec: agent || 'greedy' };
  const battle = new Battle({
    formatid: format,
    seed: [sd & 0xffff, (sd >>> 16) & 0xffff, 0x2468, 0x1357],
    send: (type, data) => {
      if (type === 'sideupdate' && typeof data === 'string' && data.startsWith('p1') && data.includes('|error|')) {
        s.error = data.split('|error|')[1];
      }
    },
  });
  battle.setPlayer('p1', { name: 'You', team: toPacked(teamA, format) });
  battle.setPlayer('p2', { name: 'AI', team: toPacked(teamB, format) });
  s.battle = battle;
  s.ai = makeAgent(s.agentSpec, new AgentPRNG(sd * 2 + 7));
  sessions.set(s.id, s);
  advance(s);
  return view(s);
}

function pending(side) {
  const r = side.activeRequest;
  return r && !r.wait && !side.isChoiceDone() ? r : null;
}

// Let the AI act whenever it has an open request; stop when the human must decide or the battle ends.
function advance(s) {
  const b = s.battle;
  for (let guard = 0; guard < 50 && !b.ended; guard++) {
    const r2 = pending(b.p2);
    if (r2) {
      let choice;
      try {
        choice = r2.teamPreview ? s.ai.teamPreview(b, 'p2', r2) : require('./choices.cjs').jointToString(s.ai.choose(b, 'p2', r2));
      } catch (e) {
        console.error(`[interactive] AI error turn ${b.turn}: ${e.message}\n${e.stack}`);
        choice = require('./runner.cjs').fallbackChoice(b, 'p2', r2);
      }
      if (!b.choose('p2', choice)) { b.p2.clearChoice?.(); b.choose('p2', 'default'); }
      continue;
    }
    break; // AI has nothing to do: either waiting on the human or the turn already resolved
  }
}

function choose({ sid, choice }) {
  const s = get(sid);
  s.error = null;
  const ok = s.battle.choose('p1', choice);
  if (!ok) {
    s.battle.p1.clearChoice?.();
    return { ...view(s), ok: false, error: s.error || `invalid choice: ${choice}` };
  }
  advance(s);
  return view(s);
}

function hint({ sid, agent }) {
  const s = get(sid);
  const b = s.battle;
  const req = pending(b.p1);
  if (!req) return { ok: true, hint: null };
  const c = Battle.fromJSON(JSON.stringify(b.toJSON()));
  c.send = () => {};
  c.p2.clearChoice?.(); // do not let the hint see the AI's committed move
  const a = makeAgent(agent || s.agentSpec, new AgentPRNG(12345));
  let text;
  if (req.teamPreview) text = a.teamPreview(c, 'p1', c.p1.activeRequest);
  else text = require('./choices.cjs').jointToString(a.choose(c, 'p1', c.p1.activeRequest));
  c.destroy();
  return { ok: true, hint: text, label: describeChoice(b, text) };
}

function end({ sid }) {
  const s = sessions.get(sid);
  if (s) { s.battle.destroy(); sessions.delete(sid); }
  return { ok: true };
}

function get(sid) {
  const s = sessions.get(String(sid));
  if (!s) throw new Error('battle session not found (the simulator was restarted) - start a new battle');
  return s;
}

// ---------------------------------------------------------------- views
function monView(p, reveal) {
  const v = {
    name: p.name, species: p.species.name, baseSpecies: p.species.baseSpecies, types: p.getTypes ? p.getTypes() : p.species.types,
    hp: p.hp, maxhp: p.maxhp, status: p.status || '', fainted: !!p.fainted || p.hp <= 0, active: !!p.isActive,
    position: p.position, mega: !!p.species.isMega, level: p.level,
    boosts: p.isActive ? Object.fromEntries(Object.entries(p.boosts).filter(([, x]) => x)) : {},
  };
  if (reveal) {
    v.item = p.getItem().name || '';
    v.ability = p.getAbility().name || '';
    v.moves = p.moveSlots.map(m => ({ id: m.id, name: m.move, pp: m.pp, maxpp: m.maxpp }));
    v.spe = p.getStat('spe', false, true);
  }
  return v;
}

function sideView(side, reveal, battle) {
  const picked = battle.ruleTable.pickedTeamSize || side.pokemon.length;
  const inPreview = !!(side.activeRequest && side.activeRequest.teamPreview) || battle.turn === 0;
  const mons = side.pokemon.map(p => monView(p, reveal));
  return {
    id: side.id, name: side.name,
    active: side.active.map(p => (p ? monView(p, reveal) : null)),
    team: inPreview ? mons : mons.slice(0, picked),
    conditions: Object.fromEntries(Object.entries(side.sideConditions).map(([k, c]) => [k, c.duration || null])),
  };
}

function targetLabel(battle, a, slot) {
  if (a.target === null || a.target === undefined) {
    const t = a.moveTarget;
    if (t === 'allAdjacentFoes') return 'both foes';
    if (t === 'allAdjacent') return 'everyone else (incl. your partner)';
    if (t === 'self' || t === 'allySide' || t === 'allyTeam') return 'your side';
    if (t === 'foeSide') return 'their side';
    if (t === 'all') return 'whole field';
    return '';
  }
  if (a.target > 0) {
    const f = battle.p2.active[a.target - 1];
    return f && !f.fainted ? `${f.species.name} (foe ${a.target === 1 ? 'left' : 'right'})` : `foe ${a.target === 1 ? 'left' : 'right'}`;
  }
  const ally = battle.p1.active[-a.target - 1];
  return ally ? `${ally.species.name} (${-a.target - 1 === slot ? 'self' : 'partner'})` : 'ally';
}

function optionView(battle, a, slot, req) {
  const out = { value: actionToString(a), kind: a.kind };
  if (a.kind === 'move') {
    const mv = battle.dex.moves.get(a.id);
    const rm = req.active[slot].moves.find(m => m.id === a.id) || {};
    Object.assign(out, {
      move: mv.name, type: mv.type, category: mv.category, bp: mv.basePower || 0, pp: rm.pp, maxpp: rm.maxpp,
      desc: mv.shortDesc || '', target: targetLabel(battle, a, slot), mega: !!a.mega, priority: mv.priority,
    });
  } else if (a.kind === 'switch') {
    const p = battle.p1.pokemon[a.idx - 1];
    Object.assign(out, { switchTo: p.species.name, hp: p.hp, maxhp: p.maxhp, status: p.status || '' });
  }
  return out;
}

function requestView(battle) {
  const req = pending(battle.p1);
  if (!req) return null;
  if (req.teamPreview) {
    return { kind: 'preview', pick: battle.ruleTable.pickedTeamSize || req.side.pokemon.length };
  }
  if (req.forceSwitch) {
    const bench = switchActions(req.side);
    return {
      kind: 'switch',
      slots: req.forceSwitch.map((must, slot) => ({
        slot, must: !!must, mon: battle.p1.active[slot] ? battle.p1.active[slot].species.name : null,
        options: must ? [...bench.map(a => optionView(battle, a, slot, req)), ...(bench.length < req.forceSwitch.filter(Boolean).length ? [{ value: 'pass', kind: 'pass' }] : [])]
          : [{ value: 'pass', kind: 'pass' }],
      })),
    };
  }
  return {
    kind: 'move',
    slots: req.active.map((act, slot) => {
      const mon = battle.p1.active[slot];
      const opts = slotActions(req, slot, battle.gameType).map(a => optionView(battle, a, slot, req));
      return { slot, mon: mon ? mon.species.name : null, canMega: !!(act.canMegaEvo || act.canMegaEvoX || act.canMegaEvoY), options: opts };
    }),
  };
}

function view(s) {
  const b = s.battle;
  const lines = b.log.slice(s.logIndex);
  s.logIndex = b.log.length;
  const pw = Object.fromEntries(Object.entries(b.field.pseudoWeather).map(([k, c]) => [k, c.duration || null]));
  return {
    ok: true, sid: s.id, turn: b.turn, ended: b.ended, winner: b.winner === 'You' || b.winner === 'p1' ? 'you' : (b.ended ? (b.winner ? 'ai' : 'tie') : null),
    log: lines,
    request: b.ended ? null : requestView(b),
    me: sideView(b.p1, true, b), foe: sideView(b.p2, true, b),
    field: { weather: b.field.weather || '', weatherTurns: b.field.weatherState?.duration || null, terrain: b.field.terrain || '',
             terrainTurns: b.field.terrainState?.duration || null, pseudo: pw },
  };
}

function describeChoice(battle, text) {
  return text;
}

module.exports = { start, choose, hint, end, sessions };
