# Battle-log audit (74 games)

| Detector | Cases | Games | Per 100 games |
|---|---:|---:|---:|
| protect_fail | 29 | 24 | 39.2 |
| resisted_choice | 24 | 17 | 32.4 |
| move_fail | 24 | 16 | 32.4 |
| immune_target | 7 | 5 | 9.5 |
| protect_streak | 6 | 4 | 8.1 |
| mega_unused | 2 | 2 | 2.7 |
| absorbed | 2 | 1 | 2.7 |
| switch_loop | 1 | 1 | 1.4 |

## protect_fail

- 29x Protect failed (used again, or moved last)

**g0006 turn 2 p2 Sneasler**: Protect failed (used again, or moved last)
```
|faint|p1a: Basculegion
|switch|p1a: Floette|Floette-Eternal, L50, F|181/181
|turn|2
|detailschange|p1a: Floette|Floette-Mega, L50, F
|-mega|p1a: Floette|Floette|Floettite
|-ability|p1a: Floette|Fairy Aura
|move|p2a: Sneasler|Protect||[still]
|-fail|p2a: Sneasler
|move|p1b: Armarouge|Armor Cannon|p2b: Kingambit
|-supereffective|p2b: Kingambit
|-damage|p2b: Kingambit|0 fnt
|-unboost|p1b: Armarouge|def|1
```

**g0009 turn 2 p1 Basculegion**: Protect failed (used again, or moved last)
```
|move|p1a: Basculegion|Protect|p1a: Basculegion
|-singleturn|p1a: Basculegion|Protect
|move|p2a: Raichu|Fake Out|p1b: Pyroar
|-damage|p1b: Pyroar|141/162
|cant|p1b: Pyroar|flinch
|move|p2b: Basculegion|Last Respects|p1a: Basculegion
|-activate|p1a: Basculegion|move: Protect
|turn|2
|move|p1a: Basculegion|Protect||[still]
|-fail|p1a: Basculegion
|move|p2b: Basculegion|Aqua Jet|p1b: Pyroar
|-supereffective|p1b: Pyroar
|-damage|p1b: Pyroar|0 fnt
|faint|p1b: Pyroar
```

**g0011 turn 7 p2 Tyranitar**: Protect failed (used again, or moved last)
```
|-singleturn|p2b: Furfrou|Protect
|move|p2a: Tyranitar|Protect|p2a: Tyranitar
|-singleturn|p2a: Tyranitar|Protect
|move|p1b: Raichu|Focus Blast|p2a: Tyranitar
|-activate|p2a: Tyranitar|move: Protect
|turn|7
|move|p1a: Alcremie|Helping Hand|p1b: Raichu
|-singleturn|p1b: Raichu|Helping Hand|[of] p1a: Alcremie
|move|p2a: Tyranitar|Protect||[still]
|-fail|p2a: Tyranitar
|move|p1b: Raichu|Focus Blast|p2a: Tyranitar
|-supereffective|p2a: Tyranitar
|-damage|p2a: Tyranitar|0 fnt
```

**g0017 turn 3 p2 Basculegion**: Protect failed (used again, or moved last)
```
|switch|p1b: Luxray|Luxray, L50, M|187/187
|-ability|p1b: Luxray|Intimidate|boost
|-unboost|p2a: Basculegion|atk|1
|-unboost|p2b: Raichu|atk|1
|turn|3
|move|p1a: Raichu|Protect|p1a: Raichu
|-singleturn|p1a: Raichu|Protect
|move|p2a: Basculegion|Protect||[still]
|-fail|p2a: Basculegion
|move|p2b: Raichu|Focus Blast|p1a: Raichu
|-activate|p1a: Raichu|move: Protect
|move|p1b: Luxray|Supercell Slam|p2a: Basculegion
|-supereffective|p2a: Basculegion
```

## resisted_choice

