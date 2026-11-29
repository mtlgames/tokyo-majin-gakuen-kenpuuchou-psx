references/platform-ps1.md: dumpsxiso -x without -s writes its layout XML into the current directory (two strays got committed); always pass -s.
references/platform-ps1.md: armips -temp FILE writes a listing with the address of every emitted line: a ready allowed-regions list for romdiff/romcheck of an armips stage.
references/emulator-qa.md: as an Orca worker (no subagents), visual QA runs per qa_gate chunk through review_agent.py claude; the reviewer can't run sheet.py, so its last message is the verdict TSV and tools/debug/visual_review.py filters it.
references/platform-ps1.md: emu.py --var X=1 reaches the Lua as a global; a guard 'if X then' is true for any set var (incl. 0) — pass the var only when on.
scripts/sheet.py: --crop outside the image (e.g. play.py's 2x-upscaled coordinates on emu.py's 320x240 frames) dies with struct.error in write_png instead of a clear 'crop outside image' message.
references/emulator-qa.md: play.py --every frames land in SESSION/_run and are overwritten by the next --every step: copy the frame you need before the next call.
