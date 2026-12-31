# Battle-log audit (666 games)

| Detector | Cases | Games | Per 100 games |
|---|---:|---:|---:|
| move_fail | 295 | 158 | 44.3 |
| protect_fail | 214 | 181 | 32.1 |
| resisted_choice | 132 | 105 | 19.8 |
| protect_streak | 52 | 41 | 7.8 |
| immune_target | 51 | 24 | 7.7 |
| tanked_stat_spam | 26 | 13 | 3.9 |
| struggle | 7 | 3 | 1.1 |
| trickroom_cancel | 3 | 3 | 0.5 |
| long_game | 3 | 3 | 0.5 |
| switch_loop | 2 | 2 | 0.3 |
| spread_hurts_partner | 1 | 1 | 0.2 |

## move_fail

- 176x Sucker Punch failed
- 43x Fake Out failed
- 37x Helping Hand failed
- 10x Thunder Wave failed par
- 8x Wide Guard failed
- 6x Toxic failed
- 4x Yawn failed
- 2x Tailwind failed

**g0001 turn 8 p2 Kingambit**: Sucker Punch failed
```
|turn|8
|move|p1a: Avalugg|Protect|p1a: Avalugg
|-singleturn|p1a: Avalugg|Protect
|move|p2b: Kingambit|Sucker Punch||[still]
|-fail|p2b: Kingambit
|move|p1b: Kingambit|Kowtow Cleave|p2b: Kingambit
|-resisted|p2b: Kingambit
|-damage|p2b: Kingambit|132/207
```

**g0003 turn 3 p2 Kingambit**: Sucker Punch failed
```
|move|p2a: Pyroar|Fire Blast|p1a: Rillaboom
|-supereffective|p1a: Rillaboom
|-damage|p1a: Rillaboom|0 fnt
|faint|p1a: Rillaboom
|switch|p1a: Kingambit|Kingambit, L50, F|207/207
|turn|3
|switch|p1b: Camerupt|Camerupt, L50, F|177/177
|move|p2b: Kingambit|Sucker Punch||[still]
|-fail|p2b: Kingambit
|move|p2a: Pyroar|Fire Blast|p1b: Camerupt
|-resisted|p1b: Camerupt
|-damage|p1b: Camerupt|123/177
|move|p1a: Kingambit|Kowtow Cleave|p2a: Pyroar
```

**g0003 turn 6 p1 Kingambit**: Sucker Punch failed
```
|-supereffective|p2a: Floette
|-damage|p2a: Floette|5/181
|move|p2b: Kingambit|Kowtow Cleave|p1b: Camerupt
|-damage|p1b: Camerupt|34/177
|-heal|p2a: Floette|16/181|[from] Grassy Terrain
|-heal|p1b: Camerupt|45/177|[from] Grassy Terrain
|-heal|p1a: Kingambit|78/207|[from] Grassy Terrain
|-fieldend|move: Grassy Terrain
|turn|6
|move|p1a: Kingambit|Sucker Punch||[still]
|-fail|p1a: Kingambit
|move|p2b: Kingambit|Sucker Punch|p1b: Camerupt
|-damage|p1b: Camerupt|0 fnt
|faint|p1b: Camerupt
|move|p2a: Floette|Calm Mind|p2a: Floette
```

**g0003 turn 7 p1 Kingambit**: Sucker Punch failed
```
|-damage|p1b: Camerupt|0 fnt
|faint|p1b: Camerupt
|move|p2a: Floette|Calm Mind|p2a: Floette
|-boost|p2a: Floette|spa|1
|-boost|p2a: Floette|spd|1
|switch|p1b: Armarouge|Armarouge, L50, F|160/160
|turn|7
|move|p1a: Kingambit|Sucker Punch||[still]
|-fail|p1a: Kingambit
|move|p1b: Armarouge|Armor Cannon|p2b: Kingambit
|-supereffective|p2b: Kingambit
|-damage|p2b: Kingambit|0 fnt
|-unboost|p1b: Armarouge|def|1
```

## protect_fail

- 214x Protect failed (used again, or moved last)

