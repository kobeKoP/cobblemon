# Battle-log audit (444 games)

| Detector | Cases | Games | Per 100 games |
|---|---:|---:|---:|
| move_fail | 147 | 83 | 33.1 |
| protect_fail | 140 | 108 | 31.5 |
| resisted_choice | 75 | 65 | 16.9 |
| protect_streak | 41 | 24 | 9.2 |
| tanked_stat_spam | 15 | 10 | 3.4 |
| immune_target | 10 | 9 | 2.3 |
| switch_loop | 3 | 3 | 0.7 |
| charge_without_sun | 2 | 1 | 0.5 |
| trickroom_cancel | 2 | 1 | 0.5 |
| long_game | 2 | 2 | 0.5 |

## move_fail

- 107x Sucker Punch failed
- 14x Wide Guard failed
- 7x Thunder Wave failed par
- 5x Yawn failed
- 3x Tailwind failed
- 2x Heat Wave failed
- 2x Toxic failed
- 1x Dazzling Gleam failed

**g0013 turn 3 p1 Kingambit**: Sucker Punch failed
```
|-heal|p2a: Sneasler|45/156|[from] Grassy Terrain
|switch|p2b: Pyroar|Pyroar, L50, M|162/162
|-ability|p2b: Pyroar|Unnerve
|turn|3
|move|p2a: Sneasler|Protect||[still]
|-fail|p2a: Sneasler
|move|p1a: Kingambit|Sucker Punch||[still]
|-fail|p1a: Kingambit
|move|p2b: Pyroar|Fire Blast|p1a: Kingambit
|-supereffective|p1a: Kingambit
|-damage|p1a: Kingambit|0 fnt
|faint|p1a: Kingambit
```

**g0014 turn 5 p2 Kingambit**: Sucker Punch failed
```
|-boost|p2a: Floette|spd|1
|-heal|p1b: Armarouge|114/160|[from] Grassy Terrain
|switch|p1a: Stunfisk|Stunfisk, L50, M|216/216
|turn|5
|move|p1b: Armarouge|Protect||[still]
|-fail|p1b: Armarouge
|move|p2b: Kingambit|Sucker Punch||[still]
|-fail|p2b: Kingambit
|move|p2a: Floette|Moonblast|p1a: Stunfisk
|-damage|p1a: Stunfisk|41/216
|-unboost|p1a: Stunfisk|spa|1
|-enditem|p1a: Stunfisk|Sitrus Berry|[eat]
```

**g0016 turn 4 p2 Kingambit**: Sucker Punch failed
```
|move|p2b: Pyroar|Hyper Voice|p1b: Armarouge
|-activate|p1b: Armarouge|move: Protect
|-heal|p1b: Armarouge|34/160|[from] Grassy Terrain
|switch|p1a: Stunfisk|Stunfisk, L50, M|216/216
|turn|4
|switch|p2b: Floette|Floette-Eternal, L50, F|181/181
|switch|p1b: Kingambit|Kingambit, L50, F|207/207
|move|p2a: Kingambit|Sucker Punch||[still]
|-fail|p2a: Kingambit
|move|p1a: Stunfisk|Earth Power|p2b: Floette
|-damage|p2b: Floette|129/181
|-heal|p2b: Floette|140/181|[from] Grassy Terrain
```

**g0019 turn 4 p1 Kingambit**: Sucker Punch failed
```
|-enditem|p1a: Sneasler|White Herb
|-clearnegativeboost|p1a: Sneasler|[silent]
|move|p2a: Floette|Dazzling Gleam|p1a: Sneasler|[spread] p1a
|-activate|p1b: Kingambit|move: Protect
|-damage|p1a: Sneasler|56/156
|turn|4
|move|p2b: Armarouge|Protect|p2b: Armarouge
|-singleturn|p2b: Armarouge|Protect
|move|p1b: Kingambit|Sucker Punch||[still]
|-fail|p1b: Kingambit
|move|p1a: Sneasler|Dire Claw|p2a: Floette
|-supereffective|p2a: Floette
|-damage|p2a: Floette|43/181
|move|p2a: Floette|Dazzling Gleam|p1a: Sneasler|[spread] p1a,p1b
```

## protect_fail

- 140x Protect failed (used again, or moved last)

