// Small deterministic PRNG for agents (kept separate from the battle's own PRNG
// so agent randomness never changes battle RNG).
class AgentPRNG {
  constructor(seed) { this.s = (seed >>> 0) || 1; }
  next() {
    let t = (this.s += 0x6d2b79f5);
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  }
  random(n) { return Math.floor(this.next() * n); }
}
module.exports = { AgentPRNG };
