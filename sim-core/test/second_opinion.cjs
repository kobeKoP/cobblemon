// "Second opinion": play pro-vs-pro games and, at a random sample of decisions, let a much deeper search
// (the oracle) score the pro AI's choice. Regret = how much worse the pro choice is than the oracle's best
// option, against the oracle's equilibrium opponent mix (units of evaluate(): a full-HP Pokemon = 2.5, win = 100).
// usage: node test/second_opinion.cjs <index.jsonl> <outfile.jsonl> [games=20] [rate=0.25] [shard=0] [shards=1]
const fs = require('fs');
const { runBattle } = require('../src/runner.cjs');
const { SearchAgent, solveZeroSum } = require('../src/agents/search.cjs');
const { jointToString } = require('../src/choices.cjs');
const { AgentPRNG } = require('../src/prng.cjs');

const FORMAT = 'gen9doublescustomgame@@@Standard NatDex,Picked Team Size = 4,Adjust Level = 50,Item Clause = 1,Terastal Clause';
const PRO = { name: 'search', k: 6, kOpp: 5, tactical: true, depth: 1, maxExtra: 6, maxExtraOpp: 4, endgame: true };
const ORACLE = JSON.parse(process.env.ORACLE || '{"k":10,"kOpp":8,"tactical":true,"maxExtra":10,"maxExtraOpp":6,"samples":4,"depth":2,"endgame":true}');
const [indexFile, outFile, gamesS, rateS, shardS, shardsS] = process.argv.slice(2);
const games = +(gamesS || 20), rate = +(rateS || 0.25), shard = +(shardS || 0), shards = +(shardsS || 1);
const rows = fs.readFileSync(indexFile, 'utf8').trim().split('\n').map(JSON.parse);
const out = fs.openSync(outFile, 'a');
const rng = new AgentPRNG(12345 + shard);
const oracle = new SearchAgent(new AgentPRNG(777 + shard), ORACLE);
let current = null, inOracle = false;

const desc = (battle, sd) => battle.getSide(sd).active.map(p => p && !p.fainted ? `${p.name} ${Math.round(100 * p.hp / p.maxhp)}%` : '-').join(' + ');
const orig = SearchAgent.prototype.choose;
SearchAgent.prototype.choose = function (battle, sideId, req) {
  const pick = orig.call(this, battle, sideId, req);
  if (inOracle || this === oracle || rng.next() >= rate) return pick;
  inOracle = true;
  let cap = null;
  SearchAgent.onDecision = d => { cap = d; };
  oracle.extraMine = pick;
  const t0 = Date.now();
  try { oracle.choose(battle, sideId, req); } finally { SearchAgent.onDecision = null; oracle.extraMine = null; inOracle = false; }
  if (!cap) return pick;                       // only one legal option
  const { mine, theirs, M, x } = cap;
  const y = theirs.length > 1 ? solveZeroSum(M[0].map((_, j) => M.map(r => -r[j]))) : [1];
  const val = M.map(r => r.reduce((s, v, j) => s + v * y[j], 0));
  const best = val.indexOf(Math.max(...val));
  const pi = mine.findIndex(m => jointToString(m) === jointToString(pick));
  const rec = {
    ...current, turn: battle.turn, side: sideId, alive: battle.sides.map(s => s.pokemon.filter(p => !p.fainted && p.hp > 0).length).join('v'),
    me: desc(battle, sideId), foe: desc(battle, sideId === 'p1' ? 'p2' : 'p1'),
    pro: jointToString(pick), oracleBest: jointToString(mine[best]),
    oracleMix: mine.map((m, i) => [jointToString(m), +x[i].toFixed(2)]).filter(e => e[1] >= 0.05),
    regret: +(val[best] - val[pi]).toFixed(3), value: +val[best].toFixed(2), agree: x[pi] >= 0.05,
    options: mine.length, ms: Date.now() - t0,
  };
  fs.writeSync(out, JSON.stringify(rec) + '\n');
  return pick;
};

for (let g = shard; g < games; g += shards) {
  const row = rows[(g * 37) % rows.length];
  current = { game: g, a: row.a, b: row.b, seed: 31337 + g };
  const r = runBattle({ format: FORMAT, teamA: row.teamA, teamB: row.teamB, agentA: PRO, agentB: PRO, seed: 31337 + g, swapSides: g % 2 === 1 });
  console.log(`game ${g}: ${row.a} vs ${row.b} -> ${r.winner} in ${r.turns} turns`);
}
fs.closeSync(out);
