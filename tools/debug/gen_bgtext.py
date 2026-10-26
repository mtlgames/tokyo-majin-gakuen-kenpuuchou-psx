"""One-off: script/bgtext.json for the PS1 from the sweep index and the NDS repo's bgtext.json (D14)."""
import json
rows = {int(r.split('\t')[0]): r.split('\t') for r in open('work/gfx/sweep/index.tsv', encoding='utf8').read().splitlines()}
nds = json.load(open('../tokyo-majin-gakuen-kenpuuchou/script/bgtext.json', encoding='utf8'))
by_img = {s['img']: s for s in nds['screens']}


def key(n):
    r = rows[n]
    return r[1].split('/DATA/')[1] + '@' + r[2]


screens = []


def like(n, img, **extra):
    s = {k: v for k, v in by_img[img].items() if k not in ('img',)}
    b = s.pop('boxes')[0]
    e = {'tim': key(n), 'ja': s.get('ja', '')}
    e.update({k: v for k, v in b.items() if k != 'box'})
    e.update(extra)
    screens.append(e)


# opening narration: 13 TIMs at 0x1000 + 0x12000 k in S01_1 = NDS 7/0..7/12
for k in range(13):
    s = by_img[f'7/{k}']['boxes'][0]
    screens.append({'tim': f'A1/S01_1.ARC@{0x1000 + 0x12000 * k:#x}', 'poem': 'fengshui', 'show': s['show']})
for n, img in ((12, '5/0'), (35, '5/1'), (34, '5/2'), (101, '5/3'), (121, '5/4')):
    like(n, img)
for n, img in zip((195, 196, 197, 198, 240, 241, 242, 243), ('8/39', '8/40', '8/41', '8/42', '8/46', '8/47', '8/48', '8/49')):
    like(n, img)
for n, img in zip((1979, 1980, 1983, 1985, 1987, 1988, 1989, 1990, 2000),
                  ('7/21', '7/23', '7/24', '7/25', '7/26', '7/22', '7/27', '7/28', '7/29')):
    like(n, img)
for n, img in zip((1100, 1102, 1103, 1104, 1105, 1106, 1108, 1109, 1110, 1111),
                  ('7/40', '7/69', '7/70', '7/74', '7/75', '7/76', '7/78', '7/79', '7/81', '7/77')):
    like(n, img)
# S08_1 poems build up on one screen, a Japanese row at a time: show = English lines up to the same non-blank count
import sys
sys.path.insert(0, 'tools')
import bgtext
groups = ((range(378, 387), ['deprofundis', 'lead'], {'size': 13, 'gap': 1, 'top': 14}), ((389, 390), ['clear'], {}),
          ((392, 393), ['grace'], {}), (range(399, 405), ['soil'], {}), (range(414, 418), ['dusk'], {}),
          (range(421, 428), ['autumn'], {}))
for nums, names, extra in groups:
    lines = [ln for p in names for ln in nds['poems'][p]['lines']]
    for n in nums:
        t = bgtext.find(key(n))
        w = t['w'] * 2
        m = bgtext.text_mask(t)
        ink = [sum(m[y * w:(y + 1) * w]) > 6 for y in range(t['h'])]   # skips the thin rule
        jp = sum(1 for y in range(t['h']) if ink[y] and not (y and ink[y - 1]))
        show = [k + 1 for k, ln in enumerate(lines) if ln][min(jp, sum(1 for ln in lines if ln)) - 1]
        screens.append(dict({'tim': key(n), 'poem': names if len(names) > 1 else names[0], 'show': show}, **extra))
screens.append({'tim': key(617), 'ja': 'つづく', 'lines': ['To be continued'], 'size': 22})


