# Battle-log audit (648 games)

| Detector | Cases | Games | Per 100 games |
|---|---:|---:|---:|
| protect_fail | 229 | 181 | 35.3 |
| move_fail | 222 | 129 | 34.3 |
| resisted_choice | 119 | 95 | 18.4 |
| protect_streak | 63 | 40 | 9.7 |
| immune_target | 30 | 25 | 4.6 |
| tanked_stat_spam | 12 | 7 | 1.9 |
| struggle | 4 | 2 | 0.6 |
| switch_loop | 3 | 3 | 0.5 |
| mega_unused | 3 | 3 | 0.5 |
| charge_without_sun | 1 | 1 | 0.2 |
| long_game | 1 | 1 | 0.2 |

## protect_fail

- 229x Protect failed (used again, or moved last)

**g0002 turn 5 p2 Raichu**: Protect failed (used again, or moved last)
```
|move|p1a: Armarouge|Armor Cannon|p2a: Raichu
|-activate|p2a: Raichu|move: Protect
|turn|5
|move|p2a: Raichu|Protect||[still]
|-fail|p2a: Raichu
|move|p1b: Lopunny|Protect|p1b: Lopunny
|-singleturn|p1b: Lopunny|Protect
|move|p1a: Armarouge|Psychic|p2a: Raichu
```

**g0006 turn 7 p1 Lopunny**: Protect failed (used again, or moved last)
```
|-heal|p2b: Rillaboom|199/199|[from] Grassy Terrain
|-heal|p1b: Lopunny|104/153|[from] Grassy Terrain
|-heal|p1b: Lopunny|113/153|[from] item: Leftovers
|switch|p2a: Pyroar|Pyroar, L50, M|162/162
|-ability|p2a: Pyroar|Unnerve
|turn|7
|move|p1b: Lopunny|Protect||[still]
|-fail|p1b: Lopunny
|move|p2b: Rillaboom|Wood Hammer|p1b: Lopunny
|-damage|p1b: Lopunny|0 fnt
|faint|p1b: Lopunny
```

**g0008 turn 4 p2 Golisopod**: Protect failed (used again, or moved last)
```
|-singleturn|p1b: Basculegion|Protect
|move|p2b: Golisopod|Protect|p2b: Golisopod
|-singleturn|p2b: Golisopod|Protect
|move|p2a: Pyroar|Dark Pulse|p1b: Basculegion
|-activate|p1b: Basculegion|move: Protect
|move|p1a: Armarouge|Psychic|p2b: Golisopod
|-activate|p2b: Golisopod|move: Protect
|turn|4
|move|p2b: Golisopod|Protect||[still]
|-fail|p2b: Golisopod
|move|p2a: Pyroar|Dark Pulse|p1b: Basculegion
|-supereffective|p1b: Basculegion
|-damage|p1b: Basculegion|0 fnt
|faint|p1b: Basculegion
```

**g0011 turn 4 p2 Raichu**: Protect failed (used again, or moved last)
```
|-damage|p2a: Armarouge|0 fnt
|faint|p2a: Armarouge
|-heal|p1b: Hatterene|56/164 par|[from] Grassy Terrain
|switch|p2a: Alcremie|Alcremie, L50, F|172/172
|turn|4
|cant|p1b: Hatterene|par
|move|p2b: Raichu|Protect||[still]
|-fail|p2b: Raichu
|move|p2a: Alcremie|Dazzling Gleam|p1a: Rillaboom|[spread] p1a,p1b
|-damage|p1a: Rillaboom|148/199
```

## move_fail

- 175x Sucker Punch failed
- 16x Wide Guard failed
- 6x Yawn failed
- 3x Fake Out failed
- 3x Encore failed
- 2x Toxic failed
- 2x Dazzling Gleam failed
- 2x Stone Edge failed

