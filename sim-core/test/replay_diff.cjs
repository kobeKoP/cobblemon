// Where does a replay diverge from the stored log?  usage: node test/replay_diff.cjs <dir> <game> <pair> <i>
const fs = require('fs'), path = require('path');
const { runBattle } = require('../src/runner.cjs');
const [dir, game, k, i] = process.argv.slice(2).map((x, n) => (n >= 2 ? +x : x));
const FORMAT = 'gen9doublescustomgame@@@Standard NatDex,Picked Team Size = 4,Adjust Level = 50,Item Clause = 1,Terastal Clause';
const PRO = { name: 'search', k: 6, kOpp: 5, tactical: true, depth: 1, maxExtra: 6, maxExtraOpp: 4, endgame: true };
const row = fs.readFileSync(path.join(dir, 'index.jsonl'), 'utf8').trim().split('\n').map(JSON.parse).find(r => r.game === game);
const pick = l => l.startsWith('|move|') || l.startsWith('|switch|') || l.startsWith('|turn|') || l.startsWith('|poke|');
const orig = fs.readFileSync(path.join(dir, game + '.log'), 'utf8').split(/\r?\n/).filter(pick);
for (let run = 0; run < 2; run++) {
  const r = runBattle({ format: FORMAT, teamA: row.teamA, teamB: row.teamB, agentA: PRO, agentB: PRO, seed: (9000 + 1000 * k) * 100003 + i + 1, swapSides: i % 2 === 1, keepLog: true });
  const rep = r.log.filter(pick);
  const d = rep.findIndex((l, n) => l !== orig[n]);
  console.log(`run ${run}: first difference at line ${d}:`, '\n  orig:', orig[d], '\n  repl:', rep[d], '\n  before:', orig.slice(Math.max(0, d - 3), d).join(' / '));
}
