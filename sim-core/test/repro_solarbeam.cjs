// Repro: lone Mega Charizard Y at 19% in sun vs faster Mega Salamence (Draco Meteor KOs unless it misses).
// A good player clicks a Fire move (Weather Ball / Heat Wave): it only matters on a miss, and Fire does 4x Solar Beam.
const { Battle } = require('pokemon-showdown');
const { makeAgent } = require('../src/agents/index.cjs');
const { AgentPRNG } = require('../src/prng.cjs');
const { toPacked } = require('../src/runner.cjs');
const { jointToString } = require('../src/choices.cjs');
const FORMAT = 'gen9doublescustomgame@@@Standard NatDex,Adjust Level = 50,Item Clause = 1,Terastal Clause';
const ZARD = `Charizard @ Charizardite Y\nAbility: Blaze\nEVs: 252 SpA / 252 Spe\nTimid Nature\n- Heat Wave\n- Weather Ball\n- Solar Beam\n- Air Slash`;
const MENCE = `Salamence @ Salamencite\nAbility: Intimidate\nEVs: 252 SpA / 252 Spe\nModest Nature\n- Draco Meteor\n- Hyper Voice\n- Protect\n- Tailwind`;
const KARP = `Magikarp @ Leftovers\nAbility: Swift Swim\n- Splash`;
const PRO = { name: 'search', k: 6, kOpp: 5, tactical: true, depth: 1, maxExtra: 6, maxExtraOpp: 4, endgame: true };
const counts = {};
for (let seed = 1; seed <= 30; seed++) {
  const b = new Battle({ formatid: FORMAT, seed: [seed, 2, 3, 4] });
  b.setPlayer('p1', { name: 'p1', team: toPacked(ZARD + '\n\n' + KARP, FORMAT) });
  b.setPlayer('p2', { name: 'p2', team: toPacked(MENCE + '\n\n' + KARP, FORMAT) });
  b.choose('p1', 'team 12'); b.choose('p2', 'team 12');
  b.choose('p1', 'move 4 2 mega, move 1'); // turn 1: both Mega Evolve (Air Slash), Salamence protects
  b.choose('p2', 'move 3 mega, move 1');
  const z = b.p1.active[0], s = b.p2.active[0];
  z.sethp(Math.floor(z.maxhp * 0.19)); s.sethp(Math.floor(s.maxhp * 0.89));
  if (seed === 1) console.log('state:', z.species.name, z.hp + '/' + z.maxhp, 'vs', s.species.name, 'weather', b.field.weather, 'spe', z.getStat('spe'), s.getStat('spe'));
  const agent = makeAgent(PRO, new AgentPRNG(seed * 7 + 1));
  const j = agent.choose(b, 'p1', b.p1.activeRequest);
  const mv = j[0].kind === 'move' ? b.dex.moves.get(j[0].id).name + (j[0].target === 1 ? ' -> Salamence' : j[0].target === 2 ? ' -> Magikarp' : '') : jointToString(j);
  counts[mv] = (counts[mv] || 0) + 1;
  b.destroy();
}
console.log('Charizard chose:', counts);