**g0001 turn 7 p2 Floette**: Protect failed (used again, or moved last)
```
|-singleturn|p2a: Floette|Protect
|move|p1a: Avalugg|Protect|p1a: Avalugg
|-singleturn|p1a: Avalugg|Protect
|move|p1b: Kingambit|Iron Head|p2a: Floette
|-activate|p2a: Floette|move: Protect
|move|p2b: Kingambit|Iron Head|p1a: Avalugg
|-activate|p1a: Avalugg|move: Protect
|turn|7
|move|p2a: Floette|Protect||[still]
|-fail|p2a: Floette
|move|p2b: Kingambit|Iron Head|p1a: Avalugg
|-supereffective|p1a: Avalugg
|-damage|p1a: Avalugg|6/202
|move|p1b: Kingambit|Iron Head|p2a: Floette
```

**g0008 turn 5 p2 Armarouge**: Protect failed (used again, or moved last)
```
|-heal|p2b: Armarouge|21/160|[from] Grassy Terrain
|-heal|p1a: Stunfisk|210/216|[from] Grassy Terrain
|switch|p1b: Sneasler|Sneasler, L50, F|146/156
|turn|5
|move|p1b: Sneasler|Protect|p1b: Sneasler
|-singleturn|p1b: Sneasler|Protect
|move|p2b: Armarouge|Protect||[still]
|-fail|p2b: Armarouge
|move|p2a: Salamence|Hyper Voice|p1a: Stunfisk|[spread] p1a
|-activate|p1b: Sneasler|move: Protect
|-resisted|p1a: Stunfisk
```

**g0008 turn 6 p1 Sneasler**: Protect failed (used again, or moved last)
```
|-heal|p1b: Sneasler|155/156|[from] Grassy Terrain
|-heal|p1a: Stunfisk|203/216|[from] Grassy Terrain
|-fieldend|move: Grassy Terrain
|switch|p2b: Sneasler|Sneasler, L50, M|156/156
|turn|6
|move|p1b: Sneasler|Protect||[still]
|-fail|p1b: Sneasler
|move|p2a: Salamence|Hyper Voice|p1b: Sneasler|[spread] p1a,p1b
|-resisted|p1a: Stunfisk
```

**g0014 turn 7 p1 Basculegion**: Protect failed (used again, or moved last)
```
|-resisted|p2a: Armarouge
|-damage|p2a: Armarouge|114/160
|-damage|p2b: Kingambit|122/207
|turn|7
|move|p2a: Armarouge|Protect|p2a: Armarouge
|-singleturn|p2a: Armarouge|Protect
|move|p1a: Basculegion|Protect||[still]
|-fail|p1a: Basculegion
|move|p2b: Kingambit|Sucker Punch||[still]
|-fail|p2b: Kingambit
|move|p1b: Floette|Moonblast|p2b: Kingambit
|-damage|p2b: Kingambit|0 fnt
```

## resisted_choice

- 19x Grassy Glide (0.5x) on Armarouge while High Horsepower is 2.0x
- 17x Grassy Glide (0.5x) on Sneasler while High Horsepower is 2.0x
- 7x Grassy Glide (0.5x) on Pyroar while High Horsepower is 2.0x
- 7x Wood Hammer (0.5x) on Armarouge while High Horsepower is 2.0x
- 7x Heat Wave (0.5x) on Dragonite-Mega while Dragon Pulse is 2.0x
- 5x Wood Hammer (0.5x) on Kingambit while High Horsepower is 2.0x
- 5x Wood Hammer (0.5x) on Sneasler while High Horsepower is 2.0x
- 5x Grassy Glide (0.5x) on Kingambit while High Horsepower is 2.0x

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

**g0005 turn 6 p2 Rillaboom**: Wood Hammer (0.5x) on Kingambit while High Horsepower is 2.0x
```
|-heal|p1b: Kingambit|25/207|[from] Grassy Terrain
|-fieldend|move: Grassy Terrain
|turn|6
|move|p1b: Kingambit|Protect|p1b: Kingambit
|-singleturn|p1b: Kingambit|Protect
|move|p2b: Floette|Dazzling Gleam|p1a: Camerupt|[spread] p1a
|-activate|p1b: Kingambit|move: Protect
|-resisted|p1a: Camerupt
|-damage|p1a: Camerupt|0 fnt
|faint|p1a: Camerupt
|move|p2a: Rillaboom|Wood Hammer|p1b: Kingambit
|-activate|p1b: Kingambit|move: Protect
```

