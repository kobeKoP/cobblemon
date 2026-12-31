// Greedy one-turn heuristic agent. Baseline only: it sees true opposing sets (omniscient)
// and scores each joint action by expected damage + simple status-move heuristics.
const { jointActions, preferMega } = require('../choices.cjs');
const { damageFraction } = require('../calc.cjs');

const PROTECT = new Set(['protect', 'detect', 'spikyshield', 'kingsshield', 'banefulbunker', 'silktrap', 'burningbulwark', 'obstruct', 'maxguard']);
const REDIRECT = new Set(['followme', 'ragepowder', 'spotlight']);
const SLEEP = new Set(['spore', 'sleeppowder', 'hypnosis', 'yawn', 'darkvoid', 'lovelykiss', 'sing', 'grasswhistle']);

const REDIRECT_ABILITY = { Electric: 'lightningrod', Water: 'stormdrain' };
const ABSORB = {
  Electric: ['lightningrod', 'voltabsorb', 'motordrive'], Water: ['stormdrain', 'waterabsorb', 'dryskin'],
  Grass: ['sapsipper'], Fire: ['flashfire', 'wellbakedbody'], Ground: ['eartheater'],
};

// fraction of my side's remaining Pokémon that are slower than the opposing actives' average
function slowerShare(me, foe) {
  const foeSpe = teamSpeed(foe);
  const mine = me.pokemon.filter(p => !p.fainted && p.hp > 0 && (p.isActive || p.position < 4));
  if (!mine.length || !foeSpe) return 0;
  return mine.filter(p => p.getStat('spe', false, true) < foeSpe).length / mine.length;
}

function foeOf(battle, sideId) { return battle.sides[sideId === 'p1' ? 1 : 0]; }

function activeAt(side, loc, ownSide, slot) {
  if (loc === null || loc === undefined) return null;
  if (loc > 0) return side.active[loc - 1] || null;
  return ownSide.active[-loc - 1] || null;
}

function threatTo(battle, mon, foeSide) {
  // max fraction of mon's HP any foe can remove with one move
  let worst = 0;
  for (const f of foeSide.active) {
    if (!f || f.fainted) continue;
    for (const ms of f.moveSlots) {
      const { frac } = damageFraction(battle, f, mon, ms.id);
      worst = Math.max(worst, frac);
    }
  }
  return worst;
}

// Would this status move do anything to target t? (type/ability/item immunity, already statused, sleep clause,
// Misty Terrain / Safeguard). The engine would just print "It doesn't affect..." - the heuristic must know that.
function statusWorks(battle, user, t, move) {
  if (!t || t.fainted) return false;
  if (t.side !== user.side) {
    if (t.hasAbility?.('goodasgold') || t.hasAbility?.('magicbounce')) return false;
    if (t.side.sideConditions.safeguard && (move.status || move.volatileStatus === 'confusion')) return false;
  }
  if (move.flags?.powder && (t.hasType('Grass') || t.hasAbility?.('overcoat') || t.hasItem?.('safetygoggles'))) return false;
  if (move.ignoreImmunity === false && !t.runImmunity(move.type)) return false;     // Thunder Wave into Ground
  if (move.status) {
    if (t.status) return false;
    if (!t.runStatusImmunity(move.status)) return false;                               // Toxic into Poison/Steel, Will-O-Wisp into Fire...
    if (t.hasAbility?.(['purifyingsalt', 'comatose'])) return false;
    const ABIL = { par: ['limber'], brn: ['waterveil', 'waterbubble', 'thermalexchange'], psn: ['immunity', 'pastelveil'],
      tox: ['immunity', 'pastelveil'], frz: ['magmaarmor'], slp: ['insomnia', 'vitalspirit', 'sweetveil'] };
    if (t.hasAbility?.(ABIL[move.status] || [])) return false;
    if (t.hasAbility?.('leafguard') && ['sunnyday', 'desolateland'].includes(battle.field.effectiveWeather?.())) return false;
    if (t.hasAbility?.('shieldsdown') && t.species.forme !== 'Core') return false;
    if (t.hasType('Grass') && [t, ...t.alliesAndSelf?.() || []].some(x => x?.hasAbility?.('flowerveil'))) return false;
    if (move.status === 'slp' && (t.hasAbility?.(['insomnia', 'vitalspirit', 'sweetveil']) ||
        t.side.pokemon.some(p => p !== t && p.status === 'slp' && p.statusState?.source && p.statusState.source.side !== t.side))) return false; // sleep clause
    if (battle.field.terrain === 'mistyterrain' && t.isGrounded()) return false;
    if (move.status === 'slp' && battle.field.terrain === 'electricterrain' && t.isGrounded()) return false;
  }
  if (move.volatileStatus && t.volatiles[move.volatileStatus]) return false;               // already taunted / encored / confused
  if (move.volatileStatus === 'taunt' && t.hasAbility?.(['oblivious', 'aromaveil'])) return false;
  return true;
}

