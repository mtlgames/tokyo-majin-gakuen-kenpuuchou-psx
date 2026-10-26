"""bgtext: a 4bpp TIM unpacked to a pixel per byte packs back to the same bytes (low nibble = left pixel)."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'tools'))
import bgtext

pix = bytes(range(256))
t = bgtext.as8({'w': 64, 'h': 2, 'pix': pix, 'clut': (0, 0, 80, 1, b'\0' * 160)})
assert t['pix'][:4] == bytes([0, 0, 1, 0]) and t['w'] == 128 and t['clut'][2] == 16
assert bgtext.pack4(t['pix']) == pix
