// time N pro-vs-pro games of one audited pairing (single thread)
const fs = require('fs');
const { runBattle } = require('../src/runner.cjs');
const FORMAT = 'gen9doublescustomgame@@@Standard NatDex,Picked Team Size = 4,Adjust Level = 50,Item Clause = 1,Terastal Clause';
const PRO = { name: 'search', k: 6, kOpp: 5, tactical: true, depth: 1, maxExtra: 6, maxExtraOpp: 4, endgame: true };
const rows = fs.readFileSync(process.argv[2], 'utf8').trim().split('\n').map(JSON.parse);
const n = +(process.argv[3] || 6);
const t0 = Date.now(); let turns = 0, wins = 0;
for (let i = 0; i < n; i++) {
  const row = rows[(i * 37) % rows.length];
  const r = runBattle({ format: FORMAT, teamA: row.teamA, teamB: row.teamB, agentA: PRO, agentB: PRO, seed: 777 + i, swapSides: i % 2 === 1 });
  turns += r.turns; wins += r.winner === 'a';
}
console.log(`${n} games, ${((Date.now() - t0) / 1000 / n).toFixed(1)} s/game, ${(turns / n).toFixed(1)} turns/game`);
