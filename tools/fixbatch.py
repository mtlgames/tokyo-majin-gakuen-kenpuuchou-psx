"""Fix batch for lines that already have English (playtest / review fixes): the ids of work/tl/<name>.out.tsv ->
work/tl/<name>.tsv (+ .terms.txt) in the batches.py format, so `batches.py check <name>` and `merge <name>` work.

    python -X utf8 tools/fixbatch.py kps1-a      # after writing work/tl/kps1-a.out.tsv (id<TAB>English)
"""
import sys

import batches

name = sys.argv[1]
out, dup = batches.read_out(name)
assert not dup, f'duplicate ids: {dup}'
msgs = {m['id']: m for m in batches.all_msgs()}
bad = [i for i in out if i not in msgs]
assert not bad, f'unknown ids: {bad}'
lines = ['\t'.join([i, msgs[i]['speaker'] or '-', msgs[i]['form'], msgs[i]['limit'], msgs[i]['jp'].replace('\n', ' / ')])
         for i in out]
(batches.TL / f'{name}.tsv').write_text('\n'.join(lines) + '\n', 'utf-8', newline='\n')
_, terms = batches.glossary()
jp = ''.join(msgs[i]['jp'] for i in out)
(batches.TL / f'{name}.terms.txt').write_text('\n'.join(['| JP | EN |'] + [f'| {a} | {e} |' for a, e in terms if a in jp])
                                             + '\n', 'utf-8', newline='\n')
print(name, len(lines), 'ids')
