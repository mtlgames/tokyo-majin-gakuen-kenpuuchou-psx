r"""Translation batches for translator agents (docs/translator-brief.md): split, check, merge, review pairs.

    python -X utf8 tools/batches.py split [--source scenario] [--only S01_2,S02_1] [--max-chars 3500] [--max 150]
    python -X utf8 tools/batches.py check b001            # until it prints OK (translators run this)
    python -X utf8 tools/batches.py merge b001 b002 .. [--partial]   # checked batches -> script/en/<file>.json
    python -X utf8 tools/batches.py pairs b001             # -> work/tl/b001.pairs.txt for the reviewer
    python -X utf8 tools/batches.py stats
    python -X utf8 tools/batches.py unify                  # branch repeats (same speaker + Japanese) -> same English
work/tl/<b>.tsv: '# ctx' lead-in lines, then id<TAB>speaker<TAB>form<TAB>limit<TAB>jp (rows joined by ' / ').
work/tl/<b>.out.tsv (agent): id<TAB>English, one line each; '\n' (backslash n) forces a row break.
work/tl/<b>.terms.txt: the glossary rows whose Japanese occurs in the batch.
"""
import argparse
import collections
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
import glyphs
import scenario as sc

TL = ROOT / 'work/tl'
# glossary ruling: of the named cast only Urami and Takamizawa keep a drawn-out ～ as "~" (bit parts may)
NO_TILDE = {'Kyouichi', 'Komaki', 'Misato', 'Daigo', 'Kyouko', 'Fujisaki', 'Mizuki', 'Maria', 'Amano', 'Umon',
            'Kisaragi', 'Hirasaka', 'Alan', 'Yukino', 'Hinano', 'Inugami', 'Shigure', 'Anko'}
VAR = re.compile(r'\{(?:pr\d+|pm|pn|pa)\}')
KANJI = re.compile(r'[一-鿿々ヶ]+')
KATA = re.compile(r'[゠-ヿー・]+')
HIRA = re.compile(r'[぀-ゟ]+')
# honorific after a name in the Japanese -> what the English must show (glossary rulings D3/D7)
HONORIFIC = [(r'さん|サン', '-san'), (r'くん|クン|君', '-kun'), (r'ちゃん|チャン', '-chan'), (r'先輩|センパイ', 'senpai'),
             (r'先生|せんせ[いー]?|センセ[イー]?', 'sensei')]
TITLES = {'Director', 'Headmaster'}


def glossary():
    """(speakers {jp: en}, terms [(jp, en)]): both tables of glossary.md."""
    text = (ROOT / 'glossary.md').read_text('utf-8')
    terms = []
    sec = text.split('## Terms', 1)[1].split('\n## ', 1)[0]
    for line in sec.splitlines():
        if line.startswith('|') and not line.startswith('|---'):
            jp, en = (c.strip() for c in line.strip('|').split('|')[:2])
            if jp != 'JP':
                terms.append((jp, en))
    return sc.speakers(), terms


# ---- sources: every message a batch can hold, with its fit check ----

def scenario_msgs(only=None):
    sp = sc.speakers()
    for f in sorted((ROOT / 'script/ja').glob('S*.json')):
        if only and f.stem not in only:
            continue
        for d in json.loads(f.read_text('utf-8')):
            m = sc.Message(**d)
            tag = sp.get(m.speaker, m.speaker) if m.kind == 'dialog' else '-'
            tag_cells = 2 + glyphs.cells(tag) if m.kind == 'dialog' and m.speaker in sp else \
                (2 + len(m.speaker) if m.kind == 'dialog' else 0)
            if m.kind in sc.LIMIT:
                limit = f'1 line, {sc.LIMIT[m.kind] * 2} letters'
            else:
                first = sc.ROW_CELLS - tag_cells - (2 if m.kind == 'dialog' else 0)     # see sc.encode_en
                limit = f'{first * 2}+{(sc.ROW_CELLS - tag_cells) * 2} letters (2 rows) a box, <= {sc.MAX_BOXES} boxes'
            yield {'id': m.id, 'file': f.stem, 'speaker': tag, 'form': m.kind, 'limit': limit, 'jp': m.text,
                   'fit': lambda en, m=m: sc.encode_en(m, en, sp)}


