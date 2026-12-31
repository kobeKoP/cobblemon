const runner = require('../src/runner.cjs');
const choices = require('../src/choices.cjs');
const orig = choices.jointActions;
const { Battle } = require('pokemon-showdown');
const origChoose = Battle.prototype.choose;
let shown = 0;
Battle.prototype.choose = function (sid, input) {
  const ok = origChoose.call(this, sid, input);
  if (!ok && shown++ < 2) { const s = this.getSide(sid); console.log(input, JSON.stringify(s.activeRequest.forceSwitch), s.activeRequest.side.pokemon.map(p => p.ident + ' ' + p.condition + ' act=' + p.active), 'err:', s.choice.error); }
  return ok;
};
process.argv[2] = '40';
require('./smoke.cjs');
