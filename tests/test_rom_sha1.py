"""rom.sha1 lists both discs in sha1sum format (check_rom.py reads it before every build)."""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
lines = [l for l in (ROOT / 'rom.sha1').read_text(encoding='utf-8').splitlines() if l and not l.startswith('#')]
assert len(lines) == 2, lines
for l in lines:
    assert re.fullmatch(r'[0-9a-f]{40}  rom/.+ \(Disc [12]\) .+\.bin', l), l
print('ok')
