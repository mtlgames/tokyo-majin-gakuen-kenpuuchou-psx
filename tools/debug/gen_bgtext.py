"""One-off: script/bgtext.json for the PS1 from the sweep index and the NDS repo's bgtext.json (D14)."""
import json
import math
import sys
sys.path.insert(0, 'tools')
import bgtext  # noqa: E402
rows ={int(r.split('\t')[0]): r.split('\t') for r in open('work/gfx/sweep/index.tsv', encoding='utf8').read().splitlines()}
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
# D19: the 東京魔人學園剣風帖 seal (warning, disc swap) as the English title in four rows
seal = {'lines': ['TOKYO', 'MAJIN', 'GAKUEN', 'KENPUUCHOU'], 'font': anton, 'ink': [246, 238, 238], 'gap': 1}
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
        {'box': [162, 60, 181, 84], 'lines': ['...'], 'font': narrow_reg, 'size': 11, 'ink': [40, 40, 40]},
        dict(seal, box=[20, 156, 90, 223], size=14, inpaint='bright')]}]
# D19 title logo in English: the title screen's red line over the medallion, and the same line on the photo panels
title = 'Tokyo Majin Gakuen Kenpuuchou'
screens.append({'tim': 'SYSTEM.ARC@0x147800', 'ja': '東京魔人學園劍風帖 (title screen)', 'boxes': [
    # drawn additively over the medallion: no dark outline possible, so a heavy face
    {'box': [12, 128, 308, 151], 'lines': [title.upper()], 'font': anton, 'size': 20, 'ink': [255, 0, 0]}]})
kanji = {'font': anton, 'ink': [189, 189, 189], 'gap': 26}       # 劍風帖 plaques: grey letters, one syllable a row
screens += [
    {'tim': 'SYSTEM.ARC@0x13800', 'ja': '魔 學 人 園 corners, 劍風帖 plaque', 'boxes': [
        {'box': [4, 10, 122, 80], 'lines': ['MAJIN'], 'size': 28, 'ink': [255, 0, 0], 'inpaint': 'reddish', 'shadow': True},
        {'box': [198, 10, 316, 80], 'lines': ['GAKUEN'], 'size': 28, 'ink': [255, 0, 0], 'inpaint': 'reddish', 'shadow': True},
        {'box': [4, 176, 96, 232], 'lines': [], 'inpaint': 'reddish'}, {'box': [236, 166, 316, 234], 'lines': [], 'inpaint': 'reddish'},
        dict(kanji, box=[134, 27, 194, 209], lines=['KEN', 'PUU', 'CHOU'], size=24, inpaint='light')]},
    {'tim': 'SYSTEM.ARC@0x15e000', 'ja': '劍風帖 plaque', 'boxes': [
        dict(kanji, box=[26, 30, 71, 164], lines=['KEN', 'PUU', 'CHOU'], size=18, gap=22, inpaint='bright')]}]
for off, x in ((0x123000, 0), (0x12d000, -96)):     # two photo panels side by side share one 192 px strip
    screens.append({'tim': f'SYSTEM.ARC@{off:#x}', 'ja': '東京魔人學園劍風帖 strip across two photo panels', 'boxes': [
        {'box': [0, 177, 95, 193], 'text_box': [x + 2, 177, x + 189, 193], 'lines': [title], 'size': 12,
         'ink': [255, 0, 0], 'inpaint': 'red', 'shadow': True}]})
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
# page 2: the attribute and type icons sit after 1-2 kanji each; English names don't fit there, so the icons are
# copied into a 5-column grid beside their names (as the NDS help page). Icon rects 9 x 12 in the original.
icons = [(76, 143), (97, 143), (123, 143), (142, 143), (162, 143), (182, 143), (201, 143), (222, 143),
         (85, 156), (112, 156), (140, 156), (167, 156), (194, 156), (222, 156),
         (29, 168), (56, 168), (84, 168), (112, 168), (140, 168), (167, 168), (194, 168), (222, 168),
         (45, 191), (98, 191), (213, 191)]
attrs = ['Fire', 'Water', 'Freeze', 'Thunder', 'Light', 'Dark', 'Ki', 'Poison', 'Petrify', 'Paralyze', 'Sleep',
         'Confuse', 'Charm', 'Blind', 'Curse', 'Drain', 'Rasetsu', 'Kongou', 'Kujaku', 'Blessing', 'Heal', 'Uncurse']
