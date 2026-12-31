const { parentPort } = require('worker_threads');
const { runBattle } = require('./runner.cjs');

parentPort.on('message', task => {
  try {
    const results = [];
    for (const i of task.seeds) {
      const r = runBattle({
        format: task.format, teamA: task.teamA, teamB: task.teamB,
        agentA: task.agentA || 'greedy', agentB: task.agentB || 'greedy',
        seed: (task.seedBase || 0) * 100003 + i + 1,
        swapSides: i % 2 === 1, // remove side bias
        keepLog: i < (task.keepLogs || 0),
        maxTurns: task.maxTurns,
      });
      results.push(r);
    }
    parentPort.postMessage({ results });
  } catch (e) {
    parentPort.postMessage({ error: String(e.stack || e) });
  }
});
