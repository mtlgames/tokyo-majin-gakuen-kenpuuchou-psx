r"""Story-pass chapter files: work/qa/story/chapters/Sxx.txt, one per chapter, `>> id | speaker | JP` / `EN`.

    python -X utf8 tools/story.py      # regenerate after every script edit, then qa_gate.py init

Order: recap (_A), parts _1.._4 in script order, then that chapter's choice menus and TALK chats (those two are
not in story order: labelled as appendices).
"""
import json
import re
from collections import defaultdict
from pathlib import Path

from scenario import SPEAKER_FIX

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / 'work/qa/story/chapters'
PART = 160_000

def load(stem, lang):
    return json.loads((ROOT / f'script/{lang}/{stem}.json').read_text('utf-8'))


def flat(s):
    return s.replace('\n', ' / ')


def entry(i, speaker, jp, en):
    if not jp.strip(' \n　'):
        return f'>> {i} | (empty in JP)'
    return f'>> {i} | {speaker} | {flat(jp)}\n   {flat(en) if en else "(untranslated)"}'


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    choice_ja = {d['id']: d['text'] for d in load('CHOICE', 'ja')}
    choice_en = load('CHOICE', 'en')
    talk_ja = {d['id']: d for d in load('TALK', 'ja')}
    talk_en = load('TALK', 'en')
    talk = defaultdict(list)
    for i in talk_ja:
        talk[int(i.split('-')[1])].append(i)
    stems = defaultdict(list)
    for f in sorted((ROOT / 'script/ja').glob('S*.json')):
        stems[int(f.stem[1:3])].append(f.stem)
    for old in OUT.glob('*.txt'):
        old.unlink()
    files = 0
    for ch, parts in sorted(stems.items()):
        parts.sort(key=lambda s: (s[-1] != 'A', s))      # recap first
        out = [f'# Chapter {ch:02d}: {", ".join(parts)}']
        for stem in parts:
            en = load(stem, 'en')
            out.append(f'\n## {stem}' + (' (chapter recap)' if stem.endswith('A') else ''))
            for m in load(stem, 'ja'):
                sp = SPEAKER_FIX.get(m['id'], m['speaker']) if m['kind'] == 'dialog' else f"({m['kind']})"
                out.append(entry(m['id'], sp, m['text'], en.get(m['id'])))
        ch_ids = [i for i in choice_ja if re.match(rf'S{ch:02d}_', i)]
        if ch_ids:
            out.append('\n## Appendix: choice menus (position in the scene not recorded)')
            out += [entry(i, '(choice)', str(choice_ja[i]), str(choice_en.get(i, ''))) for i in ch_ids]
        # TALK-NN is the schedule-screen chat after chapter NN+1 (TALK-00 recalls the transfer, chapter 1)
        if talk.get(ch - 1):
            out.append('\n## Appendix: TALK chats after this chapter (schedule screen, not story order)')
            out += [entry(i, f"(chat) {talk_ja[i]['speaker']}", talk_ja[i]['text'], talk_en.get(i))
                    for i in talk[ch - 1]]
        chunks, size = [[]], 0
        for line in out:        # files over PART bytes split so one reviewer's context holds a part
            if size > PART:
                chunks.append([f'# Chapter {ch:02d}, continued (earlier part = previous file)'])
                size = 0
            chunks[-1].append(line)
            size += len(line.encode())
        for n, c in enumerate(chunks, 1):
            name = f'S{ch:02d}' + (f'-{n}' if len(chunks) > 1 else '')
            head = [f'(part {n} of {len(chunks)})'] if len(chunks) > 1 else []
            (OUT / f'{name}.txt').write_text('\n'.join(c[:1] + head + c[1:]) + '\n', 'utf-8', newline='\n')
            files += 1
    print(f'{len(stems)} chapters, {files} files -> {OUT}')


if __name__ == '__main__':
    import sys
    if sys.argv[1:]:
        sys.exit(__doc__)
    main()