- 2x Grassy Glide (0.5x) on Sneasler while High Horsepower is 2.0x
- 2x Grassy Glide (0.5x) on Armarouge while High Horsepower is 2.0x
- 1x Kowtow Cleave (0.5x) on Floette-Mega while Iron Head is 2.0x
- 1x Close Combat (0.5x) on Floette-Mega while Dire Claw is 2.0x
- 1x Fake Out (0.5x) on Tyranitar-Mega while Focus Blast is 4.0x
- 1x Grassy Glide (0.5x) on Garbodor while High Horsepower is 2.0x
- 1x Wood Hammer (0.5x) on Garbodor while High Horsepower is 2.0x
- 1x Fake Out (0.5x) on Tyranitar while Focus Blast is 4.0x

**g0001 turn 7 p1 Kingambit**: Kowtow Cleave (0.5x) on Floette-Mega while Iron Head is 2.0x
```
|move|p1b: Kingambit|Iron Head|p2a: Floette
|-activate|p2a: Floette|move: Protect
|move|p2b: Kingambit|Iron Head|p1a: Avalugg
|-activate|p1a: Avalugg|move: Protect
|turn|7
|move|p2a: Floette|Moonblast|p1b: Kingambit
|-damage|p1b: Kingambit|1/207
|move|p2b: Kingambit|Iron Head|p1a: Avalugg
|-supereffective|p1a: Avalugg
|-damage|p1a: Avalugg|6/202
|move|p1b: Kingambit|Kowtow Cleave|p2a: Floette
|-resisted|p2a: Floette
|-crit|p2a: Floette
|-damage|p2a: Floette|9/181
|move|p1a: Avalugg|Mountain Gale|p2a: Floette
```

**g0002 turn 2 p1 Rillaboom**: Grassy Glide (0.5x) on Sneasler while High Horsepower is 2.0x
```
|-crit|p2a: Sneasler
|-damage|p2a: Sneasler|92/156
|move|p1b: Pyroar|Hyper Voice|p2b: Armarouge|[spread] 
|-activate|p2a: Sneasler|move: Wide Guard
|-activate|p2b: Armarouge|move: Wide Guard
|cant|p2a: Sneasler|flinch
|-heal|p2a: Sneasler|101/156|[from] Grassy Terrain
|turn|2
|move|p2b: Armarouge|Wide Guard|p2b: Armarouge
|-singleturn|p2b: Armarouge|Wide Guard
|move|p1a: Rillaboom|Grassy Glide|p2a: Sneasler
|-resisted|p2a: Sneasler
|-damage|p2a: Sneasler|38/156
|move|p1b: Pyroar|Hyper Voice|p2b: Armarouge|[spread] 
```

**g0002 turn 3 p1 Rillaboom**: Grassy Glide (0.5x) on Sneasler while High Horsepower is 2.0x
```
|faint|p1b: Pyroar
|-enditem|p2a: Sneasler|White Herb
|-clearnegativeboost|p2a: Sneasler|[silent]
|-heal|p2a: Sneasler|47/156|[from] Grassy Terrain
|switch|p1b: Kingambit|Kingambit, L50, F|207/207
|turn|3
|move|p2a: Sneasler|Protect|p2a: Sneasler
|-singleturn|p2a: Sneasler|Protect
|move|p1a: Rillaboom|Grassy Glide|p2a: Sneasler
|-activate|p2a: Sneasler|move: Protect
|move|p2b: Armarouge|Armor Cannon|p1a: Rillaboom
|-supereffective|p1a: Rillaboom
|-damage|p1a: Rillaboom|0 fnt
```

**g0002 turn 8 p2 Sneasler**: Close Combat (0.5x) on Floette-Mega while Dire Claw is 2.0x
```
|switch|p2b: Camerupt|Camerupt, L50, M|177/177
|turn|8
|move|p2a: Sneasler|Close Combat|p1a: Floette
|-resisted|p1a: Floette
|-damage|p1a: Floette|0 fnt
|-unboost|p2a: Sneasler|def|1
|-unboost|p2a: Sneasler|spd|1
```

## move_fail

