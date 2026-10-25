"""batches.py: glossary terms match whole words only; honorific and variable rules hold."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'tools'))
import batches as b

assert b.term_in('ミン', 'ミンが来た') and not b.term_in('ミン', 'タイミングだ')
assert b.term_in('真神', '真神学園の') and b.term_in('京一', 'おい京一は')
assert not b.term_in('さやか', 'さやかな')
sp, terms = b.glossary()
assert sp['京一'] == 'Kyouichi' and ('真神学園', 'Magami Academy') in terms
print('ok')
