// Simultaneous-move search agent.
//
// Each turn:
//  1. Prune both sides' joint actions to the top-K by the greedy heuristic (+ forced diversity:
//     a Protect option and a switch option when available).
//  2. For every (my action, their action) pair, clone the battle with a fresh RNG seed, play the
//     turn in the real engine, and score the resulting state with an evaluation function.
//     `samples` clones per pair average out damage rolls / crits / accuracy.
//  3. Solve the K x K zero-sum payoff matrix for a Nash equilibrium (regret matching) and sample
//     my action from the equilibrium mix -> unexploitable within the considered options.
// Team preview: chooses the 4 to pick + leads from a damage/speed matrix (same idea as bring-6).
//
// Limitation (documented): opponent sets are known (omniscient). A belief-state version samples
// opposing sets from usage priors instead.
const { Battle, PRNG } = require('pokemon-showdown');
const { jointActions, jointToString, preferMega } = require('../choices.cjs');
const { GreedyAgent, statusWorks, flinchWorks } = require('./greedy.cjs');
const { damageFraction } = require('../calc.cjs');
const { AgentPRNG } = require('../prng.cjs');

const SETUP_STATS = { atk: 1, spa: 1, spe: 1, def: 0.5, spd: 0.5 };
const TIE_EPS = +(process.env.SEARCH_TIE_EPS ?? 0.03);  // max tie-break bonus (10% HP of a Pokemon is worth about 0.15)
const SMALL_MATRIX = 16;     // payoff matrices up to this many cells get extra samples
const ENDGAME_SAMPLES = +(process.env.SEARCH_ENDGAME_SAMPLES ?? 3); // (env overrides: for audits only)
// endgames: with this many Pokemon (or fewer) left on the field + benches in total, rollouts play to the end
// (cheap with so few mons) - otherwise a lost position looks better if the loss is pushed past the horizon
// ("Protect stalling" in a lost 1v1)
const ENDGAME_MONS = +(process.env.SEARCH_ENDGAME_MONS ?? 3);
const ENDGAME_DEPTH = 12;
const REFINE_SAMPLES = +(process.env.SEARCH_REFINE_SAMPLES ?? 2);  // extra samples for the rows/columns in play
const REFINE_GAP = 0.5;   // refine only if the mix includes an option this much worse on average (about 1/3 of a Pokemon)
const ENDGAME_PLAYOUTS = +(process.env.SEARCH_ENDGAME_PLAYOUTS ?? 8);
const ENDGAME_MAX_TURN = 30; // past this, deep playouts are skipped: a long stall game must not take hours
// cap on deep endgame work per decision: cells x playouts x depth (2v1 endgames with 20+ cells were ~10x slower)
const ENDGAME_BUDGET = +(process.env.SEARCH_ENDGAME_BUDGET ?? 1000);
const PROTECTISH = new Set(['protect', 'detect', 'spikyshield', 'kingsshield', 'banefulbunker', 'silktrap', 'burningbulwark', 'obstruct']);
const TACTICAL_ATTACKS = new Set(['fakeout', 'icywind', 'electroweb', 'snarl', 'bulldoze', 'rocktomb', 'uturn', 'voltswitch',
  'flipturn', 'partingshot', 'knockoff', 'nuzzle', 'firstimpression', 'suckerpunch', 'extremespeed', 'grassyglide', 'aquajet',
  'iceshard', 'bulletpunch', 'machpunch', 'shadowsneak', 'vacuumwave', 'feint', 'clearsmog', 'struggleBug', 'strugglebug',
  'lunge', 'breakingswipe', 'mysticalfire', 'spiritbreak', 'trailblaze', 'flamecharge', 'scaleshot', 'rapidspin', 'pollenpuff']);