**g0001 turn 2 p2 Kingambit**: Sucker Punch failed
```
|-heal|p2a: Sneasler|35/156 par|[from] Grassy Terrain
|turn|2
|move|p1b: Raichu|Protect|p1b: Raichu
|-singleturn|p1b: Raichu|Protect
|cant|p2a: Sneasler|par
|move|p1a: Rillaboom|Grassy Glide|p2a: Sneasler
|-resisted|p2a: Sneasler
|-damage|p2a: Sneasler|0 fnt
|faint|p2a: Sneasler
|move|p2b: Kingambit|Sucker Punch||[still]
|-fail|p2b: Kingambit
|-heal|p1b: Raichu|61/167|[from] Grassy Terrain
|-heal|p1a: Rillaboom|194/199|[from] Grassy Terrain
```

**g0013 turn 2 p2 Kingambit**: Sucker Punch failed
```
|move|p2b: Kingambit|Kowtow Cleave|p1b: Raichu
|-damage|p1b: Raichu|35/167
|-heal|p1b: Raichu|45/167|[from] Grassy Terrain
|turn|2
|switch|p2a: Armarouge|Armarouge, L50, F|160/160
|detailschange|p1b: Raichu|Raichu-Mega-Y, L50, M
|-mega|p1b: Raichu|Raichu|Raichunite Y
|move|p1b: Raichu|Protect|p1b: Raichu
|-singleturn|p1b: Raichu|Protect
|move|p2b: Kingambit|Sucker Punch||[still]
|-fail|p2b: Kingambit
|move|p1a: Rillaboom|High Horsepower|p2a: Armarouge
|-supereffective|p2a: Armarouge
|-crit|p2a: Armarouge
|-enditem|p2a: Armarouge|Focus Sash
```

**g0013 turn 3 p2 Kingambit**: Sucker Punch failed
```
|-heal|p2a: Armarouge|11/160|[from] Grassy Terrain
|-heal|p1b: Raichu|55/167|[from] Grassy Terrain
|turn|3
|move|p2a: Armarouge|Protect|p2a: Armarouge
|-singleturn|p2a: Armarouge|Protect
|move|p1b: Raichu|Protect|p1b: Raichu
|-singleturn|p1b: Raichu|Protect
|move|p1a: Rillaboom|Grassy Glide|p2a: Armarouge
|-activate|p2a: Armarouge|move: Protect
|move|p2b: Kingambit|Sucker Punch||[still]
|-fail|p2b: Kingambit
|-heal|p2a: Armarouge|21/160|[from] Grassy Terrain
|-heal|p1b: Raichu|65/167|[from] Grassy Terrain
```

**g0013 turn 9 p2 Kingambit**: Sucker Punch failed
```
|switch|p1b: Rillaboom|Rillaboom, L50, M|85/199
|-fieldstart|move: Grassy Terrain|[from] ability: Grassy Surge|[of] p1b: Rillaboom
|turn|9
|move|p1a: Indeedee|Follow Me|p1a: Indeedee
|-singleturn|p1a: Indeedee|move: Follow Me
|move|p2b: Kingambit|Sucker Punch||[still]
|-fail|p2b: Kingambit
|move|p1b: Rillaboom|Wood Hammer|p2b: Kingambit
|-resisted|p2b: Kingambit
|-damage|p2b: Kingambit|0 fnt
```

## resisted_choice

- 24x Grassy Glide (0.5x) on Armarouge while High Horsepower is 2.0x
- 11x Grassy Glide (0.5x) on Sneasler while High Horsepower is 2.0x
- 5x Heat Wave (0.5x) on Dragonite-Mega while Dragon Pulse is 2.0x
- 4x Wood Hammer (0.5x) on Sneasler while High Horsepower is 2.0x
- 4x Grassy Glide (0.5x) on Pyroar while High Horsepower is 2.0x
- 4x Heat Wave (0.5x) on Armarouge while Dark Pulse is 2.0x
- 3x Grassy Glide (0.5x) on Kingambit while High Horsepower is 2.0x
- 3x Close Combat (0.5x) on Floette-Mega while Dire Claw is 2.0x

