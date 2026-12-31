// Exports the Showdown dex (gen9 mod) to JSON so the Python app can use it
// without hardcoding any Pokémon data. Output: ../data/dex/*.json
const fs = require('fs');
const path = require('path');
const { Dex } = require('pokemon-showdown');

const dex = Dex.mod('gen9');
const out = path.join(__dirname, '..', '..', 'data', 'dex');
fs.mkdirSync(out, { recursive: true });

const species = {};
for (const s of dex.species.all()) {
  if (!s.exists || s.isNonstandard === 'CAP' || s.isNonstandard === 'Custom' || s.isNonstandard === 'LGPE') continue;
  species[s.id] = {
    name: s.name, num: s.num, baseSpecies: s.baseSpecies, forme: s.forme,
    types: s.types, baseStats: s.baseStats, abilities: s.abilities,
    weightkg: s.weightkg, prevo: s.prevo || null, evos: s.evos || [],
    isMega: !!s.isMega, requiredItem: s.requiredItem || null,
    changesFrom: s.changesFrom || null, battleOnly: s.battleOnly || null,
    otherFormes: s.otherFormes || [], cosmeticFormes: s.cosmeticFormes || [],
    isNonstandard: s.isNonstandard || null, tier: s.tier, doublesTier: s.doublesTier,
  };
}

const learnsets = {};
for (const id of Object.keys(species)) {
  const moves = new Set();
  // walk prevo chain + base species for inherited learnsets
  let cur = dex.species.get(id);
  const seen = new Set();
  while (cur && cur.exists && !seen.has(cur.id)) {
    seen.add(cur.id);
    const ls = dex.data.Learnsets[cur.id]?.learnset
      || dex.data.Learnsets[dex.toID(cur.changesFrom || cur.baseSpecies)]?.learnset;
    if (ls) for (const m of Object.keys(ls)) moves.add(m);
    cur = cur.prevo ? dex.species.get(cur.prevo) : null;
  }
  learnsets[id] = [...moves].sort();
}

const moves = {};
for (const m of dex.moves.all()) {
  if (!m.exists || m.isMax || m.isZ) continue;
  moves[m.id] = {
    name: m.name, type: m.type, category: m.category, basePower: m.basePower,
    accuracy: m.accuracy, pp: m.pp, priority: m.priority, target: m.target,
    flags: m.flags, isNonstandard: m.isNonstandard || null,
    secondary: m.secondary ? { chance: m.secondary.chance, status: m.secondary.status || null, volatileStatus: m.secondary.volatileStatus || null, boosts: m.secondary.boosts || null } : null,
    status: m.status || null, boosts: m.boosts || null, selfSwitch: m.selfSwitch || null,
    weather: m.weather || null, terrain: m.terrain || null, pseudoWeather: m.pseudoWeather || null,
    sideCondition: m.sideCondition || null, volatileStatus: m.volatileStatus || null,
    drain: m.drain || null, recoil: m.recoil || null, heal: m.heal || null,
    shortDesc: m.shortDesc,
  };
}

const items = {};
for (const i of dex.items.all()) {
  if (!i.exists) continue;
  items[i.id] = { name: i.name, megaStone: i.megaStone || null, isBerry: !!i.isBerry, isNonstandard: i.isNonstandard || null, shortDesc: i.shortDesc };
}

const abilities = {};
for (const a of dex.abilities.all()) {
  if (!a.exists) continue;
  abilities[a.id] = { name: a.name, shortDesc: a.shortDesc, isNonstandard: a.isNonstandard || null };
}

const typechart = {};
for (const t of dex.types.all()) {
  if (!t.exists) continue;
  typechart[t.name] = t.damageTaken; // 0 normal, 1 weak, 2 resist, 3 immune
}

const write = (n, d) => fs.writeFileSync(path.join(out, n), JSON.stringify(d));
write('species.json', species);
write('learnsets.json', learnsets);
write('moves.json', moves);
write('items.json', items);
write('abilities.json', abilities);
write('typechart.json', typechart);
const pkg = require('pokemon-showdown/package.json');
write('meta.json', { showdownVersion: pkg.version, mod: 'gen9', exportedAt: new Date().toISOString() });
console.log(`exported ${Object.keys(species).length} species, ${Object.keys(moves).length} moves, ${Object.keys(items).length} items -> ${out}`);