function evaluate(battle, sideId) {
  if (battle.ended) return battle.winner === sideId ? 100 : battle.winner ? -100 : 0;
  let total = 0;
  for (const side of battle.sides) {
    const sign = side.id === sideId ? 1 : -1;
    let v = 0;
    for (const p of side.pokemon) {
      if (p.fainted || p.hp <= 0) continue;
      const hp = p.hp / p.maxhp;
      let m = 1.0 + 1.5 * hp; // being alive is worth a lot; HP is worth more on top
      if (p.status === 'slp') m -= 0.6;
      else if (p.status === 'par') m -= 0.35;
      else if (p.status === 'brn') m -= p.baseStoredStats.atk > p.baseStoredStats.spa ? 0.5 : 0.15;
      else if (p.status === 'tox' || p.status === 'psn') m -= 0.25;
      else if (p.status === 'frz') m -= 0.7;
      if (p.isActive) {
        for (const [s, w] of Object.entries(SETUP_STATS)) m += 0.12 * w * Math.max(-3, Math.min(3, p.boosts[s] || 0));
        if (p.species.isMega) m += 0.1;
      }
      v += m;
    }
    const sc = side.sideConditions;
    if (sc.tailwind) v += 0.25 * (sc.tailwind.duration || 1);
    if (sc.reflect) v += 0.15 * (sc.reflect.duration || 1);
    if (sc.lightscreen) v += 0.15 * (sc.lightscreen.duration || 1);
    if (sc.auroraveil) v += 0.2 * (sc.auroraveil.duration || 1);
    total += sign * v;
  }
  // Trick Room favours the slower active side
  const tr = battle.field.pseudoWeather.trickroom;
  if (tr) {
    const avgSpe = s => { const a = s.active.filter(p => p && !p.fainted); return a.length ? a.reduce((x, p) => x + p.getStat('spe', false, true), 0) / a.length : 0; };
    const me = battle.getSide(sideId), foe = battle.sides.find(s => s.id !== sideId);
    total += (avgSpe(me) < avgSpe(foe) ? 1 : -1) * 0.25 * (tr.duration || 1);
  }
  return total;
}

function solveZeroSum(M, iters = 400) {
  // regret matching for both players; returns row player's average strategy
  const n = M.length, m = M[0].length;
  const rRow = new Array(n).fill(0), rCol = new Array(m).fill(0);
  const sRow = new Array(n).fill(0), sCol = new Array(m).fill(0);
  const strat = (r) => { const pos = r.map(x => Math.max(0, x)); const t = pos.reduce((a, b) => a + b, 0); return t > 0 ? pos.map(x => x / t) : r.map(() => 1 / r.length); };
  for (let it = 0; it < iters; it++) {
    const x = strat(rRow), y = strat(rCol);
    const uRow = M.map(row => row.reduce((s, v, j) => s + v * y[j], 0));
    const uCol = [];
    for (let j = 0; j < m; j++) { let s = 0; for (let i = 0; i < n; i++) s += M[i][j] * x[i]; uCol.push(-s); }
    const vRow = uRow.reduce((s, v, i) => s + v * x[i], 0);
    const vCol = uCol.reduce((s, v, j) => s + v * y[j], 0);
    for (let i = 0; i < n; i++) { rRow[i] += uRow[i] - vRow; sRow[i] += x[i]; }
    for (let j = 0; j < m; j++) { rCol[j] += uCol[j] - vCol; sCol[j] += y[j]; }
  }
  const t = sRow.reduce((a, b) => a + b, 0);
  return sRow.map(v => v / t);
}

// Actions that cannot do anything by the rules. Removed before the search: the payoff matrix is noisy, and the
// equilibrium solver would otherwise sometimes mix in a dead option that got a lucky sample.
const ALLY_MOVES = new Set(['helpinghand', 'followme', 'ragepowder', 'allyswitch', 'aromaticmist', 'coaching', 'decorate']);
function useless(battle, sideId, slot, a) {
  if (!a || a.kind !== 'move') return false;
  const me = battle.getSide(sideId), foe = battle.sides.find(s => s.id !== sideId);
  const mon = me.active[slot];
  if (!mon) return false;
  const move = battle.dex.moves.get(a.id);
  if ((a.id === 'fakeout' || a.id === 'firstimpression') && mon.activeMoveActions > 0) return true;
  const ally = me.active[1 - slot];
  if (ALLY_MOVES.has(a.id) && (!ally || ally.fainted)) return true;
  if (move.category === 'Status' && (move.status || move.volatileStatus) && ['normal', 'adjacentFoe', 'any'].includes(move.target) && a.target > 0) {
    const t = foe.active[a.target - 1];
    if (t && !t.fainted && !statusWorks(battle, mon, t, move)) return true;
  }
  if (a.id === 'fakeout' && a.target > 0) {
    const t = foe.active[a.target - 1];
    if (t && !t.fainted && !t.runImmunity('Normal')) return true;   // Fake Out into a Ghost: no damage, no flinch
  }
  return false;
}
function pruneUseless(battle, sideId, options) {
  const ok = options.filter(j => !j.some((a, slot) => useless(battle, sideId, slot, a)));
  return ok.length ? ok : options;
}

