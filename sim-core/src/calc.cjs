// Bridge between live Showdown battle objects and @smogon/calc.
const { calculate, Generations, Pokemon, Move, Field } = require('@smogon/calc');

const gen = Generations.get(9);

const WEATHER = { sunnyday: 'Sun', raindance: 'Rain', sandstorm: 'Sand', snowscape: 'Snow', snow: 'Snow', hail: 'Hail', desolateland: 'Harsh Sunshine', primordialsea: 'Heavy Rain', deltastream: 'Strong Winds' };
const TERRAIN = { electricterrain: 'Electric', grassyterrain: 'Grassy', psychicterrain: 'Psychic', mistyterrain: 'Misty' };

const monCache = new WeakMap();

function toCalcMon(p) {
  // cache keyed on battle pokemon + mutable state signature
  const sig = `${p.species.id}|${p.hp}|${p.status}|${JSON.stringify(p.boosts)}|${p.ability}|${p.item}`;
  const hit = monCache.get(p);
  if (hit && hit.sig === sig) return hit.mon;
  let mon;
  try {
    mon = new Pokemon(gen, p.species.name, {
      level: p.level,
      ability: p.getAbility().name,
      item: p.getItem().name || undefined,
      nature: p.set.nature || 'Serious',
      evs: p.set.evs, ivs: p.set.ivs,
      boosts: { ...p.boosts },
      curHP: p.hp,
      status: p.status || '',
    });
  } catch (e) {
    mon = null;
  }
  monCache.set(p, { sig, mon });
  return mon;
}

function sideField(side) {
  const sc = side.sideConditions;
  return {
    isReflect: !!sc.reflect, isLightScreen: !!sc.lightscreen, isAuroraVeil: !!sc.auroraveil,
    isTailwind: !!sc.tailwind, isFriendGuard: false,
  };
}

function makeField(battle, attackerSide, defenderSide) {
  return new Field({
    gameType: battle.gameType === 'doubles' ? 'Doubles' : 'Singles',
    weather: WEATHER[battle.field.weather] || undefined,
    terrain: TERRAIN[battle.field.terrain] || undefined,
    attackerSide: sideField(attackerSide), defenderSide: sideField(defenderSide),
  });
}

/** Expected damage as fraction of defender's current HP (0..1+), plus KO probability. */
function damageFraction(battle, attacker, defender, moveId) {
  const a = toCalcMon(attacker), d = toCalcMon(defender);
  if (!a || !d || defender.hp <= 0) return { frac: 0, koChance: 0 };
  try {
    const move = new Move(gen, battle.dex.moves.get(moveId).name);
    if (move.category === 'Status') return { frac: 0, koChance: 0 };
    const res = calculate(gen, a, d, move, makeField(battle, attacker.side, defender.side));
    let dmg = res.damage;
    if (typeof dmg === 'number') dmg = [dmg];
    if (Array.isArray(dmg[0])) dmg = dmg[0].map((_, i) => dmg.reduce((s, hit) => s + hit[i], 0)); // multi-hit: [hits][rolls] -> total per roll
    const rolls = dmg.length ? dmg : [0];
    const avg = rolls.reduce((s, v) => s + v, 0) / rolls.length;
    const ko = rolls.filter(v => v >= defender.hp).length / rolls.length;
    const frac = avg / defender.hp;
    return Number.isFinite(frac) ? { frac, koChance: ko } : { frac: 0, koChance: 0 };
  } catch (e) {
    return { frac: 0, koChance: 0 };
  }
}

module.exports = { gen, toCalcMon, damageFraction, makeField };
