"""Shared translation memory with the NDS port (D14): where a PS1 line's Japanese matches an NDS line, use its English.

    python -X utf8 tools/tm.py pull     # NDS script/ja + script/en -> script/tm_nds.json (committed snapshot)
    python -X utf8 tools/tm.py fill     # add TM English to script/en/<sid>.json for ids without English (never overwrites)
    python -X utf8 tools/tm.py stats
NDS repo: env NDS_REPO, default ../tokyo-majin-gakuen-kenpuuchou. Matching key: speaker + text with ruby readings,
line breaks and spaces dropped and ・・・ written as … (the NDS port's form).
"""
import json
import os
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NDS = Path(os.environ.get('NDS_REPO', ROOT.parent / 'tokyo-majin-gakuen-kenpuuchou'))
TM = ROOT / 'script/tm_nds.json'


def key(speaker, text):
    t = re.sub(r'[《«][^》»]*[》»]', '', text).replace('¦', '').replace('・・・', '…').replace('｜', '―')
    return f'{speaker or ""}|' + re.sub(r'[\s　]', '', t)


def pull():
    tm = {}
    for en_f in sorted((NDS / 'script/en').glob('s[0-9]*.json')):
        en = json.loads(en_f.read_text('utf-8'))
        for m in json.loads((NDS / 'script/ja' / en_f.name).read_text('utf-8')):
            if m['id'] in en:
                tm.setdefault(key(m['speaker'], m['text']), {'en': en[m['id']], 'nds': m['id']})
    TM.write_text(json.dumps(tm, ensure_ascii=False, indent=1), 'utf-8', newline='\n')
    print(len(tm), 'NDS lines ->', TM)


def matches():
    tm = json.loads(TM.read_text('utf-8'))
    for f in sorted((ROOT / 'script/ja').glob('S*.json')):
        for m in json.loads(f.read_text('utf-8')):
            yield f.stem, m, tm.get(key(m['speaker'], m['text']))


def fill():
    added = {}
    for sid, m, hit in matches():
        if hit:
            added.setdefault(sid, {})[m['id']] = hit['en']
    for sid, new in added.items():
        f = ROOT / 'script/en' / f'{sid}.json'
        en = json.loads(f.read_text('utf-8')) if f.exists() else {}
        n = sum(k not in en for k in new)
        en = {**new, **en}                                   # existing English wins
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(json.dumps(dict(sorted(en.items())), ensure_ascii=False, indent=1), 'utf-8', newline='\n')
        print(sid, n, 'added')


if __name__ == '__main__':
    cmd = sys.argv[1]
    if cmd == 'pull':
        pull()
    elif cmd == 'fill':
        fill()
    elif cmd == 'stats':
        tot = hit = 0
        for _, m, h in matches():
            tot += 1
            hit += bool(h)
        print(f'{hit}/{tot} PS1 messages have NDS English')
