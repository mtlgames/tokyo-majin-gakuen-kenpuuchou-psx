# Tokyo Majin Gakuen Kenpuuchou (PS1) English translation

Skill: translate-retro-game (Claude Code: plugin, enabled in .claude/settings.json; other agents: `<SKILL_DIR>/SKILL.md`; `$SKILL` = the directory holding its SKILL.md, for the plugin `~/.claude/plugins/marketplaces/retro-translation/skills/translate-retro-game`; `python tools/skill.py` prints it). Read it before ROM, text or QA work.

Sister project: the NDS port, `H:\translation\tokyo-majin-gakuen-kenpuuchou` (env `NDS_REPO`). Same style, glossary and rulings; English is shared through a translation memory (D14).

## Commands (run from repo root)
- Build:    not built yet (phase 3+). Will check the dump against `rom.sha1` first.
- Check:    `python -X utf8 tools/check.py` (tests + lint; the pre-commit hook runs this)
- Smoke:    `python -X utf8 $SKILL/scripts/emu.py "rom/Tokyo Majin Gakuen - Kenpuuchou (Japan) (Disc 1) (You).cue" --out work/qa/smoke --route tools/routes/boot.txt --smoke` (swap in the build's .cue once one exists). Title at ~f5400; Japanese games confirm with circle.
- Warp:     not built yet (phase 2: `tools/debug/`; never ask the user to play to a scene)
- Release:  not built yet; xdelta per .bin, never publish without the user.
- Clean:    `python -X utf8 tools/clean.py`

## Paths
- Original discs: `rom/... (Disc 1) (You).bin/.cue`, `(Disc 2) (In)` (gitignored; SHA-1 in `rom.sha1`, checked by `tools/check_rom.py`). Exe `SLPS_014.32`.
- Emulator: PCSX-Redux nightly 29621 (2026-10-25, distrib.app dev-win-x64 manifest; `fetch_emu.py pcsx`) in `tools/pcsx/`; BIOS SCPH-5500 `tools/bios/` (`fetch_emu.py psx-bios`). Disc tools: mkpsxiso/dumpsxiso 2.30 `tools/mkpsxiso/mkpsxiso-2.30-win64/` (github Lameguy64/mkpsxiso); armips 0.11.0 `tools/armips/` (github Kingcom/armips). All gitignored. Savestates: `work/states/`.
- Unpacked discs: `work/disc{1,2}/tree` + `layout.xml` (dumpsxiso; mkpsxiso rebuild from it is byte-identical).
- Glossary: `glossary.md`. RE notes index: `docs/re/README.md`. Fonts and their licences: `docs/fonts.md`.

## Rulings
- Edit source files (.py .lua .asm .tbl .json) only with the file-edit tool; scripts here read and analyse, never `.replace()` and write back.
- Subagents: dispatch the `.claude/agents/` types (translator, reviewer, visual-qa, playtester), never general-purpose: their short tool list cuts each agent's start-up context from ~43k to ~9k tokens.
- The user's decisions, with the options and reasons: `docs/decisions.md`. Read it before asking the user anything; add each new ruling there the same session.
- Player bug reports: GitHub issues (`gh issue list --label bug`). Copy the attached save into `work/states/`, reproduce in the emulator, fix, commit with `Fixes #N`, and update `docs/status.md`.
- User playtests in DuckStation: close it before building (it locks the .bin). No user saves: the debug tool reaches scenes.

## Status
`docs/status.md`: done, next, open bugs. Update it at the end of every session.
