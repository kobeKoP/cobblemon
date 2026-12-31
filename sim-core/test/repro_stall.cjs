// Repro: lone Politoed (slower) vs full-HP Armarouge with Focus Sash, no weather. Politoed loses unless
// Muddy Water's accuracy drop / Sitrus luck happens, so it must attack: Protect only delays (horizon effect).
const { Battle } = require('pokemon-showdown');
const { makeAgent } = require('../src/agents/index.cjs');
const { AgentPRNG } = require('../src/prng.cjs');
const { toPacked } = require('../src/runner.cjs');
const { jointToString } = require('../src/choices.cjs');
const FORMAT = 'gen9doublescustomgame@@@Standard NatDex,Adjust Level = 50,Item Clause = 1,Terastal Clause';
const TOED = `Politoed @ Sitrus Berry\nAbility: Drizzle\nEVs: 44 HP / 252 SpA / 212 Spe\nModest Nature\n- Protect\n- Weather Ball\n- Ice Beam\n- Muddy Water`;
const ARMA = `Armarouge @ Focus Sash\nAbility: Flash Fire\nEVs: 4 HP / 252 SpA / 252 Spe\nModest Nature\n- Expanding Force\n- Armor Cannon\n- Wide Guard\n- Protect`;
const KARP = `Magikarp @ Leftovers\nAbility: Swift Swim\n- Splash`;
const PRO = JSON.parse(process.argv[2] || '{"name":"search","k":6,"kOpp":5,"tactical":true,"depth":1,"maxExtra":6,"maxExtraOpp":4,"endgame":true}');
const counts = {};
for (let seed = 1; seed <= 30; seed++) {
  const b = new Battle({ formatid: FORMAT, seed: [seed, 2, 3, 4] });
  b.setPlayer('p1', { name: 'p1', team: toPacked(TOED + '\n\n' + KARP, FORMAT) });
  b.setPlayer('p2', { name: 'p2', team: toPacked(ARMA + '\n\n' + KARP, FORMAT) });
  b.choose('p1', 'team 12'); b.choose('p2', 'team 12');
  b.p1.active[1].sethp(1); b.p2.active[1].sethp(1);
  b.choose('p1', 'move 3 2, move 1');        // turn 1: both KO the other Magikarp
  b.choose('p2', 'move 1 2, move 1');
  const t = b.p1.active.find(p => p && !p.fainted), a = b.p2.active.find(p => p && !p.fainted);
  t.sethp(t.maxhp); a.sethp(a.maxhp); b.field.clearWeather();
  if (process.env.AFTER_PROTECT) {          // Politoed protected last turn: a second Protect works 1 time in 3
    b.choose('p1', 'move 1'); b.choose('p2', 'move 1 1');
    t.sethp(t.maxhp); a.sethp(a.maxhp); b.field.clearWeather();
  }
  if (seed === 1) console.log('state:', t.species.name, t.hp, 'vs', a.species.name, a.hp, a.item, 'weather', b.field.weather || 'none', 'spe', t.getStat('spe'), a.getStat('spe'));
  const agent = makeAgent(PRO, new AgentPRNG(seed * 7 + 1));
  const j = agent.choose(b, 'p1', b.p1.activeRequest);
  const mv = j.map(x => x && x.kind === 'move' ? b.dex.moves.get(x.id).name : x && x.kind).filter(Boolean).join(', ') || jointToString(j);
  counts[mv] = (counts[mv] || 0) + 1;
  b.destroy();
}
console.log('Politoed chose:', counts);
