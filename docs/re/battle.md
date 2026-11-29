# Battle (units, combos)

- **Units** (verified, `tools/debug/units.lua` on `work/states/01_battle-fresh.sstate`): array at [0x801054E0],
  count [0x80105448], 0x29C B each. +0x258 x, +0x25A y (halfwords), +4 -> character data (+0x59 char id, +0x5A
  nonzero = alive, +0 flags: 0x80 ally, 0x40 enemy). Current actor [0x8010512C]. Battle 1: hero id 0, Kyouichi id 1.
- **Battle state** [0x80105418] (battle input switch near 0x8003C000): 0x0E = actor command menu (Move, Skill, Combo, Item,
  Status, Wait; cursor [0x80105138]), 0x21 = combo list, 0x22 = combo target.
- **Combos** (verified, combo 23 and 27 performed in battle 1 via `tools/debug/combo_stage.lua`): table 0x800F6808,
  11 B per combo k (0..36): member count, extra count (5th+ members may stand diagonal), 8 member char ids (0xFF
  pad), slot mask (bit 7-i = neighbour slot i of the target, slots from FUN_8004836c: zig-zag columns; 0x5A =
  slots 1,3,4,6). FUN_800486DC fills [0x8010BB80+k] (combo shown in the list) for each enemy next to the actor;
  FUN_80048424 checks one combo. Records [0x801053F0] (62 B: name, attack, ...). Incantation k = SYSTEM.ARC entry
  80+k (`tools/combo.py`); the cut-in centres each row and draws it over the speaker portraits, as in JP.
