# Second opinion on the pro AI

2 decisions re-checked by a much deeper search (oracle: 10x8 options, 4 samples, 2-turn rollouts, endgame playouts).

| measure | value |
|---|---:|
| oracle also plays the pro pick (in its mix) | 100% |
| regret 0 (same value) | 100% |
| small regret (< 1 = under half a Pokemon) | 100% |
| clear mistake (>= 1) | 0.0% |
| blunder (>= 2.5 = a Pokemon) | 0.0% |
| mean regret | 0.00 |
| median regret | 0.00 |

| phase | decisions | mean regret | mistakes >= 1 |
|---|---:|---:|---:|
| midgame | 2 | 0.00 | 0% |

## Biggest disagreements

- **regret 0.00** game 1 (Mega Raichu Y Tailwind Offense vs Mega Raichu Y Fake Out Balance, seed 31338) turn 5 p1: - + Pyroar 100% vs Armarouge 100% + Basculegion 29%
  - pro: `pass, move 3 2` / oracle best: `pass, move 3 2` / oracle mix: [['pass, move 3 2', 1]]
- **regret 0.00** game 0 (Mega Salamence Tailwind Offense vs Mega Floette Setup Sweep, seed 31337) turn 3 p1: Armarouge 100% + Camerupt 100% vs Floette 100% + Kingambit 25%
  - pro: `move 3, move 1 2` / oracle best: `move 3, move 1 2` / oracle mix: [['move 2 1, move 1 2', 0.18], ['move 3, move 1 2', 0.79]]