def choice_msgs(only=None):
    def fit(en):
        if '\n' in en or len(glyphs.encode(en)) > sc.CHOICE_MAX:
            raise ValueError(f'choice holds one line of {sc.CHOICE_MAX} letters')
        return [en]
    for d in json.loads((ROOT / 'script/ja/CHOICE.json').read_text('utf-8')):
        if not only or d['id'].rsplit('-', 1)[0] in only or 'CHOICE' in only:
            yield {'id': d['id'], 'file': 'CHOICE', 'speaker': '-', 'form': 'choice',
                   'limit': f'1 line, {sc.CHOICE_MAX} letters', 'jp': d['text'], 'fit': fit}


def table_msgs(only=None):
    """Chats, item descriptions, combo incantations, battle strings. Widths are the widest Japanese row (not yet
    measured in game). shortcut: EVENT names have no width check and kana readings stay Japanese until a battle
    screen is measured (most EVENT English comes from the NDS port: tools/tm.py fill-event)."""
    import combo
    import event
    import exe
    import item
    import talk
    sp = sc.speakers()
    if not only or 'EXE' in only:
        for m in json.loads((ROOT / 'script/ja/EXE.json').read_text('utf-8')):
            if m['id'] in exe.PACKED:       # hand-written: labels joined by '|', each padded to its cells
                continue
            if exe.SPEAKERS[0] <= int(m['id'][4:], 16) < exe.SPEAKERS[1]:
                continue                    # build.py copies the speaker tags

            n = m['text'].count('\r') + 1
            # short one-line fields (names, labels): a glossary term that can't fit is a warning, as in captions
            form = 'exe-short' if n == 1 and exe.width(m) <= 8 else 'exe'
            yield {'id': m['id'], 'file': 'EXE', 'speaker': '-', 'form': form, 'jp': m['text'].replace('\r', '\n'),
                   'limit': f'{exe.width(m) * 2} letters a row' + (f', <= {n} rows' if n > 1 else ', 1 line'),
                   'fit': lambda en, m=m: [exe.encode_en(m, en)]}
    for name, mod in (('TALK', talk), ('ITEM', item), ('COMBO', combo), ('EVENT', event)):
        if only and name not in only:
            continue
        for m in json.loads((ROOT / 'script/ja' / f'{name}.json').read_text('utf-8')):
            speaker, form = '-', 'talk' if name == 'TALK' else name.lower()
            if name == 'EVENT':
                if m['field'].endswith('kana'):
                    continue
                form, limit = m['field'], f'1 line, short (Japanese is {len(m["text"])} cells; width not measured)'
                fit = lambda en, m=m: [event.encode_en(m, en)]
            elif name == 'TALK' and m['kind'] == 'choice':
                form, limit = 'choice', f'1 line, {talk.CHOICE_CELLS * 2} letters'
                fit = lambda en, m=m: list(talk.rows_en(m, en, sp).values())
            elif name == 'TALK':
                speaker = sp.get(m['speaker'], m['speaker'] or '-')
                tag = 2 + (glyphs.cells(speaker) if m['speaker'] in sp else len(m['speaker'] or '')) \
                    if m['speaker'] else 0
                limit = f'{(talk.ROW_CELLS - tag) * 2} letters x 3 rows'
                fit = lambda en, m=m: list(talk.rows_en(m, en, sp).values())
            else:
                limit = f'{mod.ROW_CELLS * 2} letters a row' + (', <= 3 rows' if name == 'ITEM' else '')
                fit = lambda en, m=m, mod=mod: [mod.encode_en(m, en)]
            yield {'id': m['id'], 'file': name, 'speaker': speaker, 'form': form, 'limit': limit, 'jp': m['text'],
                   'fit': fit}


SOURCES = {'scenario': scenario_msgs, 'choice': choice_msgs, 'table': table_msgs}
TABLES = ('TALK', 'ITEM', 'COMBO', 'EVENT', 'EXE')


def file_of(i):
    """The script/en file a message id belongs to."""
    head = i.split('-')[0]
    return 'CHOICE' if re.search(r'-C\d+$', i) else head if head in TABLES else i.rsplit('-', 1)[0]


def all_msgs(only=None):
    return [m for src in SOURCES.values() for m in src(only)]


def english(file):
    f = ROOT / 'script/en' / f'{file}.json'
    return json.loads(f.read_text('utf-8')) if f.exists() else {}


# ---- split ----