**g0006 turn 2 p1 Rillaboom**: Grassy Glide (0.5x) on Sneasler while High Horsepower is 2.0x
```
|move|p1a: Rillaboom|Fake Out|p2a: Sneasler
|-damage|p2a: Sneasler|115/156
|move|p1b: Pyroar|Hyper Voice|p2b: Armarouge|[spread] 
|-activate|p2a: Sneasler|move: Wide Guard
|-activate|p2b: Armarouge|move: Wide Guard
|cant|p2a: Sneasler|flinch
|-heal|p2a: Sneasler|124/156|[from] Grassy Terrain
|turn|2
|move|p2b: Armarouge|Wide Guard|p2b: Armarouge
|-singleturn|p2b: Armarouge|Wide Guard
|move|p1a: Rillaboom|Grassy Glide|p2a: Sneasler
|-resisted|p2a: Sneasler
|-damage|p2a: Sneasler|64/156
|move|p1b: Pyroar|Hyper Voice|p2b: Armarouge|[spread] 
```

## protect_streak

- 44x Protect-type move 3 turns in a row
- 7x Protect-type move 4 turns in a row
- 1x Protect-type move 5 turns in a row

**g0075 turn 18 p2 Basculegion**: Protect-type move 3 turns in a row
```
|-singleturn|p2a: Basculegion|Protect
|move|p1a: Golisopod|Sucker Punch||[still]
|-fail|p1a: Golisopod
|turn|18
|move|p2a: Basculegion|Protect||[still]
|-fail|p2a: Basculegion
|move|p2b: Alcremie|Protect|p2b: Alcremie
|-singleturn|p2b: Alcremie|Protect
```

**g0075 turn 19 p2 Basculegion**: Protect-type move 4 turns in a row
```
|move|p1a: Golisopod|Sucker Punch||[still]
|-fail|p1a: Golisopod
|turn|19
|move|p2b: Alcremie|Helping Hand|p2a: Basculegion
|-singleturn|p2a: Basculegion|Helping Hand|[of] p2b: Alcremie
|move|p2a: Basculegion|Protect|p2a: Basculegion
|-singleturn|p2a: Basculegion|Protect
|move|p1a: Golisopod|Sucker Punch||[still]
|-fail|p1a: Golisopod
```

**g0075 turn 20 p2 Basculegion**: Protect-type move 5 turns in a row
```
|move|p2a: Basculegion|Protect|p2a: Basculegion
|-singleturn|p2a: Basculegion|Protect
|move|p1a: Golisopod|Sucker Punch||[still]
|-fail|p1a: Golisopod
|turn|20
|move|p2a: Basculegion|Protect||[still]
|-fail|p2a: Basculegion
|move|p2b: Alcremie|Protect|p2b: Alcremie
|-singleturn|p2b: Alcremie|Protect
```

**g0092 turn 7 p1 Furfrou**: Protect-type move 3 turns in a row
```
|-damage|p2b: Garbodor|0 fnt
|faint|p2b: Garbodor
|-weather|none
|-heal|p1b: Furfrou|82/182 par|[from] item: Leftovers
|switch|p2b: Armarouge|Armarouge, L50, M|160/160
|turn|7
|move|p1b: Furfrou|Protect|p1b: Furfrou
|-singleturn|p1b: Furfrou|Protect
|move|p2a: Raichu|Focus Blast|p1a: Tyranitar
|-supereffective|p1a: Tyranitar
|-damage|p1a: Tyranitar|0 fnt
```

## immune_target

- 27x Thunder Wave into Lopunny (Lopunny) - immune [from] ability: Limber
- 6x Toxic into Toxapex (Toxapex) - immune
- 4x Expanding Force into Kingambit (Kingambit) - immune
- 3x Shadow Ball into Furfrou (Furfrou) - immune
- 2x Thunder Wave into Raichu (Raichu-Mega-Y) - immune
- 2x Toxic into Kingambit (Kingambit) - immune
- 1x Last Respects into Pyroar (Pyroar) - immune
- 1x Focus Blast into Basculegion (Basculegion) - immune

**g0098 turn 3 p2 Basculegion**: Last Respects into Pyroar (Pyroar) - immune
```
|switch|p1b: Pyroar|Pyroar, L50, F|162/162
|-ability|p1b: Pyroar|Unnerve
|turn|3
|move|p1b: Pyroar|Dark Pulse|p2a: Armarouge
|-supereffective|p2a: Armarouge
|-damage|p2a: Armarouge|56/160
|move|p2b: Basculegion|Last Respects|p1b: Pyroar
|-immune|p1b: Pyroar
|move|p2a: Armarouge|Psychic|p1b: Pyroar
|-damage|p1b: Pyroar|5/162
```