width = bgtext._font(narrow_reg, 11).getlength
col_w = [max(round(width(a)) for a in attrs[c::5]) + 11 for c in range(5)]     # name, 2 px, icon 9 (own margin)
col_x = [12 + sum(col_w[:c]) for c in range(5)]
assert col_x[4] + col_w[4] <= 235, col_w
slots = [(col_x[i % 5], 140 + 9 * (i // 5)) for i in range(len(attrs))] + [(12, 185), (100, 185), (12, 194)]
names = attrs + ['Unblockable', 'Knockback', 'Foresight']
order = list(range(22)) + [22, 24, 23]    # types: 防御不可, 見切り on one row, 吹き飛ばし + its note below
page2 = help_page(0x99f000, '技ウインドウ: 技番号 攻撃力 行動力 射程 属性 種別 攻撃箇所; 属性アイコン 22, 種別アイコン 3',
    {'box': [8, 7, 96, 35], 'lines': ['Skill', 'Window']}, help_rows([
        (49, '[No.]', ["The skill's number (1 to 12)."]),
        (59, '[ATK]', ['Its power (healing skills: HP healed).']),
        (67, '[AP]', ['AP needed to use the skill.']),
        (75, '[Range]', ['3-5 means 3 to 5 squares away.']),
        (85, '[Attrib.]', ["The skill's attribute."]),
        (97, '[Type]', ["The skill's type."]),
        (109, '[Target]', ["Which part of the foe's body", 'the skill attacks.'])], x_label=44, x_text=88) + [
        {'box': [12, 133, 231, 201], 'lines': []},     # inside the panel's white frame
        {'box': [12, 133, 140, 140], 'lines': ['[Attribute icons]']},
        {'box': [100, 176, 231, 184], 'lines': ['[Type icons]']},
        {'box': [12 + round(width('Knockback')) + 14, 194, 231, 201], 'lines': ['(the number: how far it knocks)']}] + [
        {'box': [x, y, x + round(width(names[k])), y + 8], 'lines': [names[k]]} for k, (x, y) in zip(order, slots)])
dx = {k: x + 2 + round(width(names[k])) for k, (x, y) in zip(order, slots)}
page2['erase'] = [[x, y, x + 8, y + 10] for x, y in icons] + [[13, 134, 56, 167]]    # icons, warning sign
page2['copies'] = [[icons[k][0], icons[k][1] + 1, 9, 10, dx[k], y - 1] for k, (x, y) in zip(order, slots)]  # ink rows only: rows are 9 apart
screens.append(page2)


def block(x0, x1, rows):
    """rows: (top y, [lines]) at line pitch 10, one box each, x0..x1."""
    return [{'box': [x0, y, x1, y + 10 * len(lines) - 2], 'lines': lines} for y, lines in rows]


screens.append(help_page(0x9ad000, 'キャラクターの状態: 通常時 羅刹 金剛 孔雀 祝福 石化 呪詛 毒 麻痺 睡眠 混乱 魅了 暗闇',
    {'box': [8, 7, 96, 35], 'lines': ['Character', 'Status']},
    block(168, 205, [(8, ['[Normal]'])]) +
    block(48, 121, [(49, ['[Rasetsu]']), (59, ['ATK rises', 'for 3 turns.']),
                    (85, ['[Kongou]']), (95, ['DEF rises', 'for 3 turns.']),
                    (124, ['[Petrify]']), (134, ["Can't act for", 'a few turns.']),
                    (160, ['[Curse]']), (170, ['Changes form;', "can't attack, can", 'move, use items.'])]) +
    block(170, 250, [(49, ['[Kujaku]']), (59, ['SPR rises', 'for 3 turns.']),
                     (85, ['[Blessing]']), (95, ['Heals 1/4 max HP', 'a turn, for 3 turns.'])]) +
    block(131, 250, [(124, ['[Poison] HP -10 each turn.']), (135, ['[Paralyze] Unable to act.']),
                     (146, ["[Sleep] Can't act; wakes", 'when attacked.']), (167, ['[Confuse] Moves at random.']),
                     (179, ['[Charm] Goes to the caster.']), (190, ['[Blind] Accuracy halved.'])])))
screens.append(help_page(0x9bb000, '戦闘時のコントローラ操作: L1 L2 R1 R2 □ △ ○ × START 方向キー',
    {'box': [8, 7, 96, 35], 'lines': ['Battle', 'Controls']}, [
        {'box': [10, 54, 92, 71], 'lines': ['[L1] Select unit', '[L2] How to play']},
        {'box': [162, 54, 250, 71], 'lines': ['[R1] Select unit', '[R2] Fade obstacles']}] + [
        {'box': box, 'lines': lines, 'align': 'c'} for box, lines in (
            ([94, 63, 172, 90], ['[Square]', 'Check the map', '(while held)']),
            ([8, 83, 72, 100], ['[D-pad]', 'Move cursor']),
            ([196, 84, 252, 101], ['[Triangle]', 'Menu']),
            ([200, 109, 252, 126], ['[Circle]', 'Confirm']),
            ([200, 171, 252, 187], ['[Cross]', 'Cancel']),
            ([100, 173, 170, 189], ['[START]', 'End turn']))]))
# disc-swap prompts on the 陽 / 陰 art: 陽之盤 = Yang Disc, 陰之盤 = Yin Disc (the big 陽 / 陰 stays, as the logo)
for off, lines in ((0x72800, ['Please insert the', 'Yang Disc (DISC 1).']), (0x85800, ['Please wait a moment.']),
                   (0x98800, ['This is not the', 'Yang Disc (DISC 1).']), (0xab800, ['Please insert the', 'Yin Disc (DISC 2).']),
                   (0xbe800, ['Please wait a moment.']), (0xd1800, ['This is not the', 'Yin Disc (DISC 2).'])):
    screens.append({'tim': f'SYSTEM.ARC@{off:#x}', 'ja': 'disc swap', 'boxes': [
        {'box': [18, 92, 300, 135], 'lines': lines, 'size': 16, 'gap': 2, 'ink': [255, 0, 0], 'inpaint': 'red', 'shadow': True},
        dict(seal, box=[218, 146, 316, 236], size=17, inpaint='white', outline=True)]})
# chapter cards on portraits (SYSTEM.ARC, sweep 1477-1502), same order as the full-screen cards
for i, n in enumerate(range(1477, 1503)):
    screens.append({'tim': key(n), 'portrait': i})
# battle-start cards (SYSTEM.ARC, sweep 1530-1569) = NDS banner sets, matched by their Japanese
sets = [*range(1, 24), *range(25, 36), *range(39, 44), 57]
for n, k in zip(range(1530, 1570), sets):
    s = nds['banners']['sets'][str(k)]
    screens.append({'tim': key(n), 'ja': s['ja'], 'banner': {kk: s[kk] for kk in ('left', 'right') if kk in s}})
# ADV_SYS 750: a "text goes here" placeholder strip beside the AUTO label (likely never shown; cheap to cover)
screens.append({'tim': key(750), 'ja': 'もじがはいる', 'boxes': [
    {'box': [0, 16, 143, 31], 'lines': ['Text goes here'], 'font': narrow_reg, 'lh': 11, 'align': 'c',
     'text_box': [0, 19, 143, 31], 'fill': [255, 255, 255], 'ink': [222, 156, 139]}]})
# graduation blackboard (EX/S26_1, sweep 1116): chalk graffiti in a hand font; the 相合傘 umbrella and the crossed-out
# scribble stay as drawn
hand = 'PatrickHand-Regular.ttf'
white, yellow, red, blue = [230, 230, 230], [210, 205, 90], [220, 70, 60], [80, 120, 230]
screens.append({'tim': key(1116), 'ja': '卒業おめでとう 黒板の落書き', 'boxes': [
    dict(b, font=hand, inpaint='chalk') for b in (
        {'box': [63, 52, 282, 84], 'lines': ['Happy Graduation!'], 'size': 30, 'ink': white},
        {'box': [234, 36, 294, 54], 'lines': ['See ya ♥'], 'size': 15, 'ink': yellow},
        {'box': [275, 71, 297, 81], 'lines': ['perv'], 'size': 11, 'ink': [90, 200, 90]},
        {'box': [32, 90, 74, 113], 'lines': ['Later!'], 'size': 15, 'ink': yellow},
        {'box': [56, 94, 160, 122], 'lines': ['Bye-bye!'], 'size': 20, 'ink': red},
        {'box': [160, 82, 246, 111], 'lines': ['Sakurai-senpai ♥', 'take care'], 'size': 14, 'gap': -7, 'ink': yellow},
        {'box': [138, 108, 236, 126], 'lines': ['Class C forever!'], 'size': 17, 'ink': white},
        {'box': [164, 125, 252, 140], 'lines': ['Adios!'], 'size': 16, 'ink': red},
        {'box': [74, 121, 163, 140], 'lines': ['Love ya!'], 'size': 16, 'ink': blue},
        {'box': [252, 107, 312, 138], 'lines': ['Kyouichi', '♥ love'], 'size': 14, 'gap': -6, 'ink': blue})]})
# Eri Amano's business card (A1/S04_2, sweep 177), tilted ~29 degrees: print inpainted inside the card outline, each
# line drawn level in a text box centred where the Japanese line was, then turned; the card already had romaji
card = [[122, 17], [271, 120], [200, 199], [66, 99]]
screens.append({'tim': key(177), 'ja': 'ルポライター 天野絵莉 名刺', 'boxes': [
    dict(b, inpaint='dark', within=card, angle=-29.5, ink=[60, 45, 30]) for b in (
        {'box': [90, 30, 235, 175], 'text_box': [104, 52, 214, 70], 'lines': ['Freelance Reporter'], 'size': 13,
         'font': narrow_reg},
        {'box': [90, 30, 235, 175], 'text_box': [112, 88, 232, 110], 'lines': ['Eri Amano'], 'size': 22},
        {'box': [90, 30, 235, 175], 'text_box': [94, 114, 224, 130], 'lines': ['Office/Home: Shinjuku, Tokyo'],
         'size': 12, 'font': narrow_reg},
        {'box': [90, 30, 235, 175], 'text_box': [94, 131, 214, 147], 'lines': ['TEL/03-3235-○△×'], 'size': 12,
         'font': narrow_reg})]})
# the kidnapper's letter (OL/S18_A, sweep 1399): folded paper, brush lines ~19 degrees off level, a photo lying on
# it; the paper outline goes round the photo so lines run under it. Wording = the dialogue (S18_1-0894..0898).
paper = [[93, 32], [136, 24], [148, 24], [110, 76], [178, 123], [157, 150], [150, 205], [138, 214], [35, 170],
         [45, 103], [88, 79]]
screens.append({'tim': key(1399), 'ja': '果たし状 (醍醐雄矢、美里葵、桜井小蒔 以上四名で必ず来られたし)', 'boxes': [
    {'box': [28, 18, 182, 216], 'text_box': [66, 40, 186, 160], 'inpaint': 'dark', 'within': paper, 'angle': -19.3,
     'font': hand, 'size': 14, 'gap': -3, 'ink': [40, 40, 50], 'lines': [
         'Tonight, 25:00--', 'At the feet of Taishakuten,', 'under the execution ground,', 'we await.',
         'Yuuya Daigo, Tatsuma Hiyuu,', 'Aoi Misato, Komaki Sakurai:', 'these four, without fail.',
         'Do so, and the girl', 'will be safe--']}]})
# D20: legible signs in photos and the S10_1 compass (bgtext.photo: smooth fill, softened text). Left Japanese as
# illegible blur: 158-165, 266-269, 303-305, 1793-1795, 1866-1868, 1892, 1895-1896; the ソース焼そば banner in 1790-1792
# (cut off at the edge); the map's small 丁目 labels and the compass's tiny 玄武/白虎/青龍/朱雀 captions.


def disc(cx, cy, r):
    return [[round(cx + r * math.cos(a * math.pi / 8)), round(cy + r * math.sin(a * math.pi / 8))] for a in range(16)]


def compass(cx, cy, letter, ink, fill):     # kanji in a ringed disc (inner radius ~15) -> a compass letter
    return {'box': [cx - 14, cy - 14, cx + 14, cy + 14], 'within': disc(cx, cy, 14), 'fill': fill, 'lines': [letter],
            'size': 20, 'font': 'texgyrepagella-bold.otf', 'blur': 0, 'ink': ink}


noren = [170, 25, 25]
signs = {
    104: ('中華料理 (暖簾)', [
        {'box': [146, 84, 186, 113], 'inpaint': 'reddish', 'lines': ['CHINESE'], 'size': 14, 'ink': noren},
        {'box': [197, 84, 241, 113], 'inpaint': 'reddish', 'lines': ['FOOD'], 'size': 16, 'ink': noren}]),
    566: ('北 西 東 南 (四神の図)', [
        compass(157, 20, 'N', [250, 250, 250], [0, 0, 8]), compass(65, 110, 'W', [0, 0, 0], [248, 248, 248]),
        compass(251, 110, 'E', [250, 250, 250], [8, 16, 136]), compass(159, 203, 'S', [250, 250, 250], [200, 55, 8])]),
    1796: ('おみくじ', [
        {'box': [112, 64, 202, 89], 'inpaint': 'dark', 'lines': ['FORTUNES'], 'size': 17, 'ink': [45, 25, 15]}])}
for n in (213, 214):        # Sumida map, plain and spotlit
    signs[n] = ('墨田区', [{'box': [140, 102, 187, 117], 'inpaint': 'reddish', 'lines': ['SUMIDA'], 'size': 12,
                           'blur': 0.3, 'ink': [220, 40, 40]}])
for n in (1790, 1791, 1792):    # festival stalls: shaved-ice flags
    signs[n] = ('氷 (屋台の旗)', [
        {'box': [14, 55, 50, 89], 'inpaint': 'red', 'lines': ['ICE'], 'size': 22, 'ink': [225, 30, 30]},
        {'box': [57, 61, 79, 91], 'inpaint': 'red', 'lines': ['ICE'], 'size': 15, 'ink': [225, 30, 30]}])
for n in (1848, 1849, 1850):
    signs[n] = ('池袋駅', [{'box': [84, 62, 200, 88], 'inpaint': 'light', 'text_box': [80, 62, 204, 86],
                           'lines': ['IKEBUKURO STA.'], 'size': 17, 'ink': [215, 215, 210]}])
for n, (ja, boxes) in signs.items():
    screens.append({'tim': key(n), 'ja': ja, 'photo': boxes})
# Dr. Faust's letters (A1/S07_1, sweep 310/313/316): a ransom-note collage of the passage the dialogue reads out
# over each page, laid horizontally on regenerated paper (bgtext.ransom); patches and tiny-print grids where the
# Japanese has them (事件 -> INCIDENT, 君 -> YOU, ドア -> DOOR, 困難 -> HARDSHIP, 孤独 -> ALONE, 無力 -> POWERLESS)
screens += [
    {'tim': key(310), 'ja': 'Dr.ファウストの手紙 1 (S07_1-0432..0436)', 'ransom': [
        '{rep:INCIDENT} I have heard the {Y:rumors} about you since you {B:transferred}.',
        'The {r:crows} of {K:Shibuya}, the battle atop the {g:high} steel beams... It must have been {r:very} '
        '{G:hard} on you.',
        'And when a girl from your {b:class} was admitted to {G:Sakuragaoka} Hospital, {K:my heart} ached {p:as} '
        'well. {rep:YOU}',
        'You confronted even incidents that powerless people could do nothing about.',
        'I envy your {R:<Power>}.']},
    {'tim': key(313), 'ja': 'Dr.ファウストの手紙 2 (S07_1-0447..0449)', 'size': 14, 'lh': 22, 'ransom': [
        '{Y:Five} meters to the {G:right} of this {g:building}, you will find a {R:rusted} iron {r:door}. {rep:DOOR}',
        'Open that door and come in {b:through} {G:there}. Once you are {B:inside}, lock it from the inside.',
        'Well then, hoping we can meet as {W:soon} as possible--']},
    {'tim': key(316), 'ja': 'Dr.ファウストの手紙 3 (S07_1-0453..0456)', 'ransom': [
        'I {G:salute} the sense of {B:justice} and the courage that brought you this far. {b:Splendid}.',
        'That is how you have {g:overcome} and {K:fought} your way through every hardship until now, together with '
        'your friends. {rep:HARDSHIP}',
        'But all that time, you were only {r:borrowing} the help of others, getting by in your cozy little circle.',
        'People are always {W:alone}. And {R:alone}, people are always powerless. {repr:ALONE} {repr:POWERLESS}']}]
# school newspaper (N_SYS 1313-1357, D18): script/news/NN.json, a page = 3 TIMs stacked
for issue in range(1, 16):
    if (bgtext.NEWS / f'{issue:02}.json').exists():
        screens += bgtext.news(bgtext.news_blocks(issue), [key(1313 + 3 * (issue - 1) + k) for k in range(3)],
                               f'真神新聞 {issue}')
out = {'_': 'PS1 picture text (tools/bgtext.py). cards, poems, card_style: copied from the NDS repo script/bgtext.json '
            '(D14); screens: one per TIM, "DIR/FILE.ARC@offset" in the original file',
       'card_style': nds['card_style'], 'banner_right': nds['banners']['right'], 'cards': nds['cards'][:26], 'poems': nds['poems'], 'screens': screens}
open('script/bgtext.json', 'w', encoding='utf-8').write(json.dumps(out, ensure_ascii=False, indent=1) + '\n')
print(len(screens))
