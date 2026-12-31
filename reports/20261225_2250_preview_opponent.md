# Team preview vs opponent

## Recommendation
- **Pick:** Sneasler, Mega Salamence, Kingambit, Armarouge
- **Lead (most used by the AI in the deep check):** Salamence + Sneasler - won 73.3% of 15
- Equilibrium game win probability: **62.5%** -> Bo5: **72.5%**
- Mixed strategy across games (game theory, keeps you unpredictable): option 1: 50%; option 5: 50%

## Pick-4 options vs their likely picks (game win %)

| Our option | Their opt 1 | Their opt 2 | Their opt 3 | Their opt 4 | Worst |
|---|---:|---:|---:|---:|---:|
| 1: Sneasler, Mega Salamence, Kingambit, Armarouge | 100.0% | 75.0% | 50.0% | 100.0% | 50.0% |
| 2: Sneasler, Rillaboom, Kingambit, Armarouge | 50.0% | 75.0% | 25.0% | 75.0% | 25.0% |
| 3: Sneasler, Mega Salamence, Rillaboom, Armarouge | 25.0% | 100.0% | 50.0% | 100.0% | 25.0% |
| 4: Sneasler, Kingambit, Armarouge, Simipour | 25.0% | 25.0% | 25.0% | 75.0% | 25.0% |
| 5: Sneasler, Mega Salamence, Armarouge, Simipour | 25.0% | 50.0% | 75.0% | 75.0% | 25.0% |
| 6: Sneasler, Rillaboom, Armarouge, Simipour | 25.0% | 75.0% | 25.0% | 25.0% | 25.0% |

- Their option 1 (est. likelihood 25%): Sneasler, Kingambit, Mega Floette, Armarouge
- Their option 2 (est. likelihood 0%): Sneasler, Kingambit, Mega Floette, Avalugg-Hisui
- Their option 3 (est. likelihood 75%): Sneasler, Mega Floette, Armarouge, Avalugg-Hisui
- Their option 4 (est. likelihood 0%): Sneasler, Rillaboom, Mega Floette, Avalugg-Hisui

_4 simulated games per cell with the `lite` search agent; ±35.0% margin per cell._

## Deep check of the recommendation (strong search agent)
### vs their option 1: Sneasler, Kingambit, Mega Floette, Armarouge
- **Game win rate: 50.0%** (95% CI 21.5% – 78.5%, 8 games)
- **Bo5 win probability: 50.0%** (range 7.0% – 93.0%)
- Bring: Sneasler, Mega Salamence, Kingambit, Armarouge
- Their likely bring: Sneasler, Kingambit, Mega Floette, Armarouge
- Leads that worked (sim):
  - Salamence + Sneasler: 42.9% over 7 games
- Their most dangerous picks (their win rate when picked): Kingambit 50.0%, Sneasler 50.0%, Floette-Eternal 50.0%

### vs their option 3: Sneasler, Mega Floette, Armarouge, Avalugg-Hisui
- **Game win rate: 100.0%** (95% CI 67.6% – 100.0%, 8 games)
- **Bo5 win probability: 100.0%** (range 80.3% – 100.0%)
- Bring: Sneasler, Mega Salamence, Kingambit, Armarouge
- Their likely bring: Sneasler, Mega Floette, Armarouge, Avalugg-Hisui
- Leads that worked (sim):
  - Salamence + Sneasler: 100.0% over 8 games
- Their most dangerous picks (their win rate when picked): Avalugg-Hisui 0.0%, Sneasler 0.0%, Floette-Eternal 0.0%

## Threats (from damage calcs)
| Their Pokémon | Speed | OHKOs our | 2HKOs our | Our best answers |
|---|---:|---|---|---|
| Armarouge | 127 | Sneasler, Rillaboom, Kingambit | Mega Salamence, Simipour | Kingambit 108% (Kowtow Cleave); Mega Salamence 94% (Draco Meteor); Simipour 87% (Scald) |
| Mega Floette | 122 | Mega Salamence, Simipour | Sneasler, Rillaboom, Kingambit | Sneasler 79% (Dire Claw); Kingambit 79% (Iron Head); Rillaboom 69% (Wood Hammer) |
| Avalugg-Hisui | 52 | Mega Salamence, Rillaboom | Sneasler, Armarouge, Simipour | Sneasler 144% (Close Combat); Mega Salamence 133% (Draco Meteor); Armarouge 126% (Armor Cannon) |
| Sneasler | 172 | Simipour | Sneasler, Rillaboom, Kingambit, Armarouge | Armarouge 247% (Expanding Force); Rillaboom 121% (High Horsepower); Mega Salamence 120% (Hyper Voice) |
| Rillaboom | 111 | Sneasler, Simipour | Armarouge | Armarouge 155% (Armor Cannon); Mega Salamence 101% (Hyper Voice); Sneasler 91% (Dire Claw) |
| Kingambit | 70 | Armarouge | Sneasler, Simipour | Armarouge 132% (Armor Cannon); Sneasler 97% (Close Combat); Rillaboom 50% (High Horsepower) |

## Speed tiers (level 50, with set EVs/nature)
| Pokémon | Side | Speed |
|---|---|---:|
| Sneasler | **us** | 172 |
| Mega Salamence | **us** | 172 |
| Sneasler | them | 172 |
| Simipour | **us** | 168 |
| Armarouge | **us** | 127 |
| Armarouge | them | 127 |
| Mega Floette | them | 122 |
| Rillaboom | **us** | 111 |
| Rillaboom | them | 111 |
| Kingambit | **us** | 70 |
| Kingambit | them | 70 |
| Avalugg-Hisui | them | 52 |

## Their likely game plans
- **Fake Out + Intimidate cycling** via sneasler, rillaboom. Counter-play: Inner Focus, Clear Body, Defiant/Competitive, Covert Cloak, Psychic Terrain
- **Grassy Terrain** via rillaboom. Counter-play: opposing terrain, Fire/Flying/Poison, Wide Guard
- **Setup sweeper** via floettemega. Counter-play: Haze/Clear Smog, Encore, Taunt, Roar/Whirlwind, Unaware, priority
- **Spread offense** via floettemega, armarouge, avalugghisui. Counter-play: Wide Guard, bulky resists, Intimidate

## Our sets for this match
```
Sneasler @ White Herb
Ability: Unburden
Level: 50
EVs: 4 HP / 252 Atk / 252 Spe
Adamant Nature
- Close Combat
- Dire Claw
- Protect
- Fake Out

Salamence @ Salamencite
Ability: Intimidate
Level: 50
EVs: 4 HP / 252 SpA / 252 Spe
Modest Nature
- Protect
- Hyper Voice
- Draco Meteor
- Tailwind

Kingambit @ Chople Berry
Ability: Defiant
Level: 50
EVs: 252 HP / 196 Atk / 60 Def
Adamant Nature
- Kowtow Cleave
- Sucker Punch
- Iron Head
- Protect

Armarouge @ Focus Sash
Ability: Weak Armor
Level: 50
EVs: 252 SpA / 4 SpD / 252 Spe
Modest Nature
- Expanding Force
- Armor Cannon
- Wide Guard
- Protect
```