class SearchAgent {
  constructor(prng, opts = {}) {
    this.prng = prng;
    this.name = 'search';
    this.k = opts.k ?? 6;            // my candidate joint actions
    this.kOpp = opts.kOpp ?? 6;      // opponent candidate joint actions
    this.samples = opts.samples ?? 1;
    this.tactical = opts.tactical ?? false; // widen candidates with tactical options
    this.maxExtra = opts.maxExtra ?? 8;
    this.maxExtraOpp = opts.maxExtraOpp ?? 4;
    this.depth = opts.depth ?? 0;           // rollout turns after the searched turn
    this.endgame = opts.endgame ?? false;   // extra samples + deep playouts in small/endgame positions (costly: pro AI only)
    this.greedy = new GreedyAgent(prng, { epsilon: 0 });
    this.rolloutPolicy = new GreedyAgent(prng, { epsilon: 0 });
  }

  teamPreview(battle, sideId, request) {
    const me = battle.getSide(sideId), foe = battle.sides.find(s => s.id !== sideId);
    const pick = battle.ruleTable.pickedTeamSize || me.pokemon.length;
    const mons = me.pokemon, foes = foe.pokemon;
    // off[i][j]: best damage fraction my i deals to foe j; deff[i][j]: what foe j deals to my i
    const off = mons.map(p => foes.map(f => Math.max(0, ...p.moveSlots.map(ms => Math.min(1, damageFraction(battle, p, f, ms.id).frac)))));
    const deff = mons.map(p => foes.map(f => Math.max(0, ...f.moveSlots.map(ms => Math.min(1.2, damageFraction(battle, f, p, ms.id).frac)))));
    const spe = p => p.getStat('spe', true, true);
    const combos = [];
    const rec = (start, cur) => {
      if (cur.length === pick) { combos.push(cur.slice()); return; }
      for (let i = start; i < mons.length; i++) { cur.push(i); rec(i + 1, cur); cur.pop(); }
    };
    rec(0, []);
    const scoreSet = idx => {
      let pressure = 0, taken = 0, fast = 0;
      foes.forEach((f, j) => {
        pressure += Math.max(...idx.map(i => off[i][j]));
        fast += idx.some(i => off[i][j] > 0.5 && spe(mons[i]) > spe(f)) ? 1 : 0;
      });
      idx.forEach(i => { taken += Math.max(...deff[i]); });
      const megas = idx.filter(i => mons[i].canMegaEvo || battle.dex.items.get(mons[i].item).megaStone).length;
      const megaBonus = megas >= 1 ? 0.3 : 0; // bring the mega
      return pressure / foes.length - 0.7 * taken / idx.length + 0.25 * fast / foes.length + megaBonus + this.prng.next() * 0.02;
    };
    let best = combos[0], bestV = -1e9;
    for (const c of combos) { const v = scoreSet(c); if (v > bestV) { bestV = v; best = c; } }
    // leads: the pair with the most immediate pressure (+ Fake Out / speed control bonus)
    const leadValue = i => {
      const p = mons[i];
      const ids = p.moveSlots.map(m => m.id);
      return foes.reduce((s, f, j) => s + off[i][j], 0) / foes.length
        + (ids.includes('fakeout') ? 0.3 : 0) + (ids.some(x => ['tailwind', 'trickroom', 'icywind', 'electroweb'].includes(x)) ? 0.25 : 0)
        + (ids.some(x => ['followme', 'ragepowder'].includes(x)) ? 0.15 : 0) + this.prng.next() * 0.15;
    };
    const order = best.slice().sort((a, b) => leadValue(b) - leadValue(a));
    const rest = mons.map((_, i) => i).filter(i => !order.includes(i));
    return `team ${[...order, ...rest].map(i => i + 1).join('')}`;
  }

