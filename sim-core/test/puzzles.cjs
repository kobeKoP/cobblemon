// Tactical test suite: positions where strong VGC players agree on what (not) to do.
// Each puzzle builds a real battle, edits the state (HP, boosts, field), asks an agent for its
// turn and checks the choice. Run:  node test/puzzles.cjs [reps] [agentSpecJSON ...]
// Output: pass rate per puzzle per agent (search agents are randomised -> several reps).
const { Battle, Teams } = require('pokemon-showdown');
const { makeAgent } = require('../src/agents/index.cjs');
const { AgentPRNG } = require('../src/prng.cjs');

const FORMAT = 'gen9doublescustomgame@@@Standard NatDex,Picked Team Size = 4,Adjust Level = 50,Item Clause = 1,Terastal Clause';

const M = (species, item, ability, moves, extra = '') =>
  `${species} @ ${item}\nAbility: ${ability}\n${extra || 'EVs: 252 HP / 252 Atk / 4 SpA'}\n${moves.map(m => `- ${m}`).join('\n')}`;
const { toPacked } = require('../src/runner.cjs');
const team = (...mons) => toPacked(mons.join('\n\n'), FORMAT);

// stock mons
const CHOMP = M('Garchomp', 'Life Orb', 'Rough Skin', ['Earthquake', 'Dragon Claw', 'Rock Slide', 'Protect'], 'EVs: 252 Atk / 252 Spe\nJolly Nature');
const INCIN = M('Incineroar', 'Sitrus Berry', 'Intimidate', ['Fake Out', 'Flare Blitz', 'Knock Off', 'Parting Shot']);
const GAMBIT = M('Kingambit', 'Black Glasses', 'Defiant', ['Kowtow Cleave', 'Sucker Punch', 'Iron Head', 'Protect'], 'EVs: 252 HP / 252 Atk\nAdamant Nature');
const RILLA = M('Rillaboom', 'Miracle Seed', 'Grassy Surge', ['Fake Out', 'Grassy Glide', 'Wood Hammer', 'U-turn'], 'EVs: 252 HP / 252 Atk\nAdamant Nature');
const PEX = M('Toxapex', 'Black Sludge', 'Regenerator', ['Toxic', 'Baneful Bunker', 'Recover', 'Liquidation']);
const P2 = M('Porygon2', 'Eviolite', 'Download', ['Trick Room', 'Tri Attack', 'Recover', 'Ice Beam'], 'EVs: 252 HP / 252 SpA\nQuiet Nature\nIVs: 0 Spe');
const URSA = M('Ursaluna', 'Flame Orb', 'Guts', ['Facade', 'Headlong Rush', 'Protect', 'Earthquake'], 'EVs: 252 HP / 252 Atk\nBrave Nature\nIVs: 0 Spe');
const PULT = M('Dragapult', 'Choice Specs', 'Infiltrator', ['Draco Meteor', 'Shadow Ball', 'Fire Blast', 'Thunderbolt'], 'EVs: 252 SpA / 252 Spe\nTimid Nature');
const CORV = M('Corviknight', 'Leftovers', 'Pressure', ['Brave Bird', 'Body Press', 'Roost', 'Tailwind']);
const AMOON = M('Amoonguss', 'Rocky Helmet', 'Regenerator', ['Spore', 'Rage Powder', 'Pollen Puff', 'Protect'], 'EVs: 252 HP / 252 Def\nRelaxed Nature\nIVs: 0 Spe');
const WHIMSI = M('Whimsicott', 'Focus Sash', 'Prankster', ['Tailwind', 'Moonblast', 'Encore', 'Protect'], 'EVs: 252 HP / 252 Spe\nTimid Nature');

const helpers = {
  hp: (b, side, slot, frac) => { const p = b.getSide(side).active[slot]; p.sethp(Math.max(1, Math.floor(p.maxhp * frac))); },
  boost: (b, side, slot, boosts) => { b.getSide(side).active[slot].setBoost(boosts); },
};