**g0007 turn 3 p2 Sneasler**: Protect failed (used again, or moved last)
```
|cant|p2a: Salamence|flinch
|move|p1a: Salamence|Hyper Voice|p2a: Salamence|[spread] p2a
|-activate|p2b: Sneasler|move: Protect
|-damage|p2a: Salamence|44/171
|turn|3
|move|p2b: Sneasler|Protect||[still]
|-fail|p2b: Sneasler
|move|p1b: Rillaboom|Grassy Glide|p2a: Salamence
|-resisted|p2a: Salamence
|-damage|p2a: Salamence|28/171
```

**g0012 turn 3 p1 Basculegion**: Protect failed (used again, or moved last)
```
|faint|p1a: Armarouge
|switch|p1a: Floette|Floette-Eternal, L50, F|181/181
|turn|3
|detailschange|p1a: Floette|Floette-Mega, L50, F
|-mega|p1a: Floette|Floette|Floettite
|-ability|p1a: Floette|Fairy Aura
|move|p1b: Basculegion|Protect||[still]
|-fail|p1b: Basculegion
|move|p2a: Salamence|Draco Meteor|p1b: Basculegion
|-damage|p1b: Basculegion|0 fnt
|-unboost|p2a: Salamence|spa|2
|faint|p1b: Basculegion
```

**g0013 turn 3 p2 Sneasler**: Protect failed (used again, or moved last)
```
|move|p1b: Floette|Dazzling Gleam|p2a: Sneasler
|-activate|p2a: Sneasler|move: Protect
|-heal|p2a: Sneasler|45/156|[from] Grassy Terrain
|switch|p2b: Pyroar|Pyroar, L50, M|162/162
|-ability|p2b: Pyroar|Unnerve
|turn|3
|move|p2a: Sneasler|Protect||[still]
|-fail|p2a: Sneasler
|move|p1a: Kingambit|Sucker Punch||[still]
|-fail|p1a: Kingambit
|move|p2b: Pyroar|Fire Blast|p1a: Kingambit
|-supereffective|p1a: Kingambit
```

**g0014 turn 3 p1 Armarouge**: Protect failed (used again, or moved last)
```
|-damage|p1a: Sneasler|0 fnt
|faint|p1a: Sneasler
|switch|p2b: Kingambit|Kingambit, L50, M|207/207
|switch|p1a: Pyroar|Pyroar, L50, M|162/162
|-ability|p1a: Pyroar|Unnerve
|turn|3
|move|p1b: Armarouge|Protect||[still]
|-fail|p1b: Armarouge
|move|p2b: Kingambit|Sucker Punch|p1a: Pyroar
|-damage|p1a: Pyroar|72/162
|move|p1a: Pyroar|Fire Blast|p2b: Kingambit|[miss]
|-miss|p1a: Pyroar|p2b: Kingambit
```

## resisted_choice

- 13x Grassy Glide (0.5x) on Armarouge while High Horsepower is 2.0x
- 6x Grassy Glide (0.5x) on Sneasler while High Horsepower is 2.0x
- 4x Grassy Glide (0.5x) on Pyroar while High Horsepower is 2.0x
- 4x Grassy Glide (0.5x) on Kingambit while High Horsepower is 2.0x
- 3x Leech Life (0.5x) on Floette-Mega while Iron Head is 2.0x
- 3x Leech Life (0.5x) on Basculegion while Sucker Punch is 2.0x
- 3x Wood Hammer (0.5x) on Kingambit while High Horsepower is 2.0x
- 3x Wood Hammer (0.5x) on Armarouge while High Horsepower is 2.0x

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

**g0005 turn 2 p1 Rillaboom**: Grassy Glide (0.5x) on Sneasler while High Horsepower is 2.0x
```
|-damage|p2b: Sneasler|20/156
|-heal|p2b: Sneasler|29/156|[from] Grassy Terrain
|-heal|p1a: Rillaboom|25/199|[from] Grassy Terrain
|turn|2
|move|p2b: Sneasler|Protect|p2b: Sneasler
|-singleturn|p2b: Sneasler|Protect
|move|p1b: Salamence|Protect|p1b: Salamence
|-singleturn|p1b: Salamence|Protect
|move|p1a: Rillaboom|Grassy Glide|p2b: Sneasler
|-activate|p2b: Sneasler|move: Protect
|move|p2a: Salamence|Hyper Voice|p1a: Rillaboom|[spread] p1a
|-activate|p1b: Salamence|move: Protect
```