- 14x Sucker Punch failed
- 5x Helping Hand failed
- 2x Fake Out failed
- 2x Toxic failed
- 1x Encore failed

**g0004 turn 4 p2 Kingambit**: Sucker Punch failed
```
|move|p2a: Floette|Dazzling Gleam|p1a: Sneasler|[spread] 
|-activate|p1a: Sneasler|move: Wide Guard
|-activate|p1b: Armarouge|move: Wide Guard
|-heal|p1a: Sneasler|72/156|[from] Grassy Terrain
|-heal|p1b: Armarouge|127/160|[from] Grassy Terrain
|-heal|p2b: Kingambit|31/207|[from] Grassy Terrain
|turn|4
|move|p1b: Armarouge|Wide Guard|p1b: Armarouge
|-singleturn|p1b: Armarouge|Wide Guard
|move|p2b: Kingambit|Sucker Punch||[still]
|-fail|p2b: Kingambit
|move|p1a: Sneasler|Close Combat|p2b: Kingambit
|-supereffective|p2b: Kingambit
|-damage|p2b: Kingambit|0 fnt
|-unboost|p1a: Sneasler|def|1
```

**g0010 turn 8 p1 Lopunny**: Helping Hand failed
```
|-singleturn|p1a: Lopunny|Protect
|move|p2a: Golisopod|Iron Head|p1a: Lopunny
|-activate|p1a: Lopunny|move: Protect
|-heal|p1a: Lopunny|74/153|[from] item: Leftovers
|turn|8
|move|p1a: Lopunny|Helping Hand|p1: Alcremie|[notarget]
|-fail|p1a: Lopunny
|move|p2b: Luxray|Superpower|p1a: Lopunny
|-supereffective|p1a: Lopunny
|-damage|p1a: Lopunny|0 fnt
|-unboost|p2b: Luxray|atk|1
```

**g0022 turn 3 p1 Sneasler**: Fake Out failed
```
|faint|p1b: Basculegion
|move|p2a: Skarmory|Tailwind|p2a: Skarmory
|-sidestart|p2: p2|move: Tailwind
|switch|p1b: Houndoom|Houndoom, L50, F|151/151
|turn|3
|move|p1a: Sneasler|Fake Out||[still]
|-hint|Fake Out only works on your first turn out.
|-fail|p1a: Sneasler
|move|p2b: Raichu|Zap Cannon|p1a: Sneasler
|-damage|p1a: Sneasler|0 fnt
|faint|p1a: Sneasler
```

**g0032 turn 5 p1 Incineroar**: Fake Out failed
```
|-start|p2b: Charizard|Throat Chop|[silent]
|-weather|SunnyDay|[upkeep]
|-heal|p1b: Incineroar|21/202|[from] Grassy Terrain
|switch|p1a: Armarouge|Armarouge, L50, M|160/160
|turn|5
|move|p1b: Incineroar|Fake Out||[still]
|-hint|Fake Out only works on your first turn out.
|-fail|p1b: Incineroar
|move|p2a: Houndoom|Heat Wave|p1a: Armarouge|[spread] p1a,p1b
|-resisted|p1a: Armarouge
```

## immune_target

- 4x Toxic into Sneasler (Sneasler) - immune
- 2x Fake Out into Basculegion (Basculegion) - immune
- 1x Toxic into Kingambit (Kingambit) - immune

**g0054 turn 10 p1 Toxapex**: Toxic into Sneasler (Sneasler) - immune
```
|turn|10
|move|p2b: Sneasler|Dire Claw|p1b: Toxapex
|-resisted|p1b: Toxapex
|-damage|p1b: Toxapex|134/157
|move|p1b: Toxapex|Toxic|p2b: Sneasler
|-immune|p2b: Sneasler
|-heal|p1b: Toxapex|143/157|[from] item: Leftovers
|-damage|p2b: Sneasler|78/156|[from] move: Infestation|[partiallytrapped]
```