**g0001 turn 2 p1 Rillaboom**: Grassy Glide (0.5x) on Sneasler while High Horsepower is 2.0x
```
|cant|p1a: Rillaboom|flinch
|move|p2b: Kingambit|Kowtow Cleave|p1b: Raichu
|-damage|p1b: Raichu|41/167
|-heal|p1b: Raichu|51/167|[from] Grassy Terrain
|-heal|p1a: Rillaboom|182/199|[from] Grassy Terrain
|-heal|p2a: Sneasler|35/156 par|[from] Grassy Terrain
|turn|2
|move|p1b: Raichu|Protect|p1b: Raichu
|-singleturn|p1b: Raichu|Protect
|cant|p2a: Sneasler|par
|move|p1a: Rillaboom|Grassy Glide|p2a: Sneasler
|-resisted|p2a: Sneasler
|-damage|p2a: Sneasler|0 fnt
|faint|p2a: Sneasler
```

**g0002 turn 2 p2 Rillaboom**: Wood Hammer (0.5x) on Sneasler while High Horsepower is 2.0x
```
|-damage|p1b: Kingambit|75/207|[from] item: Rocky Helmet|[of] p2b: Indeedee
|turn|2
|move|p1a: Sneasler|Close Combat|p2b: Indeedee
|-damage|p2b: Indeedee|0 fnt
|-unboost|p1a: Sneasler|def|1
|-unboost|p1a: Sneasler|spd|1
|-damage|p1a: Sneasler|130/156|[from] item: Rocky Helmet|[of] p2b: Indeedee
|faint|p2b: Indeedee
|-enditem|p1a: Sneasler|White Herb
|-clearnegativeboost|p1a: Sneasler|[silent]
|move|p2a: Rillaboom|Wood Hammer|p1a: Sneasler
|-resisted|p1a: Sneasler
|-damage|p1a: Sneasler|19/156
|-damage|p2a: Rillaboom|162/199|[from] Recoil
|move|p1b: Kingambit|Kowtow Cleave|p2a: Rillaboom
```

**g0002 turn 3 p2 Rillaboom**: Grassy Glide (0.5x) on Sneasler while High Horsepower is 2.0x
```
|switch|p2b: Pyroar|Pyroar, L50, M|162/162
|-ability|p2b: Pyroar|Unnerve
|turn|3
|move|p1a: Sneasler|Close Combat|p2b: Pyroar
|-supereffective|p2b: Pyroar
|-damage|p2b: Pyroar|0 fnt
|-unboost|p1a: Sneasler|def|1
|-unboost|p1a: Sneasler|spd|1
|faint|p2b: Pyroar
|move|p2a: Rillaboom|Grassy Glide|p1a: Sneasler
|-resisted|p1a: Sneasler
|-damage|p1a: Sneasler|0 fnt
|faint|p1a: Sneasler
|move|p1b: Kingambit|Kowtow Cleave|p2a: Rillaboom
```

**g0005 turn 3 p1 Rillaboom**: Grassy Glide (0.5x) on Sneasler while High Horsepower is 2.0x
```
|switch|p1a: Raichu|Raichu, L50, F|167/167
|switch|p1b: Rillaboom|Rillaboom, L50, F|199/199
|-fieldstart|move: Grassy Terrain|[from] ability: Grassy Surge|[of] p1b: Rillaboom
|turn|3
|detailschange|p1a: Raichu|Raichu-Mega-Y, L50, F
|-mega|p1a: Raichu|Raichu|Raichunite Y
|move|p1a: Raichu|Fake Out|p2a: Sneasler
|-damage|p2a: Sneasler|108/156
|move|p1b: Rillaboom|Grassy Glide|p2a: Sneasler
|-resisted|p2a: Sneasler
|-damage|p2a: Sneasler|45/156
|cant|p2a: Sneasler|flinch
```

## protect_streak

