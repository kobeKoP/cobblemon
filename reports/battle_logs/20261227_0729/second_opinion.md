# Second opinion on the pro AI

203 decisions re-checked by a much deeper search (oracle: 10x8 options, 4 samples, 2-turn rollouts, endgame playouts).

| measure | value |
|---|---:|
| oracle also plays the pro pick (in its mix) | 61% |
| regret 0 (same value) | 53% |
| small regret (< 1 = under half a Pokemon) | 74% |
| clear mistake (>= 1) | 26.1% |
| blunder (>= 2.5 = a Pokemon) | 17.2% |
| mean regret | 4.89 |
| median regret | 0.03 |

| phase | decisions | mean regret | mistakes >= 1 |
|---|---:|---:|---:|
| early (turn <= 2) | 72 | 2.14 | 17% |
| endgame (<= 3 left) | 39 | 3.55 | 8% |
| midgame | 92 | 7.60 | 41% |

## Biggest disagreements

- **regret 99.75** game 16 (Mega Raichu Y + Rillaboom Fake Out Balance vs Mega Salamence + Rillaboom Tailwind Offense, seed 31353) turn 9 p1: Armarouge 84% + - vs Armarouge 31% + -
  - pro: `move 1 2, pass` / oracle best: `move 1 1, pass` / oracle mix: [['move 1 1, pass', 0.34], ['move 2 1, pass', 0.34], ['move 4, pass', 0.31]]
- **regret 97.14** game 34 (Mega Raichu Y + Rillaboom Tailwind Offense vs Mega Salamence + Rillaboom Tailwind Offense, seed 31371) turn 3 p2: Salamence 90% + - vs Kommo-o 97% + -
  - pro: `pass, switch 4` / oracle best: `pass, switch 3` / oracle mix: [['pass, switch 3', 1]]
- **regret 94.99** game 49 (Mega Salamence + Incineroar Trick Room vs Mega Salamence + Sneasler Tailwind Offense, seed 31386) turn 11 p1: Toxapex 69% + Sneasler 4% vs Indeedee 19% + Toxapex 88%
  - pro: `move 2 1, move 2 1` / oracle best: `move 2 2, move 1 1` / oracle mix: [['move 2 2, move 1 1', 0.96]]
- **regret 58.33** game 31 (Mega Froslass Snow vs Mega Raichu Y + Incineroar Fake Out Balance, seed 31368) turn 6 p1: Toxapex 100% + Basculegion 64% vs Armarouge 100% + Froslass 1%
  - pro: `move 3, move 2 2` / oracle best: `move 2 2, move 4` / oracle mix: [['move 2 2, move 4', 0.99]]
- **regret 56.64** game 40 (Mega Floette + Sneasler Setup Sweep vs Mega Raichu Y + Basculegion-Male Tailwind Offense, seed 31377) turn 2 p2: Pyroar 100% + Armarouge 63% vs Floette 100% + Kingambit 100%
  - pro: `move 3 2, switch 4` / oracle best: `switch 4, move 2 2` / oracle mix: [['move 1, move 2 2', 0.05], ['switch 4, move 2 2', 0.57], ['move 3 2, move 3', 0.36]]
- **regret 47.22** game 10 (Mega Salamence Trick Room vs Mega Dragonite + Rillaboom Trick Room, seed 31347) turn 3 p2: - + Dragonite 100% vs Avalugg 10% + -
  - pro: `switch 4, pass` / oracle best: `switch 3, pass` / oracle mix: [['switch 3, pass', 1]]
- **regret 44.25** game 14 (Mega Salamence + Incineroar Trick Room vs Mega Salamence + Sneasler Tailwind Offense, seed 31351) turn 9 p2: Sneasler 100% + Toxapex 54% vs Toxapex 96% + Gliscor 81%
  - pro: `move 4 2, move 1 2` / oracle best: `move 4 2, move 4` / oracle mix: [['move 4 2, move 4', 0.99]]
