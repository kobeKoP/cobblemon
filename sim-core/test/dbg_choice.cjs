const { PUZZLES } = require('./puzzles.cjs');
const { Battle, Teams } = require('pokemon-showdown');
const { makeAgent } = require('../src/agents/index.cjs');
const { AgentPRNG } = require('../src/prng.cjs');
const { jointToString } = require('../src/choices.cjs');
const FORMAT = 'gen9doublescustomgame@@@Standard NatDex,Picked Team Size = 4,Adjust Level = 50,Item Clause = 1,Terastal Clause';
const [id, spec] = [process.argv[2], JSON.parse(process.argv[3])];
const p = PUZZLES.find(x => x.id === id);
const { toPacked } = require('../src/runner.cjs');
const T = m => toPacked(m.join('\n\n'), FORMAT);
const counts = {};
for (let r = 0; r < 8; r++) {
  const b = new Battle({ formatid: FORMAT, seed: [11 + r, 12 + r, 13 + r, 14 + r] });
  b.setPlayer('p1', { name: 'p1', team: T(p.a) }); b.setPlayer('p2', { name: 'p2', team: T(p.b) });
  b.choose('p1', 'team 1234'); b.choose('p2', 'team 1234'); if (p.setup) p.setup(b);
  if (r === 0) console.log(b.p1.active.map(x => x.name + ' ' + x.moveSlots.map(m => m.id).join('/')), b.p2.active.map(x => x.name+':'+x.hp+'/'+x.maxhp));
  const j = makeAgent(spec, new AgentPRNG(1000 + r * 7)).choose(b, 'p1', b.p1.activeRequest);
  const s = jointToString(j); counts[s] = (counts[s] || 0) + 1;
}
console.log(counts);
