# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 1 (recon). Step 0 done 2026-10-25. No build yet.
- **Done (Step 0):** discs pinned in rom.sha1; PCSX-Redux + SCPH-5500 + mkpsxiso 2.30 + armips 0.11 in tools/;
  smoke boots the original (title ~f5400, Start + circle start a new game), Lua probe logs; guard hook blocks
  `sed -i`; pre-commit rejects a failing test. Disc 1 unpacked (work/disc1, 303 files) and mkpsxiso rebuilds it
  byte-identical (disc 2 unpacked, rebuild not yet tested). Rulings D1-D17 (NDS ones inherited).
- **Next:** phase 1 recon: text encoding (SJIS?) and where the script lives (DATA/A1/Sxx_n.ARC scenario archives,
  EVENT.ARC, TALK.ARC, N_SYS/S_SYS/SYSTEM.ARC, SLPS_014.32), ARC container + compression, font, graphics text survey
  (title logo, opening vertical red text, chapter cards). Compare against the NDS script (`script/ja` there) for TM reuse.
- **Open bugs:** none.
- **Waiting on the user:** nothing.