**g0012 turn 4 p2 Kingambit**: Kowtow Cleave (0.5x) on Floette-Mega while Iron Head is 2.0x
```
|switch|p2a: Sneasler|Sneasler, L50, F|156/156
|switch|p1b: Pyroar|Pyroar, L50, M|162/162
|-ability|p1b: Pyroar|Unnerve
|turn|4
|move|p2a: Sneasler|Close Combat|p1b: Pyroar
|-supereffective|p1b: Pyroar
|-damage|p1b: Pyroar|0 fnt
|-unboost|p2a: Sneasler|def|1
|-unboost|p2a: Sneasler|spd|1
|faint|p1b: Pyroar
|-enditem|p2a: Sneasler|White Herb
|-clearnegativeboost|p2a: Sneasler|[silent]
|move|p2b: Kingambit|Kowtow Cleave|p1a: Floette
|-resisted|p1a: Floette
|-damage|p1a: Floette|0 fnt
|faint|p1a: Floette
|detailschange|p1: Floette|Floette-Eternal, L50, F|[silent]
```

## protect_streak

- 28x Protect-type move 3 turns in a row
- 7x Protect-type move 4 turns in a row
- 2x Protect-type move 5 turns in a row
- 1x Protect-type move 6 turns in a row
- 1x Protect-type move 7 turns in a row
- 1x Protect-type move 8 turns in a row
- 1x Protect-type move 9 turns in a row

**g0014 turn 4 p1 Armarouge**: Protect-type move 3 turns in a row
```
|move|p2a: Floette|Dazzling Gleam|p1b: Armarouge|[spread] p1a,p1b
|-resisted|p1a: Pyroar
|-resisted|p1b: Armarouge
|-damage|p1a: Pyroar|16/162
|-damage|p1b: Armarouge|94/160
|-heal|p1a: Pyroar|26/162|[from] Grassy Terrain
|-heal|p1b: Armarouge|104/160|[from] Grassy Terrain
|turn|4
|move|p1b: Armarouge|Protect|p1b: Armarouge
|-singleturn|p1b: Armarouge|Protect
|move|p2b: Kingambit|Sucker Punch|p1a: Pyroar
|-damage|p1a: Pyroar|0 fnt
|faint|p1a: Pyroar
```

**g0014 turn 5 p1 Armarouge**: Protect-type move 4 turns in a row
```
|-damage|p1a: Pyroar|0 fnt
|faint|p1a: Pyroar
|move|p2a: Floette|Calm Mind|p2a: Floette
|-boost|p2a: Floette|spa|1
|-boost|p2a: Floette|spd|1
|-heal|p1b: Armarouge|114/160|[from] Grassy Terrain
|switch|p1a: Stunfisk|Stunfisk, L50, M|216/216
|turn|5
|move|p1b: Armarouge|Protect||[still]
|-fail|p1b: Armarouge
|move|p2b: Kingambit|Sucker Punch||[still]
|-fail|p2b: Kingambit
```

**g0024 turn 8 p1 Golisopod**: Protect-type move 3 turns in a row
```
|-fieldstart|move: Grassy Terrain|[from] ability: Grassy Surge|[of] p2b: Rillaboom
|move|p1b: Golisopod|Protect|p1b: Golisopod
|-singleturn|p1b: Golisopod|Protect
|move|p2a: Floette|Moonblast|p1b: Golisopod
|-activate|p1b: Golisopod|move: Protect
|-heal|p2a: Floette|166/181|[from] Grassy Terrain
|-heal|p2b: Rillaboom|158/199|[from] Grassy Terrain
|-heal|p1b: Golisopod|177/182|[from] Grassy Terrain
|turn|8
|move|p1b: Golisopod|Protect||[still]
|-fail|p1b: Golisopod
|move|p2b: Rillaboom|Fake Out|p1b: Golisopod
|-resisted|p1b: Golisopod
```