- 48x Protect-type move 3 turns in a row
- 8x Protect-type move 4 turns in a row
- 2x Protect-type move 5 turns in a row
- 1x Protect-type move 6 turns in a row
- 1x Protect-type move 7 turns in a row
- 1x Protect-type move 8 turns in a row
- 1x Protect-type move 9 turns in a row
- 1x Protect-type move 10 turns in a row

**g0015 turn 5 p2 Armarouge**: Protect-type move 3 turns in a row
```
|-singleturn|p2a: Armarouge|Protect
|move|p1b: Raichu|Zap Cannon|p2a: Armarouge
|-activate|p2a: Armarouge|move: Protect
|move|p1a: Rillaboom|High Horsepower|p2a: Armarouge
|-activate|p2a: Armarouge|move: Protect
|move|p2b: Ampharos|Dragon Pulse|p1a: Rillaboom
|-damage|p1a: Rillaboom|3/199
|-heal|p1a: Rillaboom|15/199|[from] Grassy Terrain
|turn|5
|move|p2a: Armarouge|Protect||[still]
|-fail|p2a: Armarouge
|move|p1b: Raichu|Zap Cannon|p2a: Armarouge
|-damage|p2a: Armarouge|31/160
```

**g0015 turn 8 p1 Raichu**: Protect-type move 3 turns in a row
```
|move|p2b: Ampharos|Protect|p2b: Ampharos
|-singleturn|p2b: Ampharos|Protect
|move|p1a: Pyroar|Hyper Voice|p2b: Ampharos
|-activate|p2b: Ampharos|move: Protect
|turn|8
|move|p1b: Raichu|Protect|p1b: Raichu
|-singleturn|p1b: Raichu|Protect
|move|p2b: Ampharos|Protect||[still]
|-fail|p2b: Ampharos
```

**g0015 turn 8 p2 Ampharos**: Protect-type move 3 turns in a row
```
|-singleturn|p2b: Ampharos|Protect
|move|p1a: Pyroar|Hyper Voice|p2b: Ampharos
|-activate|p2b: Ampharos|move: Protect
|turn|8
|move|p1b: Raichu|Protect|p1b: Raichu
|-singleturn|p1b: Raichu|Protect
|move|p2b: Ampharos|Protect||[still]
|-fail|p2b: Ampharos
|move|p1a: Pyroar|Hyper Voice|p2b: Ampharos
|-damage|p2b: Ampharos|108/175
```

**g0022 turn 8 p1 Garbodor**: Protect-type move 3 turns in a row
```
|move|p2b: Salamence|Hyper Voice|p1a: Garbodor
|-activate|p1a: Garbodor|move: Protect
|move|p2a: Camerupt|Earthquake|p1a: Garbodor|[spread] 
|-activate|p1a: Garbodor|move: Protect
|-immune|p2b: Salamence
|turn|8
|move|p1a: Garbodor|Protect||[still]
|-fail|p1a: Garbodor
|move|p2b: Salamence|Draco Meteor|p1a: Garbodor
|-damage|p1a: Garbodor|154/187
```

## immune_target

- 8x Psychic into Kingambit (Kingambit) - immune
- 6x Expanding Force into Kingambit (Kingambit) - immune
- 3x High Horsepower into Dragonite (Dragonite-Mega) - immune
- 2x Psychic into Houndoom (Houndoom) - immune
- 2x Last Respects into Indeedee (Indeedee-F) - immune
- 2x Toxic into Kingambit (Kingambit) - immune
- 1x Dragon Pulse into Floette (Floette-Mega) - immune
- 1x Last Respects into Furfrou (Furfrou) - immune

