// Enumerates legal per-slot actions from a Showdown request (doubles or singles)
// and serialises a combination back into a choice string.

const FOE_TARGETS = new Set(['normal', 'any', 'adjacentFoe']);
const ALLY_TARGETS = new Set(['adjacentAlly']);
const ALLY_OR_SELF = new Set(['adjacentAllyOrSelf']);

/** Actions for one active slot. Returns [{kind:'move', moveIdx, id, target, mega}, {kind:'switch', idx}, {kind:'pass'}] */
function slotActions(request, slot, gameType) {
  const active = request.active[slot];
  const side = request.side;
  const me = side.pokemon[slot];
  const out = [];
  if (!me || me.condition.endsWith(' fnt') || me.commanding) return [{ kind: 'pass' }];
  const doubles = gameType === 'doubles';
  if (active) {
    const moves = active.moves.map((m, i) => ({ ...m, i }))
      .filter(m => !m.disabled && (m.pp === undefined || m.pp > 0 || m.maxpp === undefined));
    const usable = moves.length ? moves : [{ id: 'struggle', target: 'randomNormal', i: 0 }];
    const megaOptions = active.canMegaEvo || active.canMegaEvoX || active.canMegaEvoY ? [false, true] : [false];
    for (const m of usable) {
      let targets = [null];
      if (doubles && !active.maxMoves) {
        if (FOE_TARGETS.has(m.target)) targets = [1, 2];
        else if (ALLY_TARGETS.has(m.target)) targets = [slot === 0 ? -2 : -1];
        else if (ALLY_OR_SELF.has(m.target)) targets = [-(slot + 1), slot === 0 ? -2 : -1];
      }
      for (const t of targets) for (const mega of megaOptions) {
        out.push({ kind: 'move', moveIdx: m.i + 1, id: m.id, target: t, mega, moveTarget: m.target });
      }
    }
    if (!active.trapped && !active.maybeTrapped) out.push(...switchActions(side));
  }
  return out.length ? out : [{ kind: 'pass' }];
}

function switchActions(side) {
  const out = [];
  side.pokemon.forEach((p, i) => {
    if (!p.active && !p.condition.endsWith(' fnt') && !p.reviving) out.push({ kind: 'switch', idx: i + 1 });
  });
  return out;
}

function actionToString(a) {
  if (a.kind === 'pass') return 'pass';
  if (a.kind === 'switch') return `switch ${a.idx}`;
  let s = `move ${a.moveIdx}`;
  if (a.target !== null && a.target !== undefined) s += ` ${a.target}`;
  if (a.mega) s += ' mega';
  return s;
}

/** All legal joint actions for the side. Returns arrays of per-slot actions. */
function jointActions(request, gameType) {
  if (request.forceSwitch) {
    const bench = switchActions(request.side);
    const forced = request.forceSwitch.filter(Boolean).length;
    const need = Math.min(bench.length, forced);
    const per = request.forceSwitch.map(must => (must ? (need < forced ? [...bench, { kind: 'pass' }] : bench) : [{ kind: 'pass' }]));
    const combos = combine(per, true).filter(c => c.filter(a => a.kind === 'switch').length === need);
    return combos.length ? combos : [request.forceSwitch.map(() => ({ kind: 'pass' }))];
  }
  if (!request.active) return [[{ kind: 'pass' }]];
  const per = request.active.map((_, slot) => slotActions(request, slot, gameType));
  return combine(per, false);
}

function combine(per, forced) {
  let combos = [[]];
  for (const opts of per) {
    const next = [];
    for (const c of combos) for (const o of opts) next.push([...c, o]);
    combos = next;
  }
  const valid = combos.filter(c => {
    const sw = c.filter(a => a.kind === 'switch').map(a => a.idx);
    if (new Set(sw).size !== sw.length) return false;
    if (c.filter(a => a.mega).length > 1) return false;
    return true;
  });
  if (forced) {
    // if fewer bench mons than forced slots, allow pass for the remainder
    return valid.length ? valid : [per.map(() => ({ kind: 'pass' }))];
  }
  return valid;
}

/** Mega Evolving at the first opportunity is standard play: drop options that hold it back. */
function preferMega(options) {
  const withMega = options.filter(j => j.some(a => a.mega));
  return withMega.length ? withMega : options;
}

function jointToString(joint) {
  return joint.map(actionToString).join(', ');
}

module.exports = { slotActions, jointActions, jointToString, actionToString, switchActions, preferMega };