**g0054 turn 16 p1 Toxapex**: Toxic into Sneasler (Sneasler) - immune
```
|turn|16
|move|p2b: Sneasler|Close Combat|p1b: Toxapex
|-resisted|p1b: Toxapex
|-damage|p1b: Toxapex|89/157 par
|-unboost|p2b: Sneasler|def|1
|-unboost|p2b: Sneasler|spd|1
|move|p1b: Toxapex|Toxic|p2b: Sneasler
|-immune|p2b: Sneasler
|-heal|p1b: Toxapex|98/157 par|[from] item: Leftovers
|-damage|p2b: Sneasler|19/156|[from] move: Infestation|[partiallytrapped]
```

**g0054 turn 17 p1 Toxapex**: Toxic into Sneasler (Sneasler) - immune
```
|turn|17
|move|p2b: Sneasler|Close Combat|p1b: Toxapex
|-resisted|p1b: Toxapex
|-damage|p1b: Toxapex|57/157 par
|-unboost|p2b: Sneasler|def|1
|-unboost|p2b: Sneasler|spd|1
|move|p1b: Toxapex|Toxic|p2b: Sneasler
|-immune|p2b: Sneasler
|-heal|p1b: Toxapex|66/157 par|[from] item: Leftovers
|-damage|p2b: Sneasler|0 fnt|[from] move: Infestation|[partiallytrapped]
```

**g0055 turn 15 p1 Toxapex**: Toxic into Sneasler (Sneasler) - immune
```
|turn|15
|move|p2a: Sneasler|Dire Claw|p1b: Toxapex
|-resisted|p1b: Toxapex
|-damage|p1b: Toxapex|13/157 par
|move|p1b: Toxapex|Toxic|p2a: Sneasler
|-immune|p2a: Sneasler
|-heal|p1b: Toxapex|22/157 par|[from] item: Leftovers
```

## protect_streak

- 4x Protect-type move 3 turns in a row
- 2x Protect-type move 4 turns in a row

**g0045 turn 9 p2 Toxapex**: Protect-type move 3 turns in a row
```
|move|p1a: Alakazam|Encore|p2a: Toxapex
|-start|p2a: Toxapex|Encore
|move|p2a: Toxapex|Baneful Bunker||[still]
|-fail|p2a: Toxapex
|-heal|p2a: Toxapex|146/157|[from] item: Leftovers
|-damage|p1a: Alakazam|55/143 tox|[from] psn
|turn|9
|move|p2b: Basculegion|Protect||[still]
|-fail|p2b: Basculegion
|move|p2a: Toxapex|Baneful Bunker|p2a: Toxapex
|-singleturn|p2a: Toxapex|move: Protect
|move|p1b: Sneasler|Dire Claw|p2b: Basculegion
|-resisted|p2b: Basculegion
|-damage|p2b: Basculegion|52/196
```

**g0045 turn 10 p2 Toxapex**: Protect-type move 4 turns in a row
```
|-singleturn|p2a: Toxapex|move: Protect
|move|p1b: Sneasler|Dire Claw|p2b: Basculegion
|-resisted|p2b: Basculegion
|-damage|p2b: Basculegion|52/196
|move|p1a: Alakazam|Expanding Force|p2b: Basculegion
|-damage|p2b: Basculegion|0 fnt
|faint|p2b: Basculegion
|-heal|p2a: Toxapex|155/157|[from] item: Leftovers
|-damage|p1a: Alakazam|23/143 tox|[from] psn
|turn|10
|move|p2a: Toxapex|Baneful Bunker||[still]
|-fail|p2a: Toxapex
|move|p1b: Sneasler|Close Combat|p2a: Toxapex
|-resisted|p2a: Toxapex
```

**g0055 turn 13 p1 Toxapex**: Protect-type move 3 turns in a row
```
|-heal|p1b: Toxapex|54/157 par|[from] item: Leftovers
|-end|p2a: Sneasler|Infestation|[partiallytrapped]
|turn|13
|move|p1b: Toxapex|Baneful Bunker||[still]
|-fail|p1b: Toxapex
|move|p2a: Sneasler|Close Combat|p1b: Toxapex
|-resisted|p1b: Toxapex
```

