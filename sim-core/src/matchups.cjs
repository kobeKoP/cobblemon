// Static matchup matrix between two lists of sets using @smogon/calc (level 50, doubles field).
const { Dex, Teams } = require('pokemon-showdown');
const { calculate, Pokemon, Move, Field } = require('@smogon/calc');
const { gen } = require('./calc.cjs');

function battleForm(set) {
  const item = Dex.items.get(set.item);
  const sp = Dex.species.get(set.species);
  if (item.megaStone && item.megaStone[sp.name]) return Dex.species.get(item.megaStone[sp.name]);
  if (item.megaStone && typeof item.megaStone === 'string') return Dex.species.get(item.megaStone);
  return sp;
}

function toMon(set) {
  const form = battleForm(set);
  const ability = form.isMega ? form.abilities[0] : (set.ability || form.abilities[0]);
  try {
    return new Pokemon(gen, form.name, {
      level: 50, ability, item: set.item || undefined, nature: set.nature || 'Serious',
      evs: set.evs, ivs: set.ivs, moves: set.moves,
    });
  } catch (e) {
    return null;
  }
}

function bestHit(att, def, set, field) {
  let best = 0, bestMove = null;
  for (const m of set.moves) {
    try {
      const move = new Move(gen, Dex.moves.get(m).name);
      if (move.category === 'Status') continue;
      const r = calculate(gen, att, def, move, field);
      let d = r.damage;
      if (typeof d === 'number') d = [d];
      if (Array.isArray(d[0])) d = d[0].map((_, i) => d.reduce((s, hit) => s + hit[i], 0)); // multi-hit: [hits][rolls]
      const avg = d.reduce((s, v) => s + v, 0) / d.length;
      const acc = move.accuracy === true || move.accuracy === undefined ? 1 : (Dex.moves.get(m).accuracy === true ? 1 : Dex.moves.get(m).accuracy / 100);
      const frac = (avg / def.maxHP()) * acc;
      if (frac > best) { best = frac; bestMove = Dex.moves.get(m).name; }
    } catch (e) { /* unsupported move in calc */ }
  }
  return { frac: best, move: bestMove };
}

/** teams are paste strings. Returns off[i][j] = best fraction of B_j's max HP that A_i removes per hit. */
function matchups(teamA, teamB) {
  const A = Teams.import(teamA), B = Teams.import(teamB);
  const field = new Field({ gameType: 'Doubles' });
  const monsA = A.map(toMon), monsB = B.map(toMon);
  const off = [], def = [], offMove = [], defMove = [];
  for (let i = 0; i < A.length; i++) {
    off.push([]); def.push([]); offMove.push([]); defMove.push([]);
    for (let j = 0; j < B.length; j++) {
      const o = monsA[i] && monsB[j] ? bestHit(monsA[i], monsB[j], A[i], field) : { frac: 0, move: null };
      const d = monsA[i] && monsB[j] ? bestHit(monsB[j], monsA[i], B[j], field) : { frac: 0, move: null };
      off[i].push(o.frac); offMove[i].push(o.move); def[i].push(d.frac); defMove[i].push(d.move);
    }
  }
  const speed = mons => mons.map(m => (m ? m.stats.spe : 0));
  return {
    off, def, offMove, defMove, speedA: speed(monsA), speedB: speed(monsB),
    namesA: A.map(s => battleForm(s).name), namesB: B.map(s => battleForm(s).name),
  };
}

module.exports = { matchups, battleForm };
