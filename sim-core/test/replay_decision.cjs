// Replay one audited game deterministically and print the search AI's payoff matrix at a given turn.
// usage: node test/replay_decision.cjs <logdir> <gNNNN> <turn> [side p1|p2] [pairIndex gamesPerPair seedBase0]
const fs = require('fs');
const path = require('path');
const { runBattle } = require('../src/runner.cjs');
const { SearchAgent } = require('../src/agents/search.cjs');
const { jointToString } = require('../src/choices.cjs');
const [dir, game, turnS, sideArg, gppS] = process.argv.slice(2);
const FORMAT = 'gen9doublescustomgame@@@Standard NatDex,Picked Team Size = 4,Adjust Level = 50,Item Clause = 1,Terastal Clause';
const PRO = { name: 'search', k: 6, kOpp: 5, tactical: true, depth: 1, maxExtra: 6, maxExtraOpp: 4, endgame: true };
const rows = fs.readFileSync(path.join(dir, 'index.jsonl'), 'utf8').trim().split('\n').map(JSON.parse);
const idx = rows.findIndex(r => r.game === game);
const gpp = +(gppS || 6);
// pairs are consecutive blocks of gpp games; the pair index = position of the block
const pairStarts = []; rows.forEach((r, i) => { if (i === 0 || r.a !== rows[i - 1].a || r.b !== rows[i - 1].b || (i - pairStarts[pairStarts.length - 1]) >= gpp) pairStarts.push(i); });
const k = pairStarts.filter(s => s <= idx).length - 1, i = idx - pairStarts[k];
const row = rows[idx];
const turn = +turnS;
SearchAgent.onDecision = ({ battle, sideId, mine, theirs, M, h }) => {
  if (battle.turn !== turn || (sideArg && sideId !== sideArg)) return;
  console.log(`\n--- ${sideId} turn ${battle.turn}: ${battle.getSide(sideId).active.map(p => p && `${p.name} ${p.hp}/${p.maxhp}`).join(' | ')}`);
  console.log('    foe:', battle.sides.find(s => s.id !== sideId).active.map(p => p && `${p.name} ${p.hp}/${p.maxhp}`).join(' | '));
  console.log('    cols:', theirs.map(t => t ? jointToString(t) : '-').join('  ||  '));
  mine.forEach((m, r) => console.log(`  ${jointToString(m).padEnd(34)} h=${h[r].toFixed(2)}  ` + M[r].map(v => v.toFixed(2).padStart(7)).join('')));
};
const res = runBattle({ format: FORMAT, teamA: row.teamA, teamB: row.teamB, agentA: PRO, agentB: PRO,
  seed: (9000 + 1000 * k) * 100003 + i + 1, swapSides: i % 2 === 1, keepLog: true });
const same = res.log.filter(l => l.startsWith('|move|')).slice(0, 30).join() === fs.readFileSync(path.join(dir, game + '.log'), 'utf8').split(/\r?\n/).filter(l => l.startsWith('|move|')).slice(0, 30).join();
console.log(`\nreplay pair ${k} game ${i}: winner ${res.winner}, turns ${res.turns}, matches original log: ${same}`);