  candidates(battle, sideId, request, k, maxExtra = this.maxExtra) {
    const options = pruneUseless(battle, sideId, preferMega(jointActions(request, battle.gameType)));
    if (options.length <= k) return options;
    if (this.tactical) return this.tacticalCandidates(battle, sideId, options, k, maxExtra);
    // score with greedy heuristic
    const g = this.greedy;
    const me = battle.getSide(sideId);
    const foe = battle.sides.find(s => s.id !== sideId);
    const threatOf = p => {
      if (!p || p.fainted) return 0;
      let worst = 0;
      for (const f of foe.active) {
        if (!f || f.fainted) continue;
        for (const ms of f.moveSlots) worst = Math.max(worst, damageFraction(battle, f, p, ms.id).frac);
      }
      return worst;
    };
    const threat = me.active.map(threatOf);
    const memo = new Map();
    const slotScore = (slot, a) => {
      const key = slot + JSON.stringify(a);
      if (!memo.has(key)) memo.set(key, g.scoreSlot(battle, sideId, slot, a, { threat, hits: [] }));
      return memo.get(key);
    };
    const scored = options.map(j => ({ j, v: j.reduce((s, a, slot) => s + slotScore(slot, a), 0) }));
    scored.sort((a, b) => b.v - a.v);
    const chosen = scored.slice(0, k - 1).map(x => x.j);
    // diversity: make sure a protect-containing and a switch-containing option exist
    const has = pred => chosen.some(j => j.some(pred));
    const protectish = a => a.kind === 'move' && ['protect', 'detect', 'spikyshield', 'kingsshield', 'banefulbunker', 'silktrap', 'burningbulwark'].includes(a.id);
    const extra = (!has(protectish) && scored.find(x => x.j.some(protectish))) || (!has(a => a.kind === 'switch') && scored.find(x => x.j.some(a => a.kind === 'switch'))) || scored[k - 1];
    if (extra) chosen.push(extra.j);
    return chosen;
  }

  // Wider candidate set: the top-k joint actions by heuristic, plus - for every active slot - the
  // best joint action containing each *tactical* option (each status move: Trick Room, Tailwind,
  // Protect, redirection, sleep, setup, screens...; Fake Out; speed-control attacks; the best switch;
  // each distinct target of the slot's strongest attacks). The heuristic cannot value tempo, so
  // these must reach the simulated payoff matrix to be judged on their real outcome.
  tacticalCandidates(battle, sideId, options, k, maxExtra) {
    const g = this.greedy;
    const foe = battle.sides.find(s => s.id !== sideId);
    const me = battle.getSide(sideId);
    const threat = me.active.map(p => {
      if (!p || p.fainted) return 0;
      let worst = 0;
      for (const f of foe.active) if (f && !f.fainted) for (const ms of f.moveSlots) worst = Math.max(worst, damageFraction(battle, f, p, ms.id).frac);
      return worst;
    });
    const memo = new Map();
    const slotScore = (slot, a) => {
      const key = slot + JSON.stringify(a);
      if (!memo.has(key)) memo.set(key, g.scoreSlot(battle, sideId, slot, a, { threat, hits: [] }));
      return memo.get(key);
    };
    const scored = options.map(j => ({ j, v: j.reduce((s, a, slot) => s + slotScore(slot, a), 0) }));
    scored.sort((a, b) => b.v - a.v);
    const chosen = scored.slice(0, k);
    const inChosen = new Set(chosen.map(x => jointToString(x.j)));
    const tagOf = a => {
      if (a.kind === 'switch') return 'switch';
      if (a.kind !== 'move') return null;
      const mv = battle.dex.moves.get(a.id);
      if (mv.category === 'Status' || TACTICAL_ATTACKS.has(a.id)) return `${a.id}|${a.target}`;
      return `atk-target|${a.target}`; // each target of an attack at least once
    };
    const extras = [];
    const slots = options[0].length;
    for (let slot = 0; slot < slots; slot++) {
      const covered = new Set(chosen.map(x => tagOf(x.j[slot])));
      const bestPerTag = new Map();
      for (const x of scored) { // sorted: first hit = best joint containing that tag
        const t = tagOf(x.j[slot]);
        if (t && !covered.has(t) && !bestPerTag.has(t)) bestPerTag.set(t, x);
      }
      // status moves with several targets: keep only the best target per move id
      const byMove = new Map();
      for (const [t, x] of bestPerTag) {
        const key = t.startsWith('atk-target') ? t : t.split('|')[0];
        if (!byMove.has(key)) byMove.set(key, x);
      }
      for (const x of byMove.values()) if (!inChosen.has(jointToString(x.j))) { extras.push(x); inChosen.add(jointToString(x.j)); }
    }
    extras.sort((a, b) => b.v - a.v);
    return [...chosen, ...extras.slice(0, maxExtra)].map(x => x.j);
  }