def split(source, only, max_chars, max_n):
    TL.mkdir(parents=True, exist_ok=True)
    queued = set()
    for f in TL.glob('b[0-9][0-9][0-9]*.tsv'):
        if not f.name.endswith(('.out.tsv',)):
            queued |= {l.split('\t', 1)[0] for l in f.read_text('utf-8').splitlines() if l and not l.startswith('#')}
    nums = [int(f.name[1:4]) for f in TL.glob('b[0-9][0-9][0-9].tsv')]
    n = max(nums, default=0)
    _, terms = glossary()
    msgs = list(SOURCES[source](only))
    en_cache = {}
    todo = collections.defaultdict(list)            # file -> [(index, msg)] still without English
    for i, m in enumerate(msgs):
        en = en_cache.setdefault(m['file'], english(m['file']))
        if m['id'] not in en and m['id'] not in queued and m['jp'].strip():
            todo[m['file']].append((i, m))
    batches = []
    for file, ms in todo.items():                   # even chunks per file: no 3-message tail batches
        chars = sum(len(m['jp']) for _, m in ms)
        k = max(-(-chars // max_chars), -(-len(ms) // max_n))
        cur, acc, cuts = [], 0, 1
        for im in ms:
            cur.append(im)
            acc += len(im[1]['jp'])
            if acc >= chars * cuts / k and cuts < k:
                batches.append(cur)
                cur, cuts = [], cuts + 1
        if cur:
            batches.append(cur)
    for b in batches:
        n += 1
        name = f'b{n:03d}'
        out = TL / f'{name}.tsv'
        assert not out.exists(), f'{out} exists'
        lines, prev = [], None
        for i, m in b:
            if prev is None or i != prev + 1:        # lead-in before every gap: the messages that precede it
                for j in range(max(0, i - (3 if prev is None else 2), (prev or -1) + 1), i):
                    c = msgs[j]
                    if c['file'] == m['file']:
                        e = en_cache[c['file']].get(c['id'])
                        lines.append(f'# ctx\t{c["speaker"]}\t{c["jp"].replace(chr(10), " / ")}' +
                                     (f'\t{e.replace(chr(10), " / ")}' if e else ''))
            prev = i
            lines.append('\t'.join([m['id'], m['speaker'] or '-', m['form'], m['limit'], m['jp'].replace('\n', ' / ')]))
        out.write_text('\n'.join(lines) + '\n', 'utf-8', newline='\n')
        jp = ''.join(m['jp'] for _, m in b)
        rows = [f'| {a} | {e} |' for a, e in terms if a in jp]
        (TL / f'{name}.terms.txt').write_text('\n'.join(['| JP | EN |'] + rows) + '\n', 'utf-8', newline='\n')
        print(name, b[0][1]['id'], '..', b[-1][1]['id'], len(b), 'msgs', len(jp), 'chars')


# ---- check ----

def read_in(name):
    return [l.split('\t') for l in (TL / f'{name}.tsv').read_text('utf-8').splitlines() if l and not l.startswith('#')]


def read_out(name):
    out, dup = {}, []
    f = TL / f'{name}.out.tsv'
    for k, l in enumerate(f.read_text('utf-8').splitlines(), 1):
        if not l.strip():
            continue
        if '\t' not in l:
            raise SystemExit(f'{f.name}:{k}: no tab: {l[:60]!r}')
        i, en = l.split('\t', 1)
        if i in out:
            dup.append(i)
        out[i] = en
    return out, dup


def term_in(term, jp):
    """Term occurs as a word: katakana/hiragana only as a whole run (ミン inside タイミング is not a term), kanji
    anywhere in a kanji run, mixed-script terms as a substring."""
    for rx in (KATA, HIRA):
        if rx.fullmatch(term):
            return term in rx.findall(jp)
    if KANJI.fullmatch(term):
        return any(term in run for run in KANJI.findall(jp))
    return term in jp


def check(name, current=False):
    """current: lint the batch's ids as they stand in script/en (after polish), not its .out.tsv."""
    sp, terms = glossary()
    byid = {m['id']: m for m in all_msgs({file_of(r[0]) for r in read_in(name)})}
    ids = [r[0] for r in read_in(name)]
    if current:
        out, dup = {}, []
        for f in {file_of(i) for i in ids}:
            out.update({i: e for i, e in english(f).items() if i in ids})
    else:
        out, dup = read_out(name)
    errs, warn = [], []
    errs += [f'duplicate id {i}' for i in dup]
    errs += [f'missing {i}' for i in ids if i not in out]
    errs += [f'extra id {i}' for i in out if i not in ids]
    # in-text names: glossary terms (2+ chars) and speaker names that are part of a term (天野 -> Eri Amano)
    term_words = {w for _, e in terms for w in e.split()}
    term_words -= {w for e in sp.values() if ' ' in e and '&' not in e and "'" not in e for w in e.split()}  # Student
    names = [(a, e) for a, e in terms if len(a) >= 2 and not e.startswith(('-', '('))] + \
            [(a, e) for a, e in sp.items() if len(a) >= 2 and e in term_words]
    for i in ids:
        if i not in out or i not in byid:     # not in byid: no longer translated (exe.SPEAKERS, filled by the build)
            continue
        m, en = byid[i], out[i].replace('\\n', '\n')
        if en == '' and i.startswith('EXE-'):   # build.py: "" blanks an EXE label (話 after "Ch 1")
            continue
        if not en.strip():
            errs.append(f'{i}: empty')
            continue
        bad = sorted({c for c in en if not (32 <= ord(c) < 127 or c == '\n')})
        if bad or '\t' in en:
            errs.append(f'{i}: non-ASCII {bad}')
            continue
        if '*' in en:
            errs.append(f'{i}: no asterisks (sounds as words: "Sniff...")')
        if '~' in en and m['speaker'] in NO_TILDE:
            errs.append(f'{i}: no "~" for {m["speaker"]} (only Urami and Takamizawa keep it)')
        if sorted(VAR.findall(m['jp'])) != sorted(VAR.findall(en)):
            errs.append(f'{i}: name variables {VAR.findall(m["jp"])} -> {VAR.findall(en)}')
        if re.search(r'\{(?:pr\d+|pm|pn|pa)\}[A-Za-z]|[A-Za-z]\{(?:pr\d+|pm|pn|pa)\}', en):
            errs.append(f'{i}: letters glued to a name variable')
        if re.search(r'\{pr\d+\}-?(san|kun|chan|senpai|sensei)', en, re.I):
            errs.append(f'{i}: {{prNN}} already has its honorific')
        try:
            lines = m['fit'](en)
            if len(lines) > 2 and m['form'] == 'dialog':
                warn.append(f'{i}: {(len(lines) + 1) // 2} boxes')
        except ValueError as e:
            errs.append(str(e))
        jp = re.sub(r'¦[^«]*«([^»]*)»', r'\1', m['jp'])     # ruby: the reading is what is said (学園«がっこう»)
        for a, e in names:
            if a in jp and any(a != b and a in b and b in jp for b, _ in names):
                continue        # 鬼道 inside 鬼道衆: the longer term is checked instead
            if a in jp and not any(x.lower() in en.lower() for x in e.split(' / ')) and term_in(a, jp):
                # shortcut: captions/recaps are one 14-cell line until their real width is measured; terms may drop
                (warn if m['form'] in sc.LIMIT or m['form'] == 'exe-short' else errs).append(
                    f'{i}: glossary {a} = {e} missing')
            for jh, eh in HONORIFIC:
                if e in TITLES or not e[:1].isupper():
                    break       # 院長センセー = "the Director", ラーメン屋さん = "ramen shop": titles and common nouns take none
                if re.search(re.escape(a) + f'(?:{jh})', jp) and eh not in en.lower():
                    errs.append(f'{i}: {a}+honorific -> "{eh}" missing')
    f = ROOT / 'script/lint_ok.txt'
    ok = {l.split('\t')[0] for l in f.read_text('utf-8').splitlines() if l and not l.startswith('#')} if f.exists() else set()
    errs = [e for e in errs if e.split(':')[0].removeprefix('missing ') not in ok]
    for e in errs:
        print('ERROR', e)
    for w in warn:
        print('note ', w)
    print('OK' if not errs else f'{len(errs)} errors', f'({len(ids)} ids, {len(warn)} multi-box)')
    return errs


# ---- merge / pairs / stats ----

def merge(names, partial=False):
    """partial: merge the lines that pass and leave the failing ids without English (Japanese in the build)."""
    bad = {}
    for name in names:
        errs = check(name)
        if errs and not partial:
            raise SystemExit(f'{name}: fix the errors first')
        bad[name] = {e.split(':')[0].split()[-1] for e in errs}
    for name in names:
        out, _ = read_out(name)
        out = {i: en for i, en in out.items() if i not in bad[name]}
        files = collections.defaultdict(dict)
        for i, en in out.items():
            files[file_of(i)][i] = en.replace('\\n', '\n')
        for file, new in files.items():
            write_en(file, {**english(file), **new})
        print(name, 'merged', len(out))


def write_en(file, en):
    (ROOT / 'script/en' / f'{file}.json').write_text(json.dumps(dict(sorted(en.items())), ensure_ascii=False, indent=1),
                                                    'utf-8', newline='\n')


def unify():
    """Same speaker + same Japanese in one script (branch repeats, chats repeated across chapters) -> the English
    of the first one translated. Chat choices unify at any length, but only under the same question: 好き after
    "do you like flowers?" is not 好き after "do you like me?"."""
    n = 0
    for f in sorted((ROOT / 'script/ja').glob('S*.json')) + [ROOT / 'script/ja/TALK.json']:
        en, first, k, asked = english(f.stem), {}, n, None
        for d in json.loads(f.read_text('utf-8')):
            i, key = d['id'], (d['speaker'], d['text'])
            if d.get('kind') == 'choice':
                key += (asked,)
            else:
                asked = d['text']
            if i in en and '！？' in d['text'] and '？！' not in d['text'] and re.search(r'\?!(?!!)', en[i]):
                en[i], n = re.sub(r'\?!(?!!)', '!?', en[i]), n + 1     # house style: ！？ = "!?"
            spaced = re.sub(r'(\w)--(\w)', r'\1 -- \2', en.get(i, ''))
            if d.get('kind') == 'caption' and i in en and spaced != en[i] and len(spaced) <= 2 * sc.LIMIT['caption']:
                en[i], n = spaced, n + 1     # captions: "Inn -- Lobby" where it fits; tight "--" otherwise
            if i in en and (len(d['text']) >= 12 or d.get('kind') == 'choice'):  # short lines change with context
                e = first.setdefault(key, en[i])
                if en[i] != e:
                    en[i], n = e, n + 1
        if n > k:
            write_en(f.stem, en)
    print('unified', n, 'repeats')


def pairs(name):
    rows = read_in(name)
    out, _ = read_out(name)
    msgs = all_msgs({file_of(r[0]) for r in rows})
    pos = {m['id']: k for k, m in enumerate(msgs)}
    lines = []
    for r in rows:
        k = pos[r[0]]
        for j in range(k - 2, k + 3):
            if 0 <= j < len(msgs):
                c = msgs[j]
                en = out.get(c['id']) or english(c['file']).get(c['id'], '')
                mark = '>>' if j == k else '  '
                lines.append(f'{mark} {c["id"]} | {c["speaker"]} | {c["jp"].replace(chr(10), " / ")} | {en}')
        lines.append('')
    (TL / f'{name}.pairs.txt').write_text('\n'.join(lines), 'utf-8', newline='\n')
    print(TL / f'{name}.pairs.txt')


def stats():
    per = collections.Counter()
    for f in sorted((ROOT / 'script/ja').glob('S*.json')):
        ja = json.loads(f.read_text('utf-8'))
        en = english(f.stem)
        per['msgs'] += len(ja)
        per['en'] += sum(m['id'] in en for m in ja)
    print(f'scenario: {per["en"]}/{per["msgs"]} messages have English')


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('cmd', choices=['split', 'check', 'merge', 'pairs', 'stats', 'unify'])
    ap.add_argument('batches', nargs='*')
    ap.add_argument('--source', default='scenario', choices=list(SOURCES))
    ap.add_argument('--only', type=lambda s: set(s.split(',')))
    ap.add_argument('--partial', action='store_true', help='merge: skip failing ids instead of refusing')
    ap.add_argument('--current', action='store_true', help='check: lint script/en instead of the .out.tsv')
    ap.add_argument('--max-chars', type=int, default=3500)
    ap.add_argument('--max', type=int, default=150)
    a = ap.parse_args()
    if a.cmd == 'split':
        split(a.source, a.only, a.max_chars, a.max)
    elif a.cmd == 'check':
        sys.exit(1 if any([check(b, a.current) for b in a.batches]) else 0)
    elif a.cmd == 'merge':
        merge(a.batches, a.partial)
    elif a.cmd == 'pairs':
        for b in a.batches:
            pairs(b)
    elif a.cmd == 'unify':
        unify()
    else:
        stats()
