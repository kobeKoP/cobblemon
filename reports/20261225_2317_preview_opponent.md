# Team preview vs opponent

## Recommendation
- **Pick:** Mega Salamence, Rillaboom, Armarouge, Simipour
- **Lead (most used by the AI in the deep check):** Rillaboom + Salamence - won 39.2% of 120
- Equilibrium game win probability: **50.3%** -> Bo5: **50.5%**
- Mixed strategy across games (game theory, keeps you unpredictable): option 3: 49%; option 4: 12%; option 6: 39%
- Safest single bring (best worst case): option 1

## Pick-4 options vs their likely picks (game win %)

| Our option | Their opt 1 | Their opt 2 | Their opt 3 | Their opt 4 | Worst |
|---|---:|---:|---:|---:|---:|
| 1: Sneasler, Mega Salamence, Armarouge, Simipour | 40.0% | 45.0% | 55.0% | 55.0% | 40.0% |
| 2: Sneasler, Mega Salamence, Kingambit, Armarouge | 35.0% | 45.0% | 60.0% | 65.0% | 35.0% |
| 3: Mega Salamence, Rillaboom, Armarouge, Simipour | 35.0% | 70.0% | 60.0% | 50.0% | 35.0% |
| 4: Mega Salamence, Kingambit, Armarouge, Simipour | 65.0% | 35.0% | 55.0% | 20.0% | 20.0% |
| 5: Sneasler, Mega Salamence, Rillaboom, Armarouge | 20.0% | 55.0% | 65.0% | 35.0% | 20.0% |
| 6: Mega Salamence, Rillaboom, Kingambit, Armarouge | 65.0% | 30.0% | 75.0% | 60.0% | 30.0% |

- Their option 1 (est. likelihood 53%): Sneasler, Mega Salamence, Armarouge, Simipour
- Their option 2 (est. likelihood 41%): Sneasler, Mega Salamence, Kingambit, Armarouge
- Their option 3 (est. likelihood 0%): Mega Salamence, Rillaboom, Armarouge, Simipour
- Their option 4 (est. likelihood 5%): Mega Salamence, Kingambit, Armarouge, Simipour

_20 simulated games per cell with the `lite` search agent; ±20.1% margin per cell._

## Deep check of the recommendation (strong search agent)
### vs their option 1: Sneasler, Mega Salamence, Armarouge, Simipour
- **Game win rate: 47.5%** (95% CI 32.9% – 62.5%, 40 games)
- **Bo5 win probability: 45.3%** (range 20.4% – 72.5%)
- Bring: Mega Salamence, Rillaboom, Armarouge, Simipour
- Their likely bring: Sneasler, Mega Salamence, Armarouge, Simipour
- Leads that worked (sim):
  - Rillaboom + Salamence: 47.5% over 40 games
- Their most dangerous picks (their win rate when picked): Simipour 52.5%, Sneasler 52.5%, Salamence 52.5%

### vs their option 2: Sneasler, Mega Salamence, Kingambit, Armarouge
- **Game win rate: 47.5%** (95% CI 32.9% – 62.5%, 40 games)
- **Bo5 win probability: 45.3%** (range 20.4% – 72.5%)
- Bring: Mega Salamence, Rillaboom, Armarouge, Simipour
- Their likely bring: Sneasler, Mega Salamence, Kingambit, Armarouge
- Leads that worked (sim):
  - Rillaboom + Salamence: 47.5% over 40 games
- Their most dangerous picks (their win rate when picked): Kingambit 52.5%, Sneasler 52.5%, Salamence 52.5%

### vs their option 4: Mega Salamence, Kingambit, Armarouge, Simipour
- **Game win rate: 22.5%** (95% CI 12.3% – 37.5%, 40 games)
- **Bo5 win probability: 7.9%** (range 1.5% – 27.5%)
- Bring: Mega Salamence, Rillaboom, Armarouge, Simipour
- Their likely bring: Mega Salamence, Kingambit, Armarouge, Simipour
- Leads that worked (sim):
  - Rillaboom + Salamence: 22.5% over 40 games