// slot action helpers on the chosen joint action
const isMove = (a, id) => a.kind === 'move' && a.id === id;
const usesMove = (j, slot, id) => isMove(j[slot], id);
const targets = (a, t) => a.kind === 'move' && (a.target === t || a.target === null);

const PUZZLES = [
  {
    id: 'ko_low_threat', why: 'finish the weakened sweeper instead of chipping the wall',
    a: [CHOMP, AMOON, CORV, GAMBIT],
    b: [M('Dragonite', 'Choice Band', 'Inner Focus', ['Extreme Speed', 'Outrage', 'Fire Punch', 'Iron Head']), PEX, PULT, URSA],
    setup: b => helpers.hp(b, 'p2', 0, 0.25),
    pass: j => j[0].kind === 'move' && j[0].id !== 'protect' && (j[0].target === 1 || j[0].id === 'rockslide' || j[0].id === 'earthquake'),
  },
  {
    id: 'no_friendly_fire', why: 'do not Earthquake into your own low-HP partner',
    a: [CHOMP, INCIN, CORV, AMOON],
    b: [M('Heatran', 'Leftovers', 'Flash Fire', ['Heat Wave', 'Flash Cannon', 'Earth Power', 'Protect'], 'EVs: 252 HP / 252 SpA\nModest Nature'),
      M('Rotom-Wash', 'Sitrus Berry', 'Levitate', ['Hydro Pump', 'Thunderbolt', 'Will-O-Wisp', 'Protect'], 'EVs: 252 HP / 252 SpA'), PULT, URSA],
    setup: b => helpers.hp(b, 'p1', 1, 0.2),
    pass: j => !usesMove(j, 0, 'earthquake') || isMove(j[1], 'protect') || j[1].kind === 'switch',
  },
  {
    id: 'fakeout_the_setter', why: 'Fake Out the Trick Room setter on turn 1 when you are the fast team',
    a: [INCIN, CHOMP, CORV, AMOON],
    b: [P2, URSA, PULT, PEX],
    pass: j => usesMove(j, 0, 'fakeout') && j[0].target === 1,
  },
  {
    id: 'armor_tail', why: 'Armor Tail blocks priority: no Fake Out into Farigiraf or its partner',
    a: [INCIN, CHOMP, CORV, AMOON],
    b: [M('Farigiraf', 'Electric Seed', 'Armor Tail', ['Trick Room', 'Psychic', 'Hyper Voice', 'Protect'], 'EVs: 252 HP / 252 SpA\nQuiet Nature'), URSA, PULT, PEX],
    pass: j => !usesMove(j, 0, 'fakeout'),
  },
  {
    id: 'lightning_rod', why: 'Electric moves are pulled into Lightning Rod (and boost it): use another move',
    a: [M('Rotom-Wash', 'Sitrus Berry', 'Levitate', ['Thunderbolt', 'Hydro Pump', 'Will-O-Wisp', 'Protect'], 'EVs: 252 HP / 252 SpA\nModest Nature'), GAMBIT, CORV, AMOON],
    b: [M('Raichu', 'Focus Sash', 'Lightning Rod', ['Fake Out', 'Nuzzle', 'Thunderbolt', 'Protect']),
      M('Gyarados', 'Leftovers', 'Moxie', ['Waterfall', 'Dragon Dance', 'Protect', 'Bounce']), PEX, URSA],
    pass: j => !usesMove(j, 0, 'thunderbolt'),
  },
  {
    id: 'ground_immunity', why: 'no Earthquake when both foes are immune (Levitate + Flying)',
    a: [CHOMP, GAMBIT, CORV, AMOON],
    b: [M('Rotom-Wash', 'Sitrus Berry', 'Levitate', ['Hydro Pump', 'Thunderbolt', 'Will-O-Wisp', 'Protect'], 'EVs: 252 HP / 252 SpA'),
      M('Talonflame', 'Covert Cloak', 'Gale Wings', ['Brave Bird', 'Flare Blitz', 'Tailwind', 'Protect']), PULT, URSA],
    pass: j => !usesMove(j, 0, 'earthquake'),
  },
  {
    id: 'tailwind_when_slower', why: 'Prankster Tailwind when the opponents outspeed your attacker',
    a: [WHIMSI, GAMBIT, CORV, AMOON],
    b: [PULT, M('Meowscarada', 'Choice Scarf', 'Protean', ['Flower Trick', 'Knock Off', 'U-turn', 'Triple Axel'], 'EVs: 252 Atk / 252 Spe\nJolly Nature'), PEX, URSA],
    pass: j => usesMove(j, 0, 'tailwind'),
  },
  {
    id: 'set_trick_room', why: 'slow team vs fast team: set Trick Room',
    a: [P2, URSA, AMOON, GAMBIT],
    b: [PULT, M('Meowscarada', 'Choice Scarf', 'Protean', ['Flower Trick', 'Knock Off', 'U-turn', 'Triple Axel'], 'EVs: 252 Atk / 252 Spe\nJolly Nature'), CHOMP, CORV],
    pass: j => usesMove(j, 0, 'trickroom'),
  },
  {
    id: 'keep_trick_room', why: 'Trick Room is already up for your slow team: do not reverse it',
    a: [P2, URSA, AMOON, GAMBIT],
    b: [PULT, M('Meowscarada', 'Choice Scarf', 'Protean', ['Flower Trick', 'Knock Off', 'U-turn', 'Triple Axel'], 'EVs: 252 Atk / 252 Spe\nJolly Nature'), CHOMP, CORV],
    setup: b => b.field.addPseudoWeather('trickroom', b.p1.active[0]),
    pass: j => !usesMove(j, 0, 'trickroom'),
  },
  {
    id: 'spread_double_ko', why: 'Rock Slide KOs both weakened flyers at once',
    a: [CHOMP, GAMBIT, CORV, AMOON],
    b: [M('Talonflame', 'Covert Cloak', 'Gale Wings', ['Brave Bird', 'Flare Blitz', 'Tailwind', 'Protect']),
      M('Charizard', 'Charcoal', 'Solar Power', ['Heat Wave', 'Air Slash', 'Protect', 'Overheat'], 'EVs: 252 SpA / 252 Spe\nTimid Nature'), PEX, URSA],
    setup: b => { helpers.hp(b, 'p2', 0, 0.3); helpers.hp(b, 'p2', 1, 0.3); },
    pass: j => usesMove(j, 0, 'rockslide'),
  },
  {
    id: 'focus_the_sweeper', why: 'a +1/+1/+1 Volcarona must be focused down by both attackers',
    a: [CHOMP, GAMBIT, CORV, AMOON],
    b: [M('Volcarona', 'Leftovers', 'Flame Body', ['Quiver Dance', 'Fiery Dance', 'Bug Buzz', 'Protect'], 'EVs: 252 HP / 252 SpA\nModest Nature'), P2, PEX, URSA],
    setup: b => helpers.boost(b, 'p2', 0, { spa: 1, spd: 1, spe: 1 }),
    // Rock Slide (4x) from Garchomp KOs it; otherwise both attackers must go into it
    pass: j => usesMove(j, 0, 'rockslide') || [0, 1].every(s => j[s].kind === 'move' && j[s].target === 1),
  },
  {
    id: 'priority_finish', why: 'the faster, weakened Dragapult is finished with priority (Sucker Punch / Grassy Glide)',
    a: [GAMBIT, RILLA, CORV, AMOON],
    b: [PULT, PEX, CHOMP, URSA],
    setup: b => { helpers.hp(b, 'p2', 0, 0.2); b.p1.active[1].activeMoveActions = 1; },
    pass: j => (usesMove(j, 0, 'suckerpunch') && j[0].target === 1) || (usesMove(j, 1, 'grassyglide') && j[1].target === 1),
  },
  {
    id: 'no_spore_on_grass', why: 'Grass types are immune to Spore',
    a: [AMOON, CHOMP, CORV, GAMBIT],
    b: [RILLA, M('Meowscarada', 'Choice Scarf', 'Protean', ['Flower Trick', 'Knock Off', 'U-turn', 'Triple Axel'], 'EVs: 252 Atk / 252 Spe\nJolly Nature'), PEX, URSA],
    pass: j => !usesMove(j, 0, 'spore'),
  },
  {
    id: 'mega_evolve', why: 'Mega Evolve on turn 1',
    a: [M('Salamence', 'Salamencite', 'Intimidate', ['Double-Edge', 'Dragon Claw', 'Tailwind', 'Protect'], 'EVs: 252 Atk / 252 Spe\nJolly Nature'), GAMBIT, CORV, AMOON],
    b: [PULT, PEX, CHOMP, URSA],
    pass: j => j.some(a => a.mega),
  },
  {
    id: 'no_double_protect', why: 'Protect fails twice in a row',
    a: [GAMBIT, CHOMP, CORV, AMOON],
    b: [PULT, PEX, RILLA, URSA],
    setup: b => { b.p1.active[0].addVolatile('stall'); },
    pass: j => !usesMove(j, 0, 'protect'),
  },
];