def red_blocks(n, gap=12):
    """Boxes around the red text of a picture (sepia art is not red), split where rows of red are gap+ apart."""
    t = bgtext.find(key(n))
    w, h = t['w'] * 2, t['h']
    cols, _ = bgtext.palette(t)
    red = [(x, y) for y in range(h) for x in range(w)
           if (c := cols[t['pix'][y * w + x]])[0] > 60 and c[0] > 2 * c[1] and c[0] > 2 * c[2]]
    ys = sorted({y for _, y in red})
    groups, cur = [], [ys[0]]
    for y in ys[1:]:
        if y - cur[-1] > gap:
            groups.append(cur)
            cur = []
        cur.append(y)
    groups.append(cur)
    out = []
    for g in groups:
        xs = [x for x, y in red if g[0] <= y <= g[-1]]
        out.append([max(0, min(xs) - 3), max(0, g[0] - 3), min(w - 1, max(xs) + 3), min(h - 1, g[-1] + 3)])
    return out


# staff credits (D16): Hepburn without long vowels like the NDS staff roll; an initial where the reading is unsure
credits = {736: ['Planning', 'Chikara Saito'], 737: ['Script', 'Akiyoshi Imai', 'A. Kawasaki'],
           738: ['Character Design', 'M. Kobayashi'], 739: ['Monster Design', 'Shuichi Kaneko'],
           740: ['Item Design', 'Madoka Iwahara'], 741: ['Music', 'Takashi Nitta'],
           742: ['Sound', 'Hiroyuki Hamada', 'T. Matsushita'], 743: ['3D Designer', 'Yoshiyuki Hirano'],
           744: ['2D Designer', 'Hitoshi Aoki'], 745: ['Programmers', 'A. Kono', 'T. Ueshima'],
           746: ['Producer', 'K. Enoi'], 747: ['Executive Producer', 'Hiroaki Kai'], 748: ['Director', 'Akiyoshi Imai']}
for n, lines in credits.items():
    blocks = red_blocks(n, gap=40)
    assert len(blocks) == 1, (n, blocks)
    x0, y0, x1, y1 = blocks[0]
    box = [max(0, x0 - 30), y0, min(319, x1 + 30), y1]      # room for English wider than the kana
    screens.append({'tim': key(n), 'boxes': [{'box': box, 'lines': lines, 'size': 15, 'gap': 2}]})
for n, texts in ((749, (['Tokyo Majin Gakuen Kenpuuchou'], ['The End'], ['Part One: The Kidou Arc'])),
                 (1135, (['Tokyo Majin Gakuen Kenpuuchou'], ['The End'])), (2030, (['The End'],))):
    blocks = red_blocks(n)
    assert len(blocks) == len(texts), (n, blocks)
    screens.append({'tim': key(n), 'boxes': [
        {'box': [max(0, b[0] - 70), b[1], min(319, b[2] + 70), b[3]], 'lines': t, 'size': 40 if t == ['The End'] else 16} for b, t in zip(blocks, texts)]})
cards = [54, 97, 148, 170, 222, 258, 329, 434, 525, 597, 643, 686, 706, 1741, 1803, 1835, 1865, 1887, 1901, 1937,
         1955, 2002, 2021, 1085, 1112, 1131]
for i, n in enumerate(cards):
    screens.append({'tim': key(n), 'card': i})
# battle hall card and the victory / defeat verse screens (SYSTEM.ARC), NDS sprite-cell wording
cells = {c['dir']: [b['lines'] for bs in c['cells'].values() for b in bs] for c in nds['cells']}
win, lose = cells['2/4/5'], cells['2/4/19']
screens += [
    {'tim': 'SYSTEM.ARC@0x5f800', 'ja': '鬪戦之間', 'boxes': [
        {'box': [118, 36, 205, 200], 'lines': cells['2/4/7'][0], 'size': 24, 'gap': 6}]},
    {'tim': 'SYSTEM.ARC@0xe4800', 'ja': '勝関之祝詠 + verse, 獲得金 報奨金 合計', 'boxes': [
        {'box': [150, 10, 319, 34], 'lines': win[0], 'size': 18}, {'box': [150, 35, 319, 55], 'lines': win[1], 'size': 11},
        {'box': [150, 56, 319, 200], 'lines': win[2], 'size': 13, 'gap': 4},
        {'box': [14, 150, 82, 170], 'lines': ['Earned'], 'size': 15}, {'box': [14, 177, 82, 196], 'lines': ['Bonus'], 'size': 15},
        {'box': [14, 203, 82, 222], 'lines': ['Total'], 'size': 15}]},
    {'tim': 'SYSTEM.ARC@0xf7800', 'ja': '黄泉国行之詠 + verse', 'boxes': [
        {'box': [150, 8, 319, 50], 'lines': lose[0], 'size': 18}, {'box': [150, 51, 319, 71], 'lines': lose[1], 'size': 11},
        {'box': [150, 72, 319, 212], 'lines': lose[2], 'size': 13, 'gap': 4}]}]
