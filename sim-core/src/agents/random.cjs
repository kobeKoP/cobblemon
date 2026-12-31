const { jointActions } = require('../choices.cjs');

class RandomAgent {
  constructor(prng) { this.prng = prng; this.name = 'random'; }

  teamPreview(battle, sideId, request) {
    const n = request.side.pokemon.length;
    const order = [...Array(n).keys()].map(i => i + 1);
    for (let i = n - 1; i > 0; i--) { const j = this.prng.random(i + 1); [order[i], order[j]] = [order[j], order[i]]; }
    return `team ${order.join('')}`;
  }

  choose(battle, sideId, request) {
    const options = jointActions(request, battle.gameType);
    return options[this.prng.random(options.length)];
  }
}

module.exports = { RandomAgent };