**g0155 turn 1 p1 Raichu**: Focus Blast into Basculegion (Basculegion) - immune
```
|switch|p2a: Basculegion|Basculegion, L50, M|196/196
|switch|p2b: Pyroar|Pyroar, L50, F|162/162
|-ability|p2b: Pyroar|Unnerve
|turn|1
|detailschange|p1a: Raichu|Raichu-Mega-Y, L50, M
|-mega|p1a: Raichu|Raichu|Raichunite Y
|move|p1b: Basculegion|Aqua Jet|p2b: Pyroar
|-supereffective|p2b: Pyroar
|-damage|p2b: Pyroar|0 fnt
|faint|p2b: Pyroar
|-damage|p1b: Basculegion|177/196|[from] item: Life Orb
|move|p1a: Raichu|Focus Blast|p2a: Basculegion
|-immune|p2a: Basculegion
|move|p2a: Basculegion|Last Respects|p1b: Basculegion
|-supereffective|p1b: Basculegion
|-damage|p1b: Basculegion|0 fnt
|faint|p1b: Basculegion
```

**g0182 turn 6 p2 Absol**: Psycho Cut into Houndoom (Houndoom) - immune
```
|switch|p2a: Skarmory|Skarmory, L50, F|171/171
|turn|6
|move|p2b: Absol|Psycho Cut|p1b: Houndoom
|-immune|p1b: Houndoom
|move|p1b: Houndoom|Heat Wave|p2b: Absol|[spread] p2a,p2b
|-supereffective|p2a: Skarmory
```

**g0205 turn 6 p1 Hippowdon**: High Horsepower into Skarmory (Skarmory) - immune
```
|switch|p1a: Charizard|Charizard-Mega-Y, L50, M|185/185
|-weather|SunnyDay|[from] ability: Drought|[of] p1a: Charizard
|turn|6
|move|p1a: Charizard|Heat Wave|p2b: Skarmory|[spread] p2a
|-miss|p1a: Charizard|p2b: Skarmory
|-damage|p2a: Ampharos|0 fnt
|faint|p2a: Ampharos
|move|p2b: Skarmory|Tailwind|p2b: Skarmory
|-sidestart|p2: p2|move: Tailwind
|move|p1b: Hippowdon|High Horsepower|p2b: Skarmory
|-immune|p2b: Skarmory
|-weather|SunnyDay|[upkeep]
```

## tanked_stat_spam

- 10x Draco Meteor at -6 spa
- 8x Draco Meteor at -4 spa
- 3x Overheat at -4 spa
- 2x Overheat at -6 spa
- 1x Close Combat at -4 def
- 1x Close Combat at -5 def
- 1x Close Combat at -6 def

**g0261 turn 11 p2 Salamence**: Draco Meteor at -6 spa
```
|-unboost|p2a: Salamence|spa|1
|-unboost|p2b: Indeedee|spa|1
|cant|p2b: Indeedee|par
|-heal|p1a: Furfrou|86/182|[from] item: Leftovers
|turn|11
|cant|p2b: Indeedee|par
|move|p2a: Salamence|Draco Meteor|p1a: Furfrou
|-damage|p1a: Furfrou|52/182
|move|p1a: Furfrou|Snarl|p2b: Indeedee|[spread] p2a,p2b
```

**g0262 turn 27 p1 Salamence**: Draco Meteor at -6 spa
```
|move|p1a: Salamence|Hyper Voice|p2b: Furfrou
|-damage|p2b: Furfrou|107/182
|move|p2b: Furfrou|Charm|p1a: Salamence
|-unboost|p1a: Salamence|atk|2
|-heal|p2b: Furfrou|118/182|[from] item: Leftovers
|turn|27
|move|p1a: Salamence|Draco Meteor|p2b: Furfrou
|-damage|p2b: Furfrou|82/182
|move|p2b: Furfrou|Charm|p1a: Salamence
|-unboost|p1a: Salamence|atk|0
```

**g0262 turn 35 p1 Salamence**: Draco Meteor at -6 spa
```
|cant|p1a: Salamence|par
|move|p2b: Furfrou|Thunder Wave|p1a: Salamence
|-fail|p1a: Salamence|par
|-heal|p2b: Furfrou|139/182|[from] item: Leftovers
|turn|35
|move|p1a: Salamence|Draco Meteor|p2b: Furfrou
|-damage|p2b: Furfrou|106/182
|move|p2b: Furfrou|Snarl|p1a: Salamence
|-damage|p1a: Salamence|48/171 par
```

