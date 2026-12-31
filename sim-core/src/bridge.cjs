// JSON-lines job server used by the Python app.
// stdin : {"id":..., "format":..., "teamA":..., "teamB":..., "agentA":..., "agentB":..., "games":N, "seedBase":S, "keepLogs":K}
// stdout: {"id":..., "ok":true, "games":N, "wins":{"a":..,"b":..,"tie":..}, "avgTurns":.., "results":[...per game summary...], "logs":[...]}
const os = require('os');
const path = require('path');
const readline = require('readline');
const { Worker } = require('worker_threads');

// Default: ~30% of the cores, so the PC stays usable. Override with SIM_WORKERS (e.g. overnight runs).
const nWorkers = Math.max(1, +(process.env.SIM_WORKERS || Math.floor(os.cpus().length * 0.3)));
// Lowest CPU priority: anything the user is doing comes first (SIM_PRIORITY=normal to disable).
if ((process.env.SIM_PRIORITY || 'low') !== 'normal') {
  try { os.setPriority(0, os.constants.priority.PRIORITY_LOW); } catch (e) { /* not permitted: ignore */ }
}
const workers = [];
const idle = [];
const queue = [];

function spawn() {
  const w = new Worker(path.join(__dirname, 'worker.cjs'));
  w.on('message', msg => { const cb = w._cb; w._cb = null; idle.push(w); pump(); cb(msg); });
  w.on('error', err => { const cb = w._cb; w._cb = null; if (cb) cb({ error: String(err && err.stack || err) }); });
  workers.push(w); idle.push(w);
}
for (let i = 0; i < nWorkers; i++) spawn();

function pump() {
  while (idle.length && queue.length) {
    const w = idle.pop();
    const { task, cb } = queue.shift();
    w._cb = cb;
    w.postMessage(task);
  }
}
function runTask(task) { return new Promise(res => { queue.push({ task, cb: res }); pump(); }); }

async function handle(req) {
  const games = req.games || 1;
  // search agents: one game per task, so a slow game never keeps other workers idle at the end of a batch
  const slow = [req.agentA, req.agentB].some(a => a && typeof a === "object" && a.name === "search");
  const chunk = slow ? 1 : Math.max(1, Math.ceil(games / (nWorkers * 2)));
  const tasks = [];
  for (let start = 0; start < games; start += chunk) {
    const seeds = [];
    for (let i = start; i < Math.min(games, start + chunk); i++) seeds.push(i);
    tasks.push(runTask({ ...req, seeds }));
  }
  const parts = await Promise.all(tasks);
  const wins = { a: 0, b: 0, tie: 0 };
  let turns = 0;
  const results = [], logs = [], errors = [];
  for (const p of parts) {
    if (p.error) { errors.push(p.error); continue; }
    for (const r of p.results) {
      wins[r.winner]++; turns += r.turns;
      if (r.log) { logs.push(r.log.join('\n')); delete r.log; }
      if (r.errors) errors.push(...r.errors);
      results.push(r);
    }
  }
  return { id: req.id, ok: errors.length === 0 || results.length > 0, games: results.length, wins, avgTurns: results.length ? turns / results.length : 0, results: req.summaries === false ? undefined : results, logs, errors: errors.slice(0, 10) };
}

const rl = readline.createInterface({ input: process.stdin });
rl.on('line', async line => {
  if (!line.trim()) return;
  let req;
  try { req = JSON.parse(line); } catch (e) { process.stdout.write(JSON.stringify({ ok: false, error: 'bad json' }) + '\n'); return; }
  if (req.cmd === 'matchups') {
    try { process.stdout.write(JSON.stringify({ id: req.id, ok: true, ...require('./matchups.cjs').matchups(req.teamA, req.teamB) }) + '\n'); }
    catch (e) { process.stdout.write(JSON.stringify({ id: req.id, ok: false, error: String(e.stack || e) }) + '\n'); }
    return;
  }
  if (req.cmd && req.cmd.startsWith('battle_')) {
    // interactive human-vs-AI battles (kept in this process; see interactive.cjs)
    try {
      const it = require('./interactive.cjs');
      const fn = { battle_start: it.start, battle_choose: it.choose, battle_hint: it.hint, battle_end: it.end }[req.cmd];
      if (!fn) throw new Error(`unknown command ${req.cmd}`);
      process.stdout.write(JSON.stringify({ ...fn(req), id: req.id }) + '\n');
    } catch (e) { process.stdout.write(JSON.stringify({ id: req.id, ok: false, error: String(e.message || e) }) + '\n'); }
    return;
  }
  if (req.cmd === 'ping') { process.stdout.write(JSON.stringify({ id: req.id, ok: true, workers: nWorkers }) + '\n'); return; }
  try {
    const out = await handle(req);
    process.stdout.write(JSON.stringify(out) + '\n');
  } catch (e) {
    process.stdout.write(JSON.stringify({ id: req.id, ok: false, error: String(e.stack || e) }) + '\n');
  }
});
rl.on('close', () => { for (const w of workers) w.terminate(); });