  // Fast heuristic value of each joint action (greedy per-slot scores summed); used to break ties.
  heuristic(battle, sideId, joints) {
    const g = this.greedy;
    const foe = battle.sides.find(s => s.id !== sideId);
    const me = battle.getSide(sideId);
    const threat = me.active.map(p => {
      if (!p || p.fainted) return 0;
      let worst = 0;
      for (const f of foe.active) if (f && !f.fainted) for (const ms of f.moveSlots) worst = Math.max(worst, damageFraction(battle, f, p, ms.id).frac);
      return worst;
    });
    return joints.map(j => {
      try { return j.reduce((s, a, slot) => s + g.scoreSlot(battle, sideId, slot, a, { threat, hits: [] }), 0); } catch (e) { return 0; }
    });
  }

  // Play `depth` more turns with the fast heuristic policy for both sides, then evaluate.
  rollout(c, sideId, depth = this.depth) {
    for (let t = 0; t < depth && !c.ended; t++) {
      const startTurn = c.turn;
      let guard = 0;
      while (!c.ended && c.turn === startTurn && guard++ < 6) {
        let moved = false;
        for (const side of c.sides) {
          const req = side.activeRequest;
          if (!req || req.wait || side.isChoiceDone()) continue;
          let j;
          try { j = this.rolloutPolicy.choose(c, side.id, req); } catch (e) { j = null; }
          if (!j || !c.choose(side.id, jointToString(j))) { side.clearChoice?.(); c.choose(side.id, 'default'); }
          moved = true;
          if (c.ended) break;
        }
        if (!moved) break;
      }
    }
    return evaluate(c, sideId);
  }