**g0050 turn 6 p1 Raichu**: Protect-type move 3 turns in a row
```
|move|p1b: Alcremie|Protect|p1b: Alcremie
|-singleturn|p1b: Alcremie|Protect
|move|p2b: Golisopod|Protect||[still]
|-fail|p2b: Golisopod
|turn|6
|move|p1b: Alcremie|Helping Hand|p1a: Raichu
|-singleturn|p1a: Raichu|Helping Hand|[of] p1b: Alcremie
|move|p1a: Raichu|Protect||[still]
|-fail|p1a: Raichu
|move|p2b: Golisopod|Protect||[still]
|-fail|p2b: Golisopod
```

## tanked_stat_spam

- 8x Draco Meteor at -4 spa
- 3x Overheat at -4 spa
- 2x Draco Meteor at -6 spa
- 1x Superpower at -4 atk
- 1x Overheat at -6 spa

**g0006 turn 6 p2 Salamence**: Draco Meteor at -4 spa
```
|-supereffective|p2b: Sneasler
|-damage|p2b: Sneasler|0 fnt
|faint|p2b: Sneasler
|-heal|p1b: Stunfisk|66/216|[from] Grassy Terrain
|-fieldend|move: Grassy Terrain
|turn|6
|move|p2a: Salamence|Draco Meteor|p1b: Stunfisk
|-damage|p1b: Stunfisk|18/216
|-unboost|p2a: Salamence|spa|2
|move|p1b: Stunfisk|Yawn|p2a: Salamence
|-start|p2a: Salamence|move: Yawn|[of] p1b: Stunfisk
```

**g0078 turn 8 p1 Luxray**: Superpower at -4 atk
```
|-heal|p2a: Furfrou|158/182|[from] item: Leftovers
|turn|8
|move|p2a: Furfrou|Snarl|p1a: Luxray
|-damage|p1a: Luxray|61/187
|-unboost|p1a: Luxray|spa|1
|move|p1a: Luxray|Superpower|p2a: Furfrou
|-supereffective|p2a: Furfrou
|-damage|p2a: Furfrou|119/182
|-unboost|p1a: Luxray|atk|1
|-unboost|p1a: Luxray|def|1
```

**g0196 turn 5 p2 Salamence**: Draco Meteor at -4 spa
```
|switch|p2b: Pyroar|Pyroar, L50, M|145/162
|-ability|p2b: Pyroar|Unnerve
|turn|5
|move|p1b: Sneasler|Protect|p1b: Sneasler
|-singleturn|p1b: Sneasler|Protect
|move|p1a: Furfrou|Protect|p1a: Furfrou
|-singleturn|p1a: Furfrou|Protect
|move|p2b: Pyroar|Hyper Voice|p1a: Furfrou|[spread] 
|-activate|p1a: Furfrou|move: Protect
|-activate|p1b: Sneasler|move: Protect
|move|p2a: Salamence|Draco Meteor|p1b: Sneasler
|-activate|p1b: Sneasler|move: Protect
|-heal|p1a: Furfrou|146/182|[from] item: Leftovers
|-sideend|p2: p2|move: Tailwind
```

**g0196 turn 6 p2 Salamence**: Draco Meteor at -4 spa
```
|-heal|p1a: Furfrou|146/182|[from] item: Leftovers
|-sideend|p2: p2|move: Tailwind
|-fieldend|move: Psychic Terrain
|turn|6
|move|p2b: Pyroar|Hyper Voice|p1a: Furfrou|[spread] p1a,p1b
|-crit|p1a: Furfrou
|-damage|p1a: Furfrou|56/182
|-damage|p1b: Sneasler|0 fnt
|faint|p1b: Sneasler
|move|p2a: Salamence|Draco Meteor|p1a: Furfrou
|-damage|p1a: Furfrou|11/182
|-unboost|p2a: Salamence|spa|2
|move|p1a: Furfrou|Thunder Wave|p2b: Pyroar|[miss]
|-miss|p1a: Furfrou|p2b: Pyroar
```

## immune_target

- 2x Earth Power into Dragonite (Dragonite-Mega) - immune
- 1x Last Respects into Pyroar (Pyroar) - immune
- 1x High Horsepower into Dragonite (Dragonite-Mega) - immune
- 1x Fake Out into Basculegion (Basculegion) - immune
- 1x Psychic into Kingambit (Kingambit) - immune
- 1x Toxic into Toxapex (Toxapex) - immune
- 1x Dire Claw into Kingambit (Kingambit) - immune
- 1x Dragon Pulse into Floette (Floette-Mega) - immune