**g0208 turn 6 p1 Dragonite**: Dragon Pulse into Floette (Floette-Mega) - immune
```
|switch|p2b: Floette|Floette-Eternal, L50, F|181/181
|turn|6
|detailschange|p2b: Floette|Floette-Mega, L50, F
|-mega|p2b: Floette|Floette|Floettite
|-ability|p2b: Floette|Fairy Aura
|move|p1b: Furfrou|Thunder Wave|p2b: Floette
|-status|p2b: Floette|par
|move|p1a: Dragonite|Dragon Pulse|p2b: Floette
|-immune|p2b: Floette
|move|p2b: Floette|Calm Mind|p2b: Floette
|-boost|p2b: Floette|spa|1
|-boost|p2b: Floette|spd|1
```

**g0228 turn 8 p1 Basculegion**: Last Respects into Furfrou (Furfrou) - immune
```
|-heal|p2a: Furfrou|77/182|[from] item: Leftovers
|turn|8
|move|p2a: Furfrou|Protect||[still]
|-fail|p2a: Furfrou
|move|p1b: Basculegion|Last Respects|p2a: Furfrou
|-immune|p2a: Furfrou
|move|p1a: Armarouge|Armor Cannon|p2a: Furfrou
|-damage|p2a: Furfrou|0 fnt
|-unboost|p1a: Armarouge|def|1
|-unboost|p1a: Armarouge|spd|1
```

**g0249 turn 4 p2 Hippowdon**: High Horsepower into Dragonite (Dragonite-Mega) - immune
```
|detailschange|p1a: Dragonite|Dragonite-Mega, L50, M
|-mega|p1a: Dragonite|Dragonite|Dragoninite
|move|p1b: Sneasler|Dire Claw|p2a: Charizard
|-damage|p2a: Charizard|85/185
|move|p1a: Dragonite|Dragon Pulse|p2a: Charizard
|-damage|p2a: Charizard|6/185
|move|p2a: Charizard|Weather Ball|p1b: Sneasler
|-damage|p1b: Sneasler|0 fnt
|faint|p1b: Sneasler
|move|p2b: Hippowdon|High Horsepower|p1a: Dragonite
|-immune|p1a: Dragonite
|-weather|SunnyDay|[upkeep]
```

**g0249 turn 9 p2 Hippowdon**: High Horsepower into Dragonite (Dragonite-Mega) - immune
```
|-heal|p2b: Hippowdon|215/215|[from] item: Leftovers
|-sideend|p1: p1|move: Tailwind
|turn|9
|move|p1a: Dragonite|Heat Wave|p2b: Hippowdon
|-damage|p2b: Hippowdon|150/215
|-status|p2b: Hippowdon|brn
|move|p2b: Hippowdon|High Horsepower|p1a: Dragonite
|-immune|p1a: Dragonite
|-heal|p2b: Hippowdon|163/215 brn|[from] item: Leftovers
|-damage|p2b: Hippowdon|150/215 brn|[from] brn
```

## tanked_stat_spam

- 8x Draco Meteor at -4 spa
- 1x Draco Meteor at -6 spa
- 1x Close Combat at -4 def
- 1x Close Combat at -5 def
- 1x Close Combat at -6 def

**g0022 turn 8 p2 Salamence**: Draco Meteor at -4 spa
```
|-activate|p1a: Garbodor|move: Protect
|-immune|p2b: Salamence
|turn|8
|move|p1a: Garbodor|Protect||[still]
|-fail|p1a: Garbodor
|move|p2b: Salamence|Draco Meteor|p1a: Garbodor
|-damage|p1a: Garbodor|154/187
|-unboost|p2b: Salamence|spa|2
|move|p2a: Camerupt|Earthquake|p1a: Garbodor|[spread] p1a
|-immune|p2b: Salamence
```

**g0024 turn 5 p2 Salamence**: Draco Meteor at -4 spa
```
|-heal|p1a: Raichu|131/167|[from] Grassy Terrain
|-heal|p2a: Camerupt|12/177|[from] Grassy Terrain
|-heal|p1b: Armarouge|30/160|[from] Grassy Terrain
|-sideend|p2: p2|move: Tailwind
|turn|5
|move|p1b: Armarouge|Protect||[still]
|-fail|p1b: Armarouge
|move|p1a: Raichu|Focus Blast|p2a: Camerupt
|-damage|p2a: Camerupt|0 fnt
|faint|p2a: Camerupt
|move|p2b: Salamence|Draco Meteor|p1b: Armarouge
|-damage|p1b: Armarouge|0 fnt
|-unboost|p2b: Salamence|spa|2
|faint|p1b: Armarouge
```