- **regret 39.63** game 56 (Mega Raichu Y Tailwind Offense vs Mega Floette + Sneasler Setup Sweep, seed 31393) turn 5 p2: Pyroar 5% + Furfrou 40% vs Armarouge 100% + Pyroar 100%
  - pro: `move 2, move 2` / oracle best: `switch 4, move 2` / oracle mix: [['switch 4, move 2', 0.67], ['switch 4, move 4 2', 0.32]]
- **regret 38.53** game 6 (Mega Raichu Y + Rillaboom Fake Out Balance vs Mega Raichu Y + Incineroar Fake Out Balance, seed 31343) turn 8 p2: Armarouge 79% + Raichu 35% vs Furfrou 34% + Dragonite 71%
  - pro: `move 1 2, move 3 1` / oracle best: `move 3, move 3 1` / oracle mix: [['move 3, move 3 1', 0.99]]
- **regret 33.40** game 16 (Mega Raichu Y + Rillaboom Fake Out Balance vs Mega Salamence + Rillaboom Tailwind Offense, seed 31353) turn 7 p2: Armarouge 89% + Salamence 42% vs Armarouge 100% + Rillaboom 100%
  - pro: `move 4, move 2` / oracle best: `move 2 2, move 1` / oracle mix: [['move 2 2, move 1', 0.99]]
- **regret 30.86** game 55 (Mega Raichu Y Balance vs Mega Raichu Y Fake Out Balance, seed 31392) turn 4 p2: Alcremie 24% + Raichu 62% vs Luxray 18% + Raichu 46%
  - pro: `move 2, move 3 1` / oracle best: `move 2, move 3 2` / oracle mix: [['move 2, move 3 2', 1]]
- **regret 27.00** game 10 (Mega Salamence Trick Room vs Mega Dragonite + Rillaboom Trick Room, seed 31347) turn 4 p2: Indeedee 100% + Dragonite 100% vs Avalugg 10% + Stunfisk 100%
  - pro: `move 3 2, move 4` / oracle best: `move 3 2, move 1 1` / oracle mix: [['move 3 2, move 1 1', 0.58], ['move 3 1, switch 3', 0.11], ['switch 3, move 4', 0.3]]
- **regret 24.61** game 57 (Mega Tyranitar Tailwind Offense vs Mega Floette + Sneasler Setup Sweep, seed 31394) turn 6 p1: Pyroar 100% + Floette 100% vs - + Tyranitar 100%
  - pro: `move 3 2, move 3` / oracle best: `move 3 2, move 4 2` / oracle mix: [['move 3 2, move 4 2', 0.53], ['move 2, move 4 2', 0.46]]
- **regret 23.45** game 39 (Mega Floette + Sneasler Setup Sweep vs Mega Tyranitar Tailwind Offense, seed 31376) turn 2 p1: Sneasler 78% + Rillaboom 100% vs Rillaboom 100% + Pyroar 86%
  - pro: `move 1 2, switch 3` / oracle best: `move 1 2, move 1 1` / oracle mix: [['move 3, move 4 2', 0.57], ['move 1 2, move 1 1', 0.43]]
- **regret 21.42** game 28 (Mega Dragonite Trick Room vs Sneasler Trick Room, seed 31365) turn 2 p1: Sneasler 100% + Indeedee 100% vs Pyroar 100% + Kingambit 100%
  - pro: `move 1 1, move 1` / oracle best: `move 1 1, move 2 -1` / oracle mix: [['move 1 2, move 4', 0.64], ['move 1 1, move 2 -1', 0.36]]
- **regret 21.42** game 46 (Mega Dragonite + Rillaboom Trick Room vs Mega Charizard Y Fake Out Balance, seed 31383) turn 2 p1: - + Indeedee 100% vs Kingambit 100% + Rillaboom 100%
  - pro: `switch 3, pass` / oracle best: `switch 4, pass` / oracle mix: [['switch 4, pass', 1]]