// Fake Out's flinch: not into a Ghost (immune), Inner Focus, Shield Dust or Covert Cloak
function flinchWorks(t) {
  if (!t || t.fainted) return false;
  if (!t.runImmunity('Normal')) return false;
  return !(t.hasAbility?.(['innerfocus', 'shielddust']) || t.hasItem?.('covertcloak'));
}

function teamSpeed(side) {
  const mons = side.active.filter(p => p && !p.fainted);
  return mons.length ? mons.reduce((s, p) => s + p.getStat('spe', false, true), 0) / mons.length : 0;
}

class GreedyAgent {
  constructor(prng, opts = {}) { this.prng = prng; this.name = 'greedy'; this.epsilon = opts.epsilon ?? 0.05; }

  teamPreview(battle, sideId, request) {
    const me = battle.getSide(sideId), foe = foeOf(battle, sideId);
    const scores = me.pokemon.map((p, i) => {
      let s = 0;
      for (const f of foe.pokemon) {
        let off = 0, def = 0;
        for (const ms of p.moveSlots) off = Math.max(off, Math.min(1, damageFraction(battle, p, f, ms.id).frac));
        for (const ms of f.moveSlots) def = Math.max(def, Math.min(1, damageFraction(battle, f, p, ms.id).frac));
        s += off - def;
      }
      return { i: i + 1, s: s + this.prng.next() * 0.1 };
    });
    scores.sort((a, b) => b.s - a.s);
    return `team ${scores.map(x => x.i).join('')}`;
  }