**g0066 turn 3 p2 Basculegion**: Last Respects into Pyroar (Pyroar) - immune
```
|turn|3
|move|p1a: Pyroar|Heat Wave|p2b: Basculegion|[spread] p2a,p2b
|-resisted|p2a: Armarouge
|-resisted|p2b: Basculegion
|-damage|p2a: Armarouge|125/160
|-damage|p2b: Basculegion|2/196
|move|p2b: Basculegion|Last Respects|p1a: Pyroar
|-immune|p1a: Pyroar
|move|p2a: Armarouge|Psychic|p1a: Pyroar
|-damage|p1a: Pyroar|2/162
|-unboost|p1a: Pyroar|spd|1
```

**g0144 turn 5 p2 Hippowdon**: High Horsepower into Dragonite (Dragonite-Mega) - immune
```
|-heal|p2b: Sylveon|67/189|[from] Grassy Terrain
|-heal|p2a: Hippowdon|163/215|[from] Grassy Terrain
|-heal|p2a: Hippowdon|176/215|[from] item: Leftovers
|turn|5
|move|p2b: Sylveon|Quick Attack|p1a: Lycanroc
|-crit|p1a: Lycanroc
|-damage|p1a: Lycanroc|0 fnt
|faint|p1a: Lycanroc
|move|p1b: Dragonite|Dragon Pulse|p2a: Hippowdon
|-damage|p2a: Hippowdon|85/215
|move|p2a: Hippowdon|High Horsepower|p1b: Dragonite
|-immune|p1b: Dragonite
|-weather|Sandstorm|[upkeep]
|-damage|p1b: Dragonite|137/167|[from] Sandstorm
|-damage|p2b: Sylveon|56/189|[from] Sandstorm
```

**g0246 turn 5 p2 Camerupt**: Earth Power into Dragonite (Dragonite-Mega) - immune
```
|detailschange|p1b: Dragonite|Dragonite-Mega, L50, F
|-mega|p1b: Dragonite|Dragonite|Dragoninite
|move|p1b: Dragonite|Tailwind|p1b: Dragonite
|-sidestart|p1: p1|move: Tailwind
|move|p1a: Indeedee|Psychic|p2b: Camerupt
|-damage|p2b: Camerupt|86/177
|move|p2a: Basculegion|Wave Crash|p1a: Indeedee
|-damage|p1a: Indeedee|0 fnt
|-damage|p2a: Basculegion|106/196|[from] item: Rocky Helmet|[of] p1a: Indeedee
|faint|p1a: Indeedee
|-damage|p2a: Basculegion|48/196|[from] Recoil
|-damage|p2a: Basculegion|29/196|[from] item: Life Orb
|move|p2b: Camerupt|Earth Power|p1b: Dragonite
|-immune|p1b: Dragonite
```

**g0246 turn 7 p2 Camerupt**: Earth Power into Dragonite (Dragonite-Mega) - immune
```
|turn|7
|move|p1b: Dragonite|Dragon Pulse|p2a: Basculegion
|-damage|p2a: Basculegion|0 fnt
|faint|p2a: Basculegion
|move|p2b: Camerupt|Earth Power|p1b: Dragonite
|-immune|p1b: Dragonite
|-fieldend|move: Psychic Terrain
```

## switch_loop

- 3x switched in 3 times, 3+ within 6 turns

**g0003 turn 5 p1 Camerupt**: switched in 3 times, 3+ within 6 turns
```
|switch|p1a: Rillaboom|Rillaboom, L50, M|18/199
|move|p2b: Floette|Moonblast|p1b: Kingambit
|-damage|p1b: Kingambit|0 fnt
|faint|p1b: Kingambit
|move|p2a: Kingambit|Kowtow Cleave|p1a: Rillaboom
|-damage|p1a: Rillaboom|0 fnt
|faint|p1a: Rillaboom
|-heal|p2b: Floette|151/181|[from] Grassy Terrain
|-fieldend|move: Grassy Terrain
|switch|p1b: Camerupt|Camerupt, L50, F|140/177
```