**g0262 turn 38 p1 Salamence**: Draco Meteor at -6 spa
```
|-damage|p2b: Furfrou|101/182
|move|p2b: Furfrou|Thunder Wave|p1a: Salamence
|-fail|p1a: Salamence|par
|-heal|p2b: Furfrou|112/182|[from] item: Leftovers
|turn|38
|move|p2b: Furfrou|Protect|p2b: Furfrou
|-singleturn|p2b: Furfrou|Protect
|move|p1a: Salamence|Draco Meteor|p2b: Furfrou
|-activate|p2b: Furfrou|move: Protect
|-heal|p2b: Furfrou|123/182|[from] item: Leftovers
```

## struggle

- 7x Struggle

**g0264 turn 13 p1 Pyroar**: Struggle
```
|-heal|p2a: Furfrou|54/182 brn|[from] item: Leftovers
|-damage|p2a: Furfrou|43/182 brn|[from] brn
|turn|13
|move|p2a: Furfrou|Protect|p2a: Furfrou
|-singleturn|p2a: Furfrou|Protect
|-activate|p1a: Pyroar|move: Struggle
|move|p1a: Pyroar|Struggle|p2a: Furfrou
|-activate|p2a: Furfrou|move: Protect
|-heal|p2a: Furfrou|54/182 brn|[from] item: Leftovers
|-damage|p2a: Furfrou|43/182 brn|[from] brn
```

**g0264 turn 15 p1 Pyroar**: Struggle
```
|-heal|p2a: Furfrou|54/182 brn|[from] item: Leftovers
|-damage|p2a: Furfrou|43/182 brn|[from] brn
|turn|15
|move|p2a: Furfrou|Protect|p2a: Furfrou
|-singleturn|p2a: Furfrou|Protect
|-activate|p1a: Pyroar|move: Struggle
|move|p1a: Pyroar|Struggle|p2a: Furfrou
|-activate|p2a: Furfrou|move: Protect
|-heal|p2a: Furfrou|54/182 brn|[from] item: Leftovers
|-damage|p2a: Furfrou|43/182 brn|[from] brn
```

**g0264 turn 16 p1 Pyroar**: Struggle
```
|-heal|p2a: Furfrou|54/182 brn|[from] item: Leftovers
|-damage|p2a: Furfrou|43/182 brn|[from] brn
|turn|16
|move|p2a: Furfrou|Snarl|p1a: Pyroar
|-damage|p1a: Pyroar|63/162 par
|-unboost|p1a: Pyroar|spa|1
|-activate|p1a: Pyroar|move: Struggle
|move|p1a: Pyroar|Struggle|p2a: Furfrou
|-damage|p2a: Furfrou|32/182 brn
|-damage|p1a: Pyroar|22/162 par|[from] recoil
|-heal|p2a: Furfrou|43/182 brn|[from] item: Leftovers
```

**g0293 turn 13 p1 Pyroar**: Struggle
```
|-damage|p1b: Pyroar|34/162 par
|-unboost|p1b: Pyroar|spa|1
|faint|p1a: Indeedee
|-heal|p2a: Furfrou|120/182|[from] item: Leftovers
|turn|13
|-activate|p1b: Pyroar|move: Struggle
|move|p1b: Pyroar|Struggle|p2a: Furfrou
|-damage|p2a: Furfrou|109/182
|-damage|p1b: Pyroar|0 fnt|[from] recoil
|faint|p1b: Pyroar
```

## trickroom_cancel

- 3x Trick Room used while Trick Room is up (ends it)

**g0197 turn 5 p1 Chimecho**: Trick Room used while Trick Room is up (ends it)
```
|-supereffective|p2b: Pyroar
|-damage|p2b: Pyroar|0 fnt
|faint|p2b: Pyroar
|-damage|p1b: Basculegion|49/196|[from] Recoil
|-damage|p1b: Basculegion|30/196|[from] item: Life Orb
|move|p2a: Furfrou|Snarl|p1a: Chimecho|[spread] p1a,p1b
|-supereffective|p1a: Chimecho
|-supereffective|p1b: Basculegion
|-damage|p1a: Chimecho|164/182 par
|-damage|p1b: Basculegion|4/196
|-unboost|p1a: Chimecho|spa|1
|-unboost|p1b: Basculegion|spa|1
|move|p1a: Chimecho|Trick Room|p1a: Chimecho
|-fieldend|move: Trick Room
|-heal|p2a: Furfrou|168/182|[from] item: Leftovers
```

