const { RandomAgent } = require('./random.cjs');
const { GreedyAgent } = require('./greedy.cjs');
const { SearchAgent } = require('./search.cjs');

const REGISTRY = {
  random: (prng, opts) => new RandomAgent(prng, opts),
  greedy: (prng, opts) => new GreedyAgent(prng, opts),
  search: (prng, opts) => new SearchAgent(prng, opts),
};

/** spec: "greedy" or {name:"greedy", epsilon:0.1} */
function makeAgent(spec, prng) {
  const name = typeof spec === 'string' ? spec : spec.name;
  const opts = typeof spec === 'string' ? {} : spec;
  const f = REGISTRY[name];
  if (!f) throw new Error(`unknown agent ${name}; known: ${Object.keys(REGISTRY).join(', ')}`);
  return f(prng, opts);
}

module.exports = { makeAgent, REGISTRY };
