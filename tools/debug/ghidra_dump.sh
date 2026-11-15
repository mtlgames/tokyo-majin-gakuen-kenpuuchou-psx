#!/bin/sh
# Headless Ghidra C dump of SLPS_014.32 (project work/ghidra). Needs GHIDRA_INSTALL_DIR (12.1.x + ghidra_psx_ldr)
# and a JDK 21+ in JAVA_HOME.
#   sh tools/debug/ghidra_dump.sh --import          once: import + auto-analysis (~4 min, PsyQ signatures)
#   sh tools/debug/ghidra_dump.sh OUT.c [hex addr...]   no addrs = every function; created functions are saved
repo=$(cd "$(dirname "$0")/../.." && pwd -W)
mkdir -p "$repo/work/ghidra"
if [ "$1" = --import ]; then
  cmd //c "$GHIDRA_INSTALL_DIR\\support\\analyzeHeadless.bat" "$repo/work/ghidra" tmgk \
    -import "$repo/work/disc1/tree/SLPS_014.32" -overwrite > "$repo/work/ghidra/import.log" 2>&1
  tail -3 "$repo/work/ghidra/import.log"
  exit
fi
out=$(cygpath -w "$1"); shift
cmd //c "$GHIDRA_INSTALL_DIR\\support\\analyzeHeadless.bat" "$repo/work/ghidra" tmgk -process SLPS_014.32 \
  -noanalysis -scriptPath "$repo/tools/debug" -postScript DumpC.java "$out" "$@" > "$repo/work/ghidra/dump.log" 2>&1
grep -i "error\|exception" "$repo/work/ghidra/dump.log" | head -5