- Their most dangerous picks (their win rate when picked): Kingambit 77.5%, Salamence 77.5%, Armarouge 77.5%

## Threats (from damage calcs)
| Their Pokémon | Speed | OHKOs our | 2HKOs our | Our best answers |
|---|---:|---|---|---|
| Mega Salamence | 172 | Sneasler, Mega Salamence, Rillaboom, Simipour | Armarouge | Mega Salamence 162% (Draco Meteor); Simipour 94% (Ice Beam); Armarouge 51% (Expanding Force) |
| Armarouge | 127 | Sneasler, Rillaboom, Kingambit | Mega Salamence, Simipour | Kingambit 108% (Kowtow Cleave); Mega Salamence 94% (Draco Meteor); Simipour 87% (Scald) |
| Sneasler | 172 | Simipour | Sneasler, Rillaboom, Kingambit, Armarouge | Armarouge 247% (Expanding Force); Rillaboom 121% (High Horsepower); Mega Salamence 120% (Hyper Voice) |
| Rillaboom | 111 | Sneasler, Simipour | Armarouge | Armarouge 155% (Armor Cannon); Mega Salamence 101% (Hyper Voice); Sneasler 91% (Dire Claw) |
| Kingambit | 70 | Armarouge | Sneasler, Simipour | Armarouge 132% (Armor Cannon); Sneasler 97% (Close Combat); Rillaboom 50% (High Horsepower) |
| Simipour | 168 | - | Mega Salamence, Armarouge | Rillaboom 310% (Wood Hammer); Sneasler 133% (Close Combat); Mega Salamence 122% (Draco Meteor) |

## Speed tiers (level 50, with set EVs/nature)
| Pokémon | Side | Speed |
|---|---|---:|
| Sneasler | **us** | 172 |
| Mega Salamence | **us** | 172 |
| Sneasler | them | 172 |
| Mega Salamence | them | 172 |
| Simipour | **us** | 168 |
| Simipour | them | 168 |
| Armarouge | **us** | 127 |
| Armarouge | them | 127 |
| Rillaboom | **us** | 111 |
| Rillaboom | them | 111 |
| Kingambit | **us** | 70 |
| Kingambit | them | 70 |

## Their likely game plans
- **Tailwind hyper offense** via salamencemega. Counter-play: Trick Room, opposing Tailwind, Fake Out on the setter, Taunt, Icy Wind/Electroweb speed drops
- **Fake Out + Intimidate cycling** via sneasler, salamencemega, rillaboom. Counter-play: Inner Focus, Clear Body, Defiant/Competitive, Covert Cloak, Psychic Terrain
- **Grassy Terrain** via rillaboom. Counter-play: opposing terrain, Fire/Flying/Poison, Wide Guard
- **Spread offense** via salamencemega, armarouge. Counter-play: Wide Guard, bulky resists, Intimidate

## Our sets for this match
```
Salamence @ Salamencite
Ability: Intimidate
Level: 50
EVs: 4 HP / 252 SpA / 252 Spe
Modest Nature
- Protect
- Hyper Voice
- Draco Meteor
- Tailwind

Rillaboom @ Miracle Seed
Ability: Grassy Surge
Level: 50
EVs: 188 HP / 252 Atk / 24 SpD / 44 Spe
Adamant Nature
- Grassy Glide
- Fake Out
- Wood Hammer
- High Horsepower

Armarouge @ Focus Sash
Ability: Weak Armor
Level: 50
EVs: 252 SpA / 4 SpD / 252 Spe
Modest Nature
- Expanding Force
- Armor Cannon
- Wide Guard
- Protect

Simipour @ Mystic Water
Ability: Torrent
Level: 50
EVs: 252 Atk / 4 SpA / 252 Spe
Hasty Nature
- Ice Beam
- Scald
- Taunt
- Protect
```