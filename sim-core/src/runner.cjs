// Runs one battle synchronously between two agents.
const { Battle, Teams } = require('pokemon-showdown');
const { AgentPRNG } = require('./prng.cjs');
const { jointToString } = require('./choices.cjs');
const { makeAgent } = require('./agents/index.cjs');

// If an agent crashes, play the simple greedy move instead of Showdown's 'default' (= move 1, often Protect)
function fallbackChoice(battle, sideId, req) {
  try {
    if (req.teamPreview) return 'default';
    const { GreedyAgent } = require('./agents/greedy.cjs');
    return jointToString(new GreedyAgent(new AgentPRNG(battle.turn + 1), { epsilon: 0 }).choose(battle, sideId, req));
  } catch (e) { return 'default'; }
}

function toPacked(team, format) {
  let sets;
  if (typeof team !== 'string') sets = team;
  else if (team.includes('\n') || team.includes('@') || team.includes('- ')) sets = Teams.import(team);
  else sets = Teams.unpack(team);
  // Showdown applies "Adjust Level" only in its validator (which we skip): enforce it here so
  // pasted teams without "Level: 50" never battle at level 100.
  const m = format && /Adjust Level\s*=\s*(\d+)/i.exec(format);
  if (m) for (const s of sets) s.level = +m[1];
  return Teams.pack(sets);
}

/**
 * @param {object} job {format, teamA, teamB, agentA, agentB, seed:int, maxTurns, keepLog, swapSides}
 * @returns {{winner:'a'|'b'|'tie', turns:number, log?:string[], brought?:object}}
 */
function runBattle(job) {
  const seed = job.seed >>> 0;
  const swap = !!job.swapSides;
  const [t1, t2] = swap ? [job.teamB, job.teamA] : [job.teamA, job.teamB];
  const [ag1, ag2] = swap ? [job.agentB, job.agentA] : [job.agentA, job.agentB];
  const battle = new Battle({
    formatid: job.format,
    seed: [seed & 0xffff, (seed >>> 16) & 0xffff, 0x1234, 0x5678],
  });
  battle.setPlayer('p1', { name: 'p1', team: toPacked(t1, job.format) });
  battle.setPlayer('p2', { name: 'p2', team: toPacked(t2, job.format) });
  const agents = {
    p1: makeAgent(ag1, new AgentPRNG(seed * 2 + 1)),
    p2: makeAgent(ag2, new AgentPRNG(seed * 2 + 2)),
  };
  const maxTurns = job.maxTurns || 150;
  let guard = 0;
  const errors = [];
  let leads = null;
  while (!battle.ended && battle.turn <= maxTurns && guard++ < 2000) {
    if (!leads && battle.turn >= 1) leads = Object.fromEntries(battle.sides.map(s => [s.id, s.active.filter(Boolean).map(p => p.set.species)]));
    let progressed = false;
    // simultaneous moves: BOTH sides decide on the same state before either choice is committed.
    // (Committing p1 first let p2's search simulate against p1's real move = p2 read p1's mind.)
    const pending = [];
    for (const side of battle.sides) {
      const req = side.activeRequest;
      if (!req || req.wait || side.isChoiceDone()) continue;
      const agent = agents[side.id];
      let choice;
      try {
        if (req.teamPreview) choice = agent.teamPreview(battle, side.id, req);
        else choice = jointToString(agent.choose(battle, side.id, req));
      } catch (e) {
        errors.push(`${side.id} agent error (turn ${battle.turn}): ${e.message} ${(e.stack||'').split('\n').slice(1, 4).join(' <- ')}`);
        choice = fallbackChoice(battle, side.id, req);
      }
      pending.push([side, choice]);
    }
    for (const [side, choice] of pending) {
      if (battle.ended) break;
      if (!battle.choose(side.id, choice)) {
        errors.push(`${side.id} invalid choice "${choice}" (turn ${battle.turn})`);
        side.clearChoice?.();
        battle.choose(side.id, 'default');
      }
      progressed = true;
      if (battle.ended) break;
    }
    if (!progressed) break;
  }
  let winner = 'tie';
  if (battle.winner === 'p1') winner = swap ? 'b' : 'a';
  else if (battle.winner === 'p2') winner = swap ? 'a' : 'b';
  const brought = {};
  for (const side of battle.sides) {
    const key = (side.id === 'p1') !== swap ? 'a' : 'b';
    brought[key] = {
      picked: side.pokemon.slice(0, battle.ruleTable.pickedTeamSize || side.pokemon.length).map(p => p.set.species),
      leads: (leads && leads[side.id]) || [],
      megaUsed: side.pokemon.some(p => p.species.isMega),
      survivors: side.pokemon.filter(p => !p.fainted && p.hp > 0).length,
    };
  }
  const out = { winner, turns: battle.turn, brought };
  if (errors.length) out.errors = errors.slice(0, 5);
  if (job.keepLog) out.log = battle.log.slice();
  battle.destroy();
  return out;
}

module.exports = { runBattle, toPacked, fallbackChoice };