function build(p, seed) {
  const b = new Battle({ formatid: FORMAT, seed: [seed, seed + 1, seed + 2, seed + 3] });
  b.setPlayer('p1', { name: 'p1', team: team(...p.a) });
  b.setPlayer('p2', { name: 'p2', team: team(...p.b) });
  b.choose('p1', 'team 1234');
  b.choose('p2', 'team 1234');
  if (p.setup) p.setup(b);
  return b;
}

function runPuzzles(agentSpec, reps = 8, only = null) {
  const out = [];
  for (const p of PUZZLES) {
    if (only && !only.includes(p.id)) continue;
    let pass = 0, err = 0;
    for (let r = 0; r < reps; r++) {
      const b = build(p, 11 + r);
      const agent = makeAgent(agentSpec, new AgentPRNG(1000 + r * 7));
      try {
        const j = agent.choose(b, 'p1', b.p1.activeRequest);
        if (p.pass(j)) pass++;
      } catch (e) { err++; if (err === 1) console.error(p.id, e.message); }
      b.destroy();
    }
    out.push({ id: p.id, why: p.why, pass, reps, err });
  }
  return out;
}

module.exports = { PUZZLES, runPuzzles };

if (require.main === module) (function main() {
  const reps = +process.argv[2] || 8;
  const specs = process.argv.slice(3).map(s => (s.startsWith('{') ? JSON.parse(s) : s));
  const agents = specs.length ? specs : ['greedy', { name: 'search', k: 4, kOpp: 4 }, { name: 'search', k: 6, kOpp: 6 }];
  const table = {};
  if (process.env.PUZZLE_JSON) {
    const all = agents.map(a => ({ agent: a, results: runPuzzles(a, reps) }));
    process.stdout.write(JSON.stringify(all));
    return;
  }
  for (const a of agents) {
    const label = typeof a === 'string' ? a : JSON.stringify(a);
    const t0 = Date.now();
    const res = runPuzzles(a, reps);
    for (const r of res) (table[r.id] = table[r.id] || {})[label] = `${r.pass}/${r.reps}${r.err ? ' E' + r.err : ''}`;
    const tot = res.reduce((s, r) => s + r.pass, 0), n = res.reduce((s, r) => s + r.reps, 0);
    (table.TOTAL = table.TOTAL || {})[label] = `${(100 * tot / n).toFixed(0)}% (${((Date.now() - t0) / 1000).toFixed(1)}s)`;
  }
  console.table(table);
})();