**g0055 turn 14 p1 Toxapex**: Protect-type move 4 turns in a row
```
|-unboost|p2a: Sneasler|def|1
|-unboost|p2a: Sneasler|spd|1
|-heal|p1b: Toxapex|28/157 par|[from] item: Leftovers
|turn|14
|move|p1b: Toxapex|Baneful Bunker|p1b: Toxapex
|-singleturn|p1b: Toxapex|move: Protect
|move|p2a: Sneasler|Dire Claw|p1b: Toxapex
|-activate|p1b: Toxapex|move: Protect
```

## mega_unused

- 2x mega holder was active but no mega evolution

**g0056 turn 10 p2 Houndoom**: mega holder was active but no mega evolution
```
```

**g0061 turn 7 p1 Houndoom**: mega holder was active but no mega evolution
```
```

## absorbed

- 1x Close Combat absorbed by Heliolisk's Dry Skin
- 1x Draco Meteor absorbed by Heliolisk's Dry Skin

**g0073 turn 3 p2 Sneasler**: Close Combat absorbed by Heliolisk's Dry Skin
```
|-singleturn|p1b: Politoed|Protect
|move|p2b: Rillaboom|Grassy Glide|p1b: Politoed
|-activate|p1b: Politoed|move: Protect
|move|p1a: Heliolisk|Hyper Voice|p2b: Rillaboom|[spread] p2a,p2b
|-damage|p2a: Sneasler|65/156 brn
|-damage|p2b: Rillaboom|0 fnt
|faint|p2b: Rillaboom
|-damage|p1a: Heliolisk|120/138|[from] item: Life Orb
|move|p2a: Sneasler|Close Combat|p1b: Politoed
|-activate|p1b: Politoed|move: Protect
|-weather|RainDance|[upkeep]
|-heal|p1a: Heliolisk|137/138|[from] ability: Dry Skin
|-heal|p1a: Heliolisk|138/138|[from] Grassy Terrain
|-heal|p2a: Sneasler|74/156 brn|[from] Grassy Terrain
|-damage|p2a: Sneasler|65/156 brn|[from] brn
```

**g0073 turn 6 p2 Salamence**: Draco Meteor absorbed by Heliolisk's Dry Skin
```
|move|p2b: Lopunny|Helping Hand|p2a: Salamence
|-singleturn|p2a: Salamence|Helping Hand|[of] p2b: Lopunny
|move|p1b: Politoed|Protect|p1b: Politoed
|-singleturn|p1b: Politoed|Protect
|move|p1a: Heliolisk|Hyper Voice|p2a: Salamence|[spread] p2a,p2b
|-damage|p2a: Salamence|100/171
|-damage|p2b: Lopunny|50/153
|-damage|p1a: Heliolisk|125/138|[from] item: Life Orb
|move|p2a: Salamence|Draco Meteor|p1a: Heliolisk|[miss]
|-miss|p2a: Salamence|p1a: Heliolisk
|-weather|RainDance|[upkeep]
|-heal|p1a: Heliolisk|138/138|[from] ability: Dry Skin
|-heal|p2b: Lopunny|59/153|[from] item: Leftovers
|turn|7
```

## switch_loop

- 1x switched in 3 times, 3+ within 6 turns

**g0068 turn 7 p1 Ampharos**: switched in 3 times, 3+ within 6 turns
```
|-damage|p1b: Incineroar|0 fnt
|faint|p1b: Incineroar
|move|p1a: Sneasler|Close Combat|p2b: Raichu
|-damage|p2b: Raichu|0 fnt
|-unboost|p1a: Sneasler|def|1
|-unboost|p1a: Sneasler|spd|1
|faint|p2b: Raichu
|detailschange|p2: Raichu|Raichu, L50, M|[silent]
|-enditem|p1a: Sneasler|White Herb
|-clearnegativeboost|p1a: Sneasler|[silent]
|switch|p1b: Ampharos|Ampharos, L50, M|197/197
```