# battle label sheet (4bpp): phase banners as NDS g_battle_ui, status icons as 3-letter tags (glossary names)
icons = ['PSN', 'PET', 'PAR', 'SLP', 'CNF', 'CHM', 'BLD', 'CRS', 'RAS', 'KON', 'KUJ', 'BLS']
anton, narrow = 'Anton-Regular.ttf', 'LiberationSansNarrow-Bold.ttf'
screens.append({'tim': 'SYSTEM.ARC@0x10a800', 'ja': '戦闘開始 味方之行動 敵方之行動 残り 能力覚醒, 毒石痺眠乱魅暗呪 羅剛孔祝', 'boxes': [
    {'box': [0, 6, 255, 29], 'lines': ['Battle Start'], 'font': anton, 'size': 22},
    {'box': [0, 32, 191, 69], 'lines': ['Ally Phase'], 'font': anton, 'size': 32},
    {'box': [0, 72, 191, 109], 'lines': ['Enemy Phase'], 'font': anton, 'size': 32},
    # the game shows only the Japanese labels' own cells: 残り 192-223, 能力覚醒 192-247
    {'box': [192, 32, 223, 53], 'lines': ['Left'], 'font': anton, 'size': 18},
    {'box': [192, 56, 247, 80], 'lines': ['Awakening'], 'font': narrow, 'size': 14}] + [
    {'box': [32 * (i % 8), 192 + 32 * (i // 8), 32 * (i % 8) + 31, 222 + 31 * (i // 8)], 'lines': [s], 'font': anton,
     'size': 16} for i, s in enumerate(icons)]})
for b in screens[-1]['boxes']:
    b.update(ink=[255, 176, 0], outline=True)
# title menu (NDS title.json wording) and the no-memory-card warning (wording as the save screens)
narrow_reg = 'LiberationSansNarrow-Regular.ttf'
screens += [
    {'tim': 'SYSTEM.ARC@0x15a800', 'ja': '初めから 続きから', 'boxes': [
        {'box': [0, 0, 103, 15], 'lines': ['New Game'], 'font': narrow, 'size': 14},
        {'box': [0, 16, 103, 31], 'lines': ['Continue'], 'font': narrow, 'size': 14}]},
    {'tim': 'SYSTEM.ARC@0x4c800', 'ja': '警告 メモリーカードが ささっていないので セーブ・ロードは 行えません。ご注意下さい。 / あら？', 'boxes': [
        {'box': [14, 12, 152, 50], 'lines': ['Warning'], 'size': 28, 'ink': [200, 16, 16]},
        {'box': [14, 56, 152, 130], 'lines': ['No Memory Card', 'inserted, so you', 'cannot save or load.', 'Please take note.'],
         'size': 14, 'gap': 3, 'ink': [200, 16, 16]},
        # two speech bubbles: 「…あら？」 right, 「……」 left
        {'box': [188, 26, 211, 82], 'lines': ['...', 'Oh?'], 'font': narrow_reg, 'size': 11, 'gap': 2, 'ink': [40, 40, 40]},
        {'box': [162, 60, 181, 84], 'lines': ['...'], 'font': narrow_reg, 'size': 11, 'ink': [40, 40, 40]}]}]
# battle help pages (SYSTEM 1732-1735): white text over dark art, relettered with the game's own Latin letters
def help_rows(rows, x_label=30, x_text=70, x_end=250):
    """rows: (top y of the Japanese line, label or None, [lines][, x end]): one box per entry, line pitch 10."""
    out = []
    for y, label, lines, *end in rows:
        if label:
            out.append({'box': [x_label, y, x_text - 1, y + 8], 'lines': [label]})
        out.append({'box': [x_text, y, end[0] if end else x_end, y + 10 * len(lines) - 2], 'lines': lines})
    return out


def help_page(off, ja, title, boxes):
    title = dict({'font': narrow, 'size': 14, 'gap': 1}, **title)
    for b in boxes:
        b.update(font=narrow_reg, lh=10)
    for b in [title] + boxes:
        b.update(inpaint='bright', ink=[238, 230, 230], outline=True)
    return {'tim': f'SYSTEM.ARC@{off:#x}', 'ja': ja, 'boxes': [title] + boxes}


screens.append(help_page(0x991000, 'キャラクターウインドウ: レベル 生命力 攻撃力 防御力 精神力 行動力 経験値 弱点',
    {'box': [8, 7, 96, 35], 'lines': ['Character', 'Window']}, help_rows([
        (53, '[Level]', ["The character's level."], 160),    # the status window's EXP label ends at y 52
        (62, '[HP]', ["At 0 the character can't act (KO)."]),
        (72, '[ATK]', ['Strength plus equipment ATK:', 'the force of physical attacks.']),
        (92, '[DEF]', ['Endurance plus equipment DEF:', 'guards against blows and attacks.']),
        (112, '[SPR]', ['Ki plus equipment spirit:', "guards against the foe's arts."]),
        (132, '[AP]', ['AP for one turn. Moving, attacking', 'and so on use it up. While any is', 'left, the character can act again.']),
        (162, '[EXP]', ['Gained by attacking or using items.', 'At MAX (100) the character levels up.']),
        (181, '[Weak]', ['How tough each part of the body is.'])]) + [
        {'box': [56, 191, 94, 199], 'lines': ['Tough'], 'align': 'r'},
        {'box': [200, 191, 240, 199], 'lines': ['Weak']}]))
# disc-swap prompts on the 陽 / 陰 art: 陽之盤 = Yang Disc, 陰之盤 = Yin Disc (the big 陽 / 陰 stays, as the logo)
for off, lines in ((0x72800, ['Please insert the', 'Yang Disc (DISC 1).']), (0x85800, ['Please wait a moment.']),
                   (0x98800, ['This is not the', 'Yang Disc (DISC 1).']), (0xab800, ['Please insert the', 'Yin Disc (DISC 2).']),
                   (0xbe800, ['Please wait a moment.']), (0xd1800, ['This is not the', 'Yin Disc (DISC 2).'])):
    screens.append({'tim': f'SYSTEM.ARC@{off:#x}', 'ja': 'disc swap', 'boxes': [
        {'box': [18, 92, 300, 135], 'lines': lines, 'size': 16, 'gap': 2, 'ink': [255, 0, 0], 'inpaint': 'red', 'shadow': True}]})
# chapter cards on portraits (SYSTEM.ARC, sweep 1477-1502), same order as the full-screen cards
for i, n in enumerate(range(1477, 1503)):
    screens.append({'tim': key(n), 'portrait': i})
# battle-start cards (SYSTEM.ARC, sweep 1530-1569) = NDS banner sets, matched by their Japanese
sets = [*range(1, 24), *range(25, 36), *range(39, 44), 57]
for n, k in zip(range(1530, 1570), sets):
    s = nds['banners']['sets'][str(k)]
    screens.append({'tim': key(n), 'ja': s['ja'], 'banner': {kk: s[kk] for kk in ('left', 'right') if kk in s}})
out = {'_': 'PS1 picture text (tools/bgtext.py). cards, poems, card_style: copied from the NDS repo script/bgtext.json '
            '(D14); screens: one per TIM, "DIR/FILE.ARC@offset" in the original file',
       'card_style': nds['card_style'], 'banner_right': nds['banners']['right'], 'cards': nds['cards'][:26], 'poems': nds['poems'], 'screens': screens}
open('script/bgtext.json', 'w', encoding='utf-8').write(json.dumps(out, ensure_ascii=False, indent=1) + '\n')
print(len(screens))
