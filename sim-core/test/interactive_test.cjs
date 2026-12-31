// Plays a full human-vs-AI battle through the interactive API, the "human" picking the first legal option.
const it = require('../src/interactive.cjs');
const fs = require('fs');
const src = fs.readFileSync(__dirname + '/smoke.cjs', 'utf8');
const A = eval(src.match(/const A = (`[\s\S]*?`);/)[1]); const B = eval(src.match(/const B = (`[\s\S]*?`);/)[1]);
const fmt = 'gen9doublescustomgame@@@Standard NatDex,Picked Team Size = 4,Adjust Level = 50,Item Clause = 1,Terastal Clause';
let v = it.start({ format: fmt, teamA: A, teamB: B, agent: { name: 'search', k: 4, kOpp: 4, tactical: true }, seed: 5 });
console.log('start', v.request.kind, 'foe team', v.foe.team.length);
let steps = 0;
while (!v.ended && steps++ < 60) {
  const r = v.request;
  if (!r) { console.log('no request but not ended!'); break; }
  let choice;
  if (r.kind === 'preview') choice = 'team 1234';
  else if (r.kind === 'switch') { const used = new Set(); choice = r.slots.map(s => { const o = s.options.find(o => !used.has(o.value)) || s.options[0]; used.add(o.value); return o.value; }).join(', '); }
  else choice = r.slots.map(s => (s.options.find(o => o.kind === 'move') || s.options[0]).value).join(', ');
  v = it.choose({ sid: v.sid, choice });
  if (!v.ok) { console.log('error', v.error, choice); break; }
  if (steps === 2) console.log('sample log', v.log.slice(0, 8), '\nrequest', JSON.stringify(v.request).slice(0, 400));
}
console.log('ended', v.ended, 'winner', v.winner, 'turn', v.turn, 'steps', steps);
const h = it.start({ format: fmt, teamA: A, teamB: B, agent: 'greedy', seed: 9 });
it.choose({ sid: h.sid, choice: 'team 1234' });
console.log('hint', it.hint({ sid: h.sid, agent: { name: 'search', k: 4, kOpp: 4, tactical: true } }));