**g0040 turn 7 p1 Pyroar**: switched in 3 times, 3+ within 6 turns
```
|-supereffective|p2a: Basculegion
|-damage|p2a: Basculegion|0 fnt
|faint|p2a: Basculegion
|-damage|p1a: Basculegion|139/196|[from] item: Life Orb
|move|p2b: Floette|Moonblast|p1b: Golisopod
|-resisted|p1b: Golisopod
|-damage|p1b: Golisopod|0 fnt
|faint|p1b: Golisopod
|detailschange|p1: Golisopod|Golisopod, L50, F|[silent]
|switch|p2a: Pyroar|Pyroar, L50, M|162/162
|switch|p1b: Pyroar|Pyroar, L50, M|162/162
|-ability|p2a: Pyroar|Unnerve
|-ability|p1b: Pyroar|Unnerve
|turn|8
```

**g0394 turn 7 p2 Rillaboom**: switched in 3 times, 3+ within 6 turns
```
|faint|p2b: Sneasler
|move|p1b: Salamence|Tailwind|p1b: Salamence
|-sidestart|p1: p1|move: Tailwind
|move|p2a: Floette|Dazzling Gleam|p1b: Salamence|[spread] p1a,p1b
|-resisted|p1a: Armarouge
|-supereffective|p1b: Salamence
|-damage|p1a: Armarouge|110/160
|-damage|p1b: Salamence|7/171
|switch|p2b: Rillaboom|Rillaboom, L50, M|52/199
|-fieldstart|move: Grassy Terrain|[from] ability: Grassy Surge|[of] p2b: Rillaboom
|turn|8
```

## charge_without_sun

- 2x Solar Beam charging (no sun)

**g0153 turn 8 p2 Charizard**: Solar Beam charging (no sun)
```
|turn|8
|move|p2b: Houndoom|Heat Wave|p1a: Floette|[miss]
|-miss|p2b: Houndoom|p1a: Floette
|move|p1a: Floette|Moonblast|p2b: Houndoom
|-enditem|p2b: Houndoom|Focus Sash
|-damage|p2b: Houndoom|1/151
|-unboost|p2b: Houndoom|spa|1
|move|p2a: Charizard|Solar Beam||[still]
|-prepare|p2a: Charizard|Solar Beam
```

**g0153 turn 10 p2 Charizard**: Solar Beam charging (no sun)
```
|turn|10
|move|p1a: Floette|Protect||[still]
|-fail|p1a: Floette
|move|p2b: Houndoom|Heat Wave|p1a: Floette
|-damage|p1a: Floette|13/181
|move|p2a: Charizard|Solar Beam||[still]
|-prepare|p2a: Charizard|Solar Beam
```

## trickroom_cancel

- 2x Trick Room used while Trick Room is up (ends it)

**g0336 turn 4 p1 Indeedee**: Trick Room used while Trick Room is up (ends it)
```
|turn|4
|move|p2b: Kingambit|Protect|p2b: Kingambit
|-singleturn|p2b: Kingambit|Protect
|move|p1b: Gliscor|High Horsepower|p2b: Kingambit
|-activate|p2b: Kingambit|move: Protect
|move|p2a: Salamence|Hyper Voice|p1b: Gliscor|[spread] p1a,p1b
|-damage|p1a: Indeedee|102/177
|-damage|p1b: Gliscor|51/182
|move|p1a: Indeedee|Trick Room|p1a: Indeedee
|-fieldend|move: Trick Room
|-sideend|p2: p2|move: Tailwind
```

**g0336 turn 6 p1 Indeedee**: Trick Room used while Trick Room is up (ends it)
```
|switch|p1b: Toxapex|Toxapex, L50, F|157/157
|turn|6
|switch|p2b: Kingambit|Kingambit, L50, M|81/207
|move|p1b: Toxapex|Infestation|p2b: Kingambit
|-damage|p2b: Kingambit|75/207
|-activate|p2b: Kingambit|move: Infestation|[of] p1b: Toxapex
|move|p2a: Salamence|Hyper Voice|p1b: Toxapex|[spread] p1a,p1b
|-damage|p1a: Indeedee|89/177
|-damage|p1b: Toxapex|141/157
|move|p1a: Indeedee|Trick Room|p1a: Indeedee
|-fieldend|move: Trick Room
|-heal|p1a: Indeedee|100/177|[from] Grassy Terrain
```

## long_game

- 1x 52 turns, winner b
- 1x 77 turns, winner a

**g0378 turn 52  **: 52 turns, winner b
```
```

**g0399 turn 77  **: 77 turns, winner a
```
```