- **regret 19.73** game 14 (Mega Salamence + Incineroar Trick Room vs Mega Salamence + Sneasler Tailwind Offense, seed 31351) turn 10 p1: Toxapex 100% + Gliscor 62% vs Sneasler 100% + Toxapex 47%
  - pro: `switch 4, move 3 1` / oracle best: `move 4, move 3 1` / oracle mix: [['move 4, move 3 1', 0.22], ['move 2 2, move 3 1', 0.21], ['move 2 1, move 3 1', 0.21], ['move 2 2, move 1 1', 0.21], ['move 4, move 4', 0.15]]
- **regret 17.88** game 48 (Mega Salamence + Sneasler Tailwind Offense vs Mega Floette Rain, seed 31385) turn 5 p1: Pidgeot 100% + Armarouge 100% vs Floette 100% + Armarouge 7%
  - pro: `move 3, move 2 2` / oracle best: `move 1 2, move 2 2` / oracle mix: [['move 1 2, move 2 2', 0.42], ['move 3, move 3', 0.57]]
- **regret 15.27** game 3 (Mega Raichu Y Fake Out Balance vs Mega Raichu Y Tailwind Offense, seed 31340) turn 5 p1: Floette 17% + Absol 100% vs Pyroar 67% + Golisopod 78%
  - pro: `move 4 1, move 2 1` / oracle best: `move 4 2, move 4 1` / oracle mix: [['move 4 2, move 4 1', 0.53], ['move 1, move 2 1', 0.19], ['move 4 2, move 1 1', 0.27]]
- **regret 13.99** game 13 (Mega Salamence + Sneasler Tailwind Offense vs Mega Floette Rain, seed 31350) turn 6 p1: Floette 100% + - vs Salamence 100% + Armarouge 42%
  - pro: `move 2, pass` / oracle best: `move 1, pass` / oracle mix: [['move 1, pass', 0.81], ['move 4 2, pass', 0.14]]
- **regret 13.74** game 41 (Mega Raichu Y + Rillaboom Fake Out Balance vs Mega Dragonite Tailwind Offense, seed 31378) turn 7 p2: Furfrou 38% + Dragonite 100% vs Armarouge 8% + Dragonite 51%
  - pro: `move 4 2, move 4` / oracle best: `move 2, move 4` / oracle mix: [['move 2, move 4', 0.33], ['move 2, move 1 2', 0.33], ['move 4 2, move 1 1', 0.33]]
- **regret 13.28** game 30 (Mega Ampharos Fake Out Balance vs Mega Salamence + Incineroar Trick Room, seed 31367) turn 7 p2: Houndoom 100% + Toxapex 27% vs Ampharos 8% + Sneasler 100%
  - pro: `move 1, move 2 1` / oracle best: `move 2 1, move 2 1` / oracle mix: [['move 1, move 4', 0.09], ['move 2 1, move 2 1', 0.56], ['move 2 1, move 2 2', 0.34]]
- **regret 12.34** game 16 (Mega Raichu Y + Rillaboom Fake Out Balance vs Mega Salamence + Rillaboom Tailwind Offense, seed 31353) turn 4 p2: Lopunny 25% + Salamence 95% vs Armarouge 100% + Raichu 52%
  - pro: `move 4, move 3 2` / oracle best: `move 3 1, move 3 2` / oracle mix: [['move 3 1, move 3 2', 0.58], ['move 3 2, move 4', 0.22], ['move 2 -2, move 2', 0.15]]
- **regret 11.68** game 58 (Mega Raichu Y + Basculegion-Male Tailwind Offense vs Mega Raichu Y + Rillaboom Fake Out Balance, seed 31395) turn 6 p2: Pyroar 100% + Furfrou 71% vs Raichu 58% + Pyroar 100%
  - pro: `move 3 1, move 4 2` / oracle best: `move 3 1, move 3 2` / oracle mix: [['move 3 1, move 1', 0.56], ['move 3 1, move 3 2', 0.43]]
- **regret 11.51** game 54 (Mega Salamence + Sneasler Tailwind Offense vs Mega Floette Setup Sweep, seed 31391) turn 6 p1: Armarouge 36% + Pyroar 100% vs - + Floette 100%
  - pro: `move 2 2, move 3 2` / oracle best: `move 1 1, move 3 2` / oracle mix: [['move 1 1, move 3 2', 0.99]]