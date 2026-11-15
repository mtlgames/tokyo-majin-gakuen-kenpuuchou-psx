"""Shared translation memory with the NDS port (D14): where a PS1 line's Japanese matches an NDS line, use its English.

    python -X utf8 tools/tm.py pull     # NDS script/ja + script/en -> script/tm_nds.json (committed snapshot)
    python -X utf8 tools/tm.py fill     # add TM English to script/en/<sid>.json for ids without English (never overwrites)
    python -X utf8 tools/tm.py fill-event   # technique/unit names, nicknames from NDS skills/units.json -> EVENT
    python -X utf8 tools/tm.py export       # PS1 English the NDS port lacks -> script/tm_ps1.json (NDS reads it)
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


def export():
    """PS1 English the NDS port lacks -> script/tm_ps1.json (same key; the NDS repo reads it from here, D14)."""
    tm, out = json.loads(TM.read_text('utf-8')), {}
    for f in sorted((ROOT / 'script/ja').glob('S*.json')):
        en = json.loads((ROOT / 'script/en' / f.name).read_text('utf-8'))
        for m in json.loads(f.read_text('utf-8')):
            k = key(m['speaker'], m['text'])
            if m['id'] in en and k not in tm:
                out.setdefault(k, {'en': en[m['id']], 'ps1': m['id']})
    # technique names (D26: translated, not romanized), keyed 'tech|' + the name without its padding spaces
    en = json.loads((ROOT / 'script/en/EVENT.json').read_text('utf-8'))
    for m in json.loads((ROOT / 'script/ja/EVENT.json').read_text('utf-8')):
        if m['field'] == 'tech' and m['id'] in en:
            out.setdefault(key('tech', m['text']), {'en': en[m['id']], 'ps1': m['id']})
    (ROOT / 'script/tm_ps1.json').write_text(json.dumps(out, ensure_ascii=False, indent=1), 'utf-8', newline='\n')
    print(len(out), 'PS1 lines -> script/tm_ps1.json')


def event_tm():
    """NDS skills.json / units.json English keyed by (EVENT field, Japanese): technique and unit names."""
    ja = {n: json.loads((NDS / 'script/ja' / f'{n}.json').read_text('utf-8')) for n in ('skills', 'units')}
    en = {n: json.loads((NDS / 'script/en' / f'{n}.json').read_text('utf-8')) for n in ('skills', 'units')}
    tech = {v['ja']: en['skills']['names'][k] for k, v in ja['skills']['names'].items() if k in en['skills']['names']}
    tech.update({k: v for k, v in en['skills']['others'].items() if k not in tech})
    return {'tech': tech, 'surname': en['units']['fields'], 'given': en['units']['fields'], 'nickname': en['units']['nicks']}


def fill_event():
    """script/en/EVENT.json from the NDS tables (never overwrites; kana readings left out)."""
    tm, f = event_tm(), ROOT / 'script/en/EVENT.json'
    en = json.loads(f.read_text('utf-8')) if f.exists() else {}
    new = {}
    for m in json.loads((ROOT / 'script/ja/EVENT.json').read_text('utf-8')):
        hit = tm.get(m['field'], {}).get(m['text'].replace('剄', '勁'))   # PS1 writes 発剄, the NDS port 発勁
        if hit and hit.strip():
            new[m['id']] = hit
    f.write_text(json.dumps(dict(sorted({**new, **en}.items())), ensure_ascii=False, indent=1), 'utf-8', newline='\n')
    print(sum(k not in en for k in new), 'added ->', f)


def exe_tm():
    """{Japanese without spaces or breaks: English} from the NDS item, goods, skill, ui and popup tables."""
    flat = lambda s: re.sub(r'[\s　]', '', s)
    tm = {}

    def pair(ja, en):          # parallel walk: string leaves under the same keys
        if isinstance(ja, str) and isinstance(en, str) and en.strip():
            tm.setdefault(flat(ja), en)
        elif isinstance(ja, dict) and isinstance(en, dict):
            for k in ja.keys() & en.keys():
                pair(ja[k]['ja'] if isinstance(ja[k], dict) and 'ja' in ja[k] else ja[k], en[k])
    for n in ('items', 'goods', 'skills'):
        pair(*(json.loads((NDS / 'script' / s / f'{n}.json').read_text('utf-8')) for s in ('ja', 'en')))
    for sec in json.loads((NDS / 'script/en/ui.json').read_text('utf-8')).values():
        for ja, en in sec.values():
            tm.setdefault(flat(ja), en)
    for ja, en in json.loads((NDS / 'script/en/popups.json').read_text('utf-8')).items():
        tm.setdefault(flat(ja), en.strip())
    return tm


def fill_exe():
    """script/en/EXE.json from exe_tm() where the English fits the string's slot (never overwrites)."""
    import exe
    tm, f = exe_tm(), ROOT / 'script/en/EXE.json'
    en = json.loads(f.read_text('utf-8')) if f.exists() else {}
    new, miss = {}, 0
    for m in json.loads((ROOT / 'script/ja/EXE.json').read_text('utf-8')):
        hit = tm.get(re.sub(r'[\s　]', '', m['text']))
        if hit and m['id'] not in en:
            try:
                exe.encode_en(m, hit.replace('\n', ' '))
                new[m['id']] = hit.replace('\n', ' ')
            except ValueError:
                miss += 1
    f.write_text(json.dumps(dict(sorted({**new, **en}.items())), ensure_ascii=False, indent=1), 'utf-8', newline='\n')
    print(len(new), 'added ->', f, f'({miss} more matched but did not fit)')


if __name__ == '__main__':
    cmd = sys.argv[1]
    if cmd == 'fill-exe':
        fill_exe()
    if cmd == 'pull':
        pull()
    elif cmd == 'fill':
        fill()
    elif cmd == 'fill-event':
        fill_event()
    elif cmd == 'export':
        export()
    elif cmd == 'stats':
        tot = hit = 0
        for _, m, h in matches():
            tot += 1
            hit += bool(h)
        print(f'{hit}/{tot} PS1 messages have NDS English')