**g0374 turn 5 p2 Salamence**: Draco Meteor at -4 spa
```
|-supereffective|p2a: Pyroar
|-damage|p2a: Pyroar|0 fnt
|faint|p2a: Pyroar
|turn|5
|move|p1a: Lycanroc|Protect|p1a: Lycanroc
|-singleturn|p1a: Lycanroc|Protect
|move|p2b: Salamence|Draco Meteor|p1a: Lycanroc
|-activate|p1a: Lycanroc|move: Protect
|-sideend|p2: p2|move: Tailwind
|-fieldend|move: Psychic Terrain
```

**g0374 turn 6 p2 Salamence**: Draco Meteor at -4 spa
```
|-singleturn|p1a: Lycanroc|Protect
|move|p2b: Salamence|Draco Meteor|p1a: Lycanroc
|-activate|p1a: Lycanroc|move: Protect
|-sideend|p2: p2|move: Tailwind
|-fieldend|move: Psychic Terrain
|turn|6
|move|p2b: Salamence|Draco Meteor|p1a: Lycanroc
|-crit|p1a: Lycanroc
|-damage|p1a: Lycanroc|0 fnt
|-unboost|p2b: Salamence|spa|2
```

## struggle

- 4x Struggle

**g0225 turn 4 p1 Pyroar**: Struggle
```
|-damage|p1a: Pyroar|37/162
|-start|p1a: Pyroar|Throat Chop|[silent]
|-heal|p1a: Pyroar|47/162|[from] Grassy Terrain
|-heal|p2b: Incineroar|156/202|[from] Grassy Terrain
|switch|p2a: Armarouge|Armarouge, L50, M|160/160
|turn|4
|-activate|p1a: Pyroar|move: Struggle
|move|p1a: Pyroar|Struggle|p2a: Armarouge
|-damage|p2a: Armarouge|146/160
|-ability|p2a: Armarouge|Weak Armor|boost
|-unboost|p2a: Armarouge|def|1
|-boost|p2a: Armarouge|spe|2
```

**g0266 turn 11 p2 Pyroar**: Struggle
```
|-activate|p1a: Furfrou|move: Protect
|-heal|p1a: Furfrou|54/182|[from] item: Leftovers
|turn|11
|move|p1a: Furfrou|Snarl|p2a: Pyroar
|-damage|p2a: Pyroar|118/162 par
|-unboost|p2a: Pyroar|spa|1
|-activate|p2a: Pyroar|move: Struggle
|move|p2a: Pyroar|Struggle|p1a: Furfrou
|-damage|p1a: Furfrou|43/182
|-damage|p2a: Pyroar|77/162 par|[from] recoil
|-heal|p1a: Furfrou|54/182|[from] item: Leftovers
```

**g0266 turn 12 p2 Pyroar**: Struggle
```
|-damage|p1a: Furfrou|43/182
|-damage|p2a: Pyroar|77/162 par|[from] recoil
|-heal|p1a: Furfrou|54/182|[from] item: Leftovers
|turn|12
|move|p1a: Furfrou|Protect|p1a: Furfrou
|-singleturn|p1a: Furfrou|Protect
|-activate|p2a: Pyroar|move: Struggle
|move|p2a: Pyroar|Struggle|p1a: Furfrou
|-activate|p1a: Furfrou|move: Protect
|-heal|p1a: Furfrou|65/182|[from] item: Leftovers
```