  scoreSlot(battle, sideId, slot, a, ctx) {
    const me = battle.getSide(sideId), foe = foeOf(battle, sideId);
    const mon = me.active[slot];
    if (a.kind === 'pass') return 0;
    if (a.kind === 'switch') return 0.05 + (ctx.threat[slot] > 0.9 ? 0.15 : 0);
    const move = battle.dex.moves.get(a.id);
    let v = 0;
    if (move.category !== 'Status') {
      let targets;
      if (move.target === 'allAdjacentFoes') targets = foe.active.filter(Boolean);
      else if (move.target === 'allAdjacent') targets = [...foe.active.filter(Boolean)];
      else {
        let t0 = activeAt(foe, a.target, me, slot) || foe.active.find(p => p && !p.fainted);
        // Lightning Rod / Storm Drain pull single-target moves of their type
        const rod = REDIRECT_ABILITY[move.type];
        if (rod && t0 && t0.side !== me) {
          const puller = foe.active.find(p => p && !p.fainted && p.ability === rod);
          if (puller && !['stalwart', 'propellertail'].includes(mon.ability)) t0 = puller;
        }
        targets = [t0].filter(Boolean);
      }
      for (const t of targets) {
        if (t.fainted) continue;
        if ((ABSORB[move.type] || []).includes(t.ability) && t.side !== me) { v -= 0.4; continue; } // heals/boosts them
        const { frac, koChance } = damageFraction(battle, mon, t, a.id);
        v += Math.min(frac, 1) + 0.6 * koChance;
        ctx.hits.push({ slot, target: t, ko: koChance });
      }
      if (move.target === 'allAdjacent') {
        const ally = me.active[1 - slot];
        if (ally && !ally.fainted) v -= 1.5 * Math.min(1, damageFraction(battle, mon, ally, a.id).frac);
      }
      const acc = move.accuracy === true ? 1 : move.accuracy / 100;
      v *= acc;
      // Fake Out / First Impression only work on the first action after switching in (Showdown: activeMoveActions)
      if (a.id === 'fakeout' || a.id === 'firstimpression') {
        const t = targets[0];
        v = mon.activeMoveActions === 0 ? v + (a.id === 'fakeout' && flinchWorks(t) ? 0.8 : 0) : -0.5;
      }
      if (move.priority > 0 && v > 0) v += 0.05;
    } else {
      const id = a.id;
      const turnsOut = mon.activeTurns;
      if (PROTECT.has(id)) v = mon.volatiles['stall'] ? 0 : (ctx.threat[slot] > 0.6 ? 0.35 : 0.05);
      else if (id === 'tailwind') v = me.sideConditions.tailwind || battle.field.pseudoWeather.trickroom ? 0 : 0.5 + 0.8 * slowerShare(me, foe);
      else if (id === 'trickroom') {
        const s = slowerShare(me, foe);
        v = battle.field.pseudoWeather.trickroom ? (s < 0.5 ? 0.6 : -1) : (s >= 0.5 ? 0.6 + 1.0 * s : -0.5);
      }
      else if (REDIRECT.has(id)) { const ally = me.active[1 - slot]; v = ally && !ally.fainted ? (ctx.threat[1 - slot] > 0.5 ? 0.4 : 0.1) : -0.3; }
      else if (id === 'helpinghand') { const ally = me.active[1 - slot]; v = ally && !ally.fainted ? 0.3 : -0.3; }
      else if (SLEEP.has(id)) { const t = activeAt(foe, a.target, me, slot) || foe.active.find(p => p && !p.fainted); v = statusWorks(battle, mon, t, move) ? 0.6 : -0.3; }
      else if (move.status) { const t = activeAt(foe, a.target, me, slot) || foe.active.find(p => p && !p.fainted); v = statusWorks(battle, mon, t, move) ? 0.35 : -0.3; }
      else if (move.volatileStatus && move.target !== 'self' && ['normal', 'adjacentFoe', 'any'].includes(move.target)) {
        const t = activeAt(foe, a.target, me, slot) || foe.active.find(p => p && !p.fainted);
        v = statusWorks(battle, mon, t, move) ? 0.15 : -0.3;                       // Taunt, Encore, Confuse Ray...
      }
      else if (move.boosts && move.target === 'self') { v = mon.hp / mon.maxhp > 0.7 && turnsOut < 3 ? 0.35 : 0.05; }
      else if (move.selfSwitch) v = 0.2;
      else if (move.heal || move.flags?.heal) v = mon.hp / mon.maxhp < 0.5 ? 0.4 : 0;
      else if (move.weather || move.terrain) v = battle.field.weather === move.weather || battle.field.terrain === move.terrain ? 0 : 0.3;
      else v = 0.1;
    }
    if (a.mega) v += 0.25;
    return v;
  }

  choose(battle, sideId, request) {
    const options = preferMega(jointActions(request, battle.gameType));
    if (options.length === 1) return options[0];
    if (this.prng.next() < this.epsilon) return options[this.prng.random(options.length)];
    const me = battle.getSide(sideId), foe = foeOf(battle, sideId);
    const threat = me.active.map(p => (p && !p.fainted ? threatTo(battle, p, foe) : 0));
    // score each slot action once, then combine
    const memo = new Map();
    const slotScore = (slot, a) => {
      const key = slot + JSON.stringify(a);
      if (!memo.has(key)) { const ctx = { threat, hits: [] }; memo.set(key, { v: this.scoreSlot(battle, sideId, slot, a, ctx), hits: ctx.hits }); }
      return memo.get(key);
    };
    let best = null, bestV = -Infinity;
    for (const joint of options) {
      let v = 0;
      const koed = new Set();
      joint.forEach((a, slot) => {
        const r = slotScore(slot, a);
        let sv = r.v;
        // discourage overkill on a target the partner already likely KOs
        for (const h of r.hits) if (koed.has(h.target)) sv *= 0.4;
        for (const h of r.hits) if (h.ko > 0.5) koed.add(h.target);
        v += sv;
      });
      if (!Number.isFinite(v)) v = -1;
      v += this.prng.next() * 0.01;
      if (v > bestV) { bestV = v; best = joint; }
    }
    return best || options[0];
  }
}

module.exports = { GreedyAgent, statusWorks, flinchWorks };