**g0460 turn 6 p2 Indeedee**: Trick Room used while Trick Room is up (ends it)
```
|turn|6
|move|p1a: Kingambit|Protect|p1a: Kingambit
|-singleturn|p1a: Kingambit|Protect
|move|p2b: Hatterene|Dazzling Gleam|p1b: Houndoom|[spread] p1b
|-activate|p1a: Kingambit|move: Protect
|-damage|p1b: Houndoom|0 fnt
|faint|p1b: Houndoom
|detailschange|p1: Houndoom|Houndoom, L50, F|[silent]
|-damage|p2b: Hatterene|148/164|[from] item: Life Orb
|move|p2a: Indeedee|Trick Room|p2a: Indeedee
|-fieldend|move: Trick Room
```

**g0558 turn 6 p2 Indeedee**: Trick Room used while Trick Room is up (ends it)
```
|-heal|p1a: Furfrou|146/182|[from] item: Leftovers
|switch|p1b: Rillaboom|Rillaboom, L50, F|199/199
|-fieldstart|move: Grassy Terrain|[from] ability: Grassy Surge|[of] p1b: Rillaboom
|turn|6
|move|p1b: Rillaboom|Fake Out|p2b: Salamence
|-damage|p2b: Salamence|136/171
|move|p1a: Furfrou|Thunder Wave|p2b: Salamence
|-status|p2b: Salamence|par
|cant|p2b: Salamence|flinch
|move|p2a: Indeedee|Trick Room|p2a: Indeedee
|-fieldend|move: Trick Room
|-heal|p1a: Furfrou|157/182|[from] Grassy Terrain
```

## long_game

- 1x 51 turns, winner a
- 1x 100 turns, winner a
- 1x 59 turns, winner a

**g0262 turn 51  **: 51 turns, winner a
```
```

**g0336 turn 100  **: 100 turns, winner a
```
```

**g0599 turn 59  **: 59 turns, winner a
```
```

## switch_loop

- 2x switched in 3 times, 3+ within 6 turns

**g0120 turn 6 p1 Luxray**: switched in 3 times, 3+ within 6 turns
```
|move|p1a: Basculegion|Aqua Jet|p2a: Furfrou
|-damage|p2a: Furfrou|0 fnt
|faint|p2a: Furfrou
|move|p2b: Ampharos|Thunderbolt|p1a: Basculegion
|-supereffective|p1a: Basculegion
|-damage|p1a: Basculegion|0 fnt
|faint|p1a: Basculegion
|move|p1b: Raichu|Focus Blast|p2b: Ampharos
|-damage|p2b: Ampharos|101/175
|switch|p1a: Luxray|Luxray, L50, F|108/187
|-ability|p1a: Luxray|Intimidate|boost
|-unboost|p2b: Ampharos|atk|1
```

**g0148 turn 6 p2 Luxray**: switched in 3 times, 3+ within 6 turns
```
|-singleturn|p1b: Armarouge|Wide Guard
|move|p2a: Pyroar|Hyper Voice|p1b: Armarouge|[spread] 
|-activate|p1a: Alcremie|move: Wide Guard
|-activate|p1b: Armarouge|move: Wide Guard
|move|p1a: Alcremie|Dazzling Gleam|p2b: Raichu|[spread] p2a
|-activate|p2b: Raichu|move: Protect
|-resisted|p2a: Pyroar
|-damage|p2a: Pyroar|0 fnt
|faint|p2a: Pyroar
|switch|p2a: Luxray|Luxray, L50, F|187/187
|-ability|p2a: Luxray|Intimidate|boost
|-unboost|p1a: Alcremie|atk|1
|-unboost|p1b: Armarouge|atk|1
|turn|7
```

## spread_hurts_partner

- 1x Earthquake left partner Avalugg at 46%

**g0367 turn 6 p1 Camerupt**: Earthquake left partner Avalugg at 46%
```
|turn|6
|move|p1a: Camerupt|Earthquake|p2a: Rampardos|[spread] p1b,p2a
|-supereffective|p1b: Avalugg
|-supereffective|p2a: Rampardos
|-damage|p1b: Avalugg|92/202
|-damage|p2a: Rampardos|66/204
|move|p1b: Avalugg|Mountain Gale|p2a: Rampardos
|-damage|p2a: Rampardos|0 fnt
```