**g0266 turn 14 p2 Pyroar**: Struggle
```
|cant|p2a: Pyroar|par
|-heal|p1a: Furfrou|76/182|[from] item: Leftovers
|turn|14
|move|p1a: Furfrou|Snarl|p2a: Pyroar
|-damage|p2a: Pyroar|36/162 par
|-unboost|p2a: Pyroar|spa|1
|-activate|p2a: Pyroar|move: Struggle
|move|p2a: Pyroar|Struggle|p1a: Furfrou
|-damage|p1a: Furfrou|66/182
|-damage|p2a: Pyroar|0 fnt|[from] recoil
|faint|p2a: Pyroar
```

## switch_loop

- 3x switched in 3 times, 3+ within 6 turns

**g0344 turn 7 p2 Basculegion**: switched in 3 times, 3+ within 6 turns
```
|move|p2b: Furfrou|Thunder Wave|p1a: Basculegion
|-status|p1a: Basculegion|par
|move|p2a: Floette|Moonblast|p1a: Basculegion
|-damage|p1a: Basculegion|42/196 par
|move|p1a: Basculegion|Last Respects|p2a: Floette
|-damage|p2a: Floette|0 fnt
|faint|p2a: Floette
|detailschange|p2: Floette|Floette-Eternal, L50, F|[silent]
|-damage|p1a: Basculegion|23/196 par|[from] item: Life Orb
|switch|p2a: Basculegion|Basculegion, L50, M|196/196
```

**g0443 turn 5 p2 Armarouge**: switched in 3 times, 3+ within 6 turns
```
|turn|5
|switch|p2b: Rampardos|Rampardos, L50, M|7/204
|move|p1b: Sneasler|Fake Out|p2a: Salamence
|-damage|p2a: Salamence|129/171
|move|p1a: Pyroar|Dark Pulse|p2b: Rampardos
|-damage|p2b: Rampardos|0 fnt
|faint|p2b: Rampardos
|cant|p2a: Salamence|flinch
|switch|p2b: Armarouge|Armarouge, L50, M|133/160
|turn|6
|move|p1b: Sneasler|Protect|p1b: Sneasler
```

**g0625 turn 7 p1 Toxapex**: switched in 3 times, 3+ within 6 turns
```
|switch|p1b: Kingambit|Kingambit, L50, M|207/207
|move|p2a: Armarouge|Psychic|p1b: Kingambit
|-immune|p1b: Kingambit
|move|p2b: Scrafty|Knock Off|p1a: Avalugg
|-damage|p1a: Avalugg|0 fnt
|-enditem|p1a: Avalugg|Wide Lens|[from] move: Knock Off|[of] p2b: Scrafty
|faint|p1a: Avalugg
|-damage|p2a: Armarouge|0 fnt|[from] psn
|faint|p2a: Armarouge
|-sideend|p2: p2|move: Tailwind
|switch|p1a: Toxapex|Toxapex, L50, M|157/157
```

## mega_unused

- 3x mega holder made moves but never mega evolved

**g0434 turn 6 p2 Ampharos**: mega holder made moves but never mega evolved
```
```

**g0436 turn 6 p2 Ampharos**: mega holder made moves but never mega evolved
```
```

**g0438 turn 8 p2 Ampharos**: mega holder made moves but never mega evolved
```
```

## charge_without_sun

- 1x Solar Beam charging (no sun)

**g0276 turn 8 p2 Charizard**: Solar Beam charging (no sun)
```
|-prepare|p2a: Charizard|Solar Beam
|-anim|p2a: Charizard|Solar Beam|p1b: Houndoom
|-resisted|p1b: Houndoom
|-damage|p1b: Houndoom|97/151
|-weather|none
|turn|8
|move|p1b: Houndoom|Dark Pulse|p2a: Charizard
|-damage|p2a: Charizard|7/185
|move|p2a: Charizard|Solar Beam||[still]
|-prepare|p2a: Charizard|Solar Beam
|turn|9
```

## long_game

- 1x 48 turns, winner b

**g0519 turn 48  **: 48 turns, winner b
```
```