  choose(battle, sideId, request) {
    const foeId = sideId === 'p1' ? 'p2' : 'p1';
    const foeSide = battle.getSide(foeId);
    const foeReq = foeSide.activeRequest;
    const mine = this.candidates(battle, sideId, request, this.k);
    // (analysis only) force an option into the list, e.g. to score another AI's choice: see test/second_opinion.cjs
    if (this.extraMine && !mine.some(m => jointToString(m) === jointToString(this.extraMine))) mine.push(this.extraMine);
    if (mine.length === 1) return mine[0];
    const foeActive = foeReq && !foeReq.wait && !foeReq.teamPreview && !foeSide.isChoiceDone();
    const theirs = foeActive ? this.candidates(battle, foeId, foeReq, this.kOpp, this.maxExtraOpp) : [null];
    const snapshot = JSON.stringify(battle.toJSON());
    // common random numbers: sample s of every cell uses the same battle seed (and the same
    // rollout-policy seed), so cells differ by the decisions, not by luck (crits, rolls, misses)
    // small positions (endgames): look at several futures, so a 10% miss or a crit is not ignored
    let samples = this.endgame && mine.length * theirs.length <= SMALL_MATRIX ? Math.max(this.samples, ENDGAME_SAMPLES) : this.samples;
    const aliveNow = battle.sides.reduce((n, sd) => n + sd.pokemon.filter(p => !p.fainted && p.hp > 0).length, 0);
    const deepEnd = this.endgame && aliveNow <= ENDGAME_MONS && battle.turn <= ENDGAME_MAX_TURN;
    // outcomes are win/loss: needs more samples (as many as the budget allows, 2..ENDGAME_PLAYOUTS)
    if (deepEnd) samples = Math.max(samples, Math.min(ENDGAME_PLAYOUTS, Math.max(2, Math.floor(ENDGAME_BUDGET / (mine.length * theirs.length * ENDGAME_DEPTH)))));
    const seeds = Array.from({ length: samples }, () => [this.prng.random(65536), this.prng.random(65536), this.prng.random(65536), this.prng.random(65536)]);
    const depth = deepEnd ? Math.max(this.depth, ENDGAME_DEPTH) : this.depth;
    // a repeated Protect only works with chance 1/counter: score both outcomes with their real odds instead of
    // letting one random sample decide (with 1 sample the AI believed a 1/3 Protect works 1 time in 3)
    const stallers = (joint, sd) => (joint || []).map((a, slot) => {
      const mon = battle.getSide(sd).active[slot];
      return a && a.kind === 'move' && PROTECTISH.has(a.id) && mon && mon.volatiles.stall
        ? { sd, slot, p: 1 / (mon.volatiles.stall.counter || 1) } : null;
    }).filter(Boolean);
    const sum = mine.map(() => theirs.map(() => 0)), cnt = mine.map(() => theirs.map(() => 0));
    const runCell = (i, j, seed) => {
      const st = [...stallers(mine[i], sideId), ...stallers(theirs[j], foeId)];
      let acc = 0;
      for (let mask = 0; mask < (1 << st.length); mask++) {
        let w = 1;
        st.forEach((x, k) => { w *= (mask >> k) & 1 ? x.p : 1 - x.p; });
        if (w <= 0) continue;
        const c = Battle.fromJSON(snapshot);
        c.prng = new PRNG(seed.slice());
        this.rolloutPolicy.prng = new AgentPRNG(seed[0] * 65536 + seed[1]);
        c.send = () => {};
        st.forEach((x, k) => {
          const mon = c.getSide(x.sd).active[x.slot];
          if ((mask >> k) & 1) delete mon.volatiles.stall;        // Protect works
          else mon.volatiles.stall.counter = 1e9;                  // Protect fails
        });
        let ok = c.choose(sideId, jointToString(mine[i]));
        if (theirs[j]) ok = c.choose(foeId, jointToString(theirs[j])) && ok;
        if (!ok) { acc += -50 * w; continue; }
        acc += w * (depth > 0 ? this.rollout(c, sideId, depth) : evaluate(c, sideId));
        c.destroy();
      }
      sum[i][j] += acc; cnt[i][j] += 1;
    };
    for (let i = 0; i < mine.length; i++) for (let j = 0; j < theirs.length; j++) for (const sd of seeds) runCell(i, j, sd);
    // tie-break: when simulated outcomes are (nearly) equal - e.g. "I faint before moving whatever I
    // pick" - prefer the option the damage heuristic likes, instead of a random one
    const h = this.heuristic(battle, sideId, mine);
    const hMin = Math.min(...h), hMax = Math.max(...h);
    const bonus = mine.map((_, i) => (hMax > hMin ? TIE_EPS * (h[i] - hMin) / (hMax - hMin) : 0));
    const matrix = () => sum.map((r, i) => r.map((v, j) => v / cnt[i][j] + bonus[i]));
    const solve = Mx => (theirs.length > 1 ? solveZeroSum(Mx) : (() => { const best = Mx.map(r => r[0]); const mx = Math.max(...best); return best.map(v => (v === mx ? 1 : 0)); })());
    let M = matrix();
    let x = solve(M);
    // refinement: one random sample per cell is noisy, and the equilibrium solver exploits noise (a dead option
    // with one lucky sample gets mixed in). Re-sample the rows we would play and the columns they would answer
    // with, across the whole matrix, then solve again.
    const rowMean = M.map(r => r.reduce((a, b) => a + b, 0) / r.length);
    const bestMean = Math.max(...rowMean);
    const suspicious = x.some((p, i) => p >= 0.05 && rowMean[i] < bestMean - REFINE_GAP);   // mixing in a clearly worse option
    if (REFINE_SAMPLES > 0 && suspicious && samples < 3 && mine.length * theirs.length > SMALL_MATRIX) {
      const y = theirs.length > 1 ? solveZeroSum(M[0].map((_, j) => M.map(r => -r[j]))) : [1];
      const rows = mine.map((_, i) => i).filter(i => x[i] >= 0.05 || rowMean[i] >= bestMean - 1e-9), cols = theirs.map((_, j) => j).filter(j => y[j] >= 0.05);
      const extra = Array.from({ length: REFINE_SAMPLES }, () => [this.prng.random(65536), this.prng.random(65536), this.prng.random(65536), this.prng.random(65536)]);
      const todo = new Set();
      for (const i of rows) for (const j of cols) todo.add(i * 1000 + j);
      for (const key of todo) for (const sd of extra) runCell(Math.floor(key / 1000), key % 1000, sd);
      M = matrix();
      x = solve(M);
    }
    if (SearchAgent.onDecision) SearchAgent.onDecision({ battle, sideId, mine, theirs, M: M.map(r => r.slice()), h, x });
    // sample from the equilibrium mix (drop tiny probabilities)
    const probs = x.map(p => (p < 0.05 ? 0 : p));
    const tot = probs.reduce((a, b) => a + b, 0) || 1;
    let r = this.prng.next() * tot;
    for (let i = 0; i < mine.length; i++) { r -= probs[i]; if (r <= 0) return mine[i]; }
    return mine[0];
  }
}

module.exports = { SearchAgent, evaluate, solveZeroSum };
