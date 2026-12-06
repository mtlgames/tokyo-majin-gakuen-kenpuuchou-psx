"""Typeset English guide pages over original scans using reviewable JSON layouts.

Coordinates and font sizes use a 900-pixel-wide reference page. Output retains
the source dimensions. Only declared rectangles are changed; overflow fails.
"""
from pathlib import Path
import argparse
import json
import re
import hashlib
from PIL import Image, ImageDraw, ImageFont, ImageStat, ImageOps

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / 'work/ref'
LAYOUT = BASE / 'guide-layout'
OUT = BASE / 'perfect-guide-hires-en'
FONTS = {'regular': 'LiberationSansNarrow-Regular.ttf',
         'bold': 'LiberationSansNarrow-Bold.ttf', 'display': 'Anton-Regular.ttf',
         'serif': 'texgyrepagella-bold.otf'}

def clean(text):
    text = text.replace('**', '').replace('`', '')
    text = re.sub(r'(?<!\\)\*([^*\n]+)\*', r'\1', text)
    text = text.replace('\\*', '*')
    text = re.sub(r'\(([^()]*)\)', lambda m: '' if re.search(r'[\u3000-\u9fff]', m[1]) else m[0], text)
    text = re.sub(r'（[^）]*）', '', text)
    return text.strip()

def sections(stem):
    source = (BASE / 'perfect-guide-en' / (stem + '.md')).read_text(encoding='utf-8')
    found = re.split(r'^## (.+)\n', source, flags=re.M)
    return {found[i]: found[i+1].strip() for i in range(1, len(found), 2)}

def resolve(block, stem):
    if 'text' in block:
        return block['text']
    values = sections(stem)
    key = block['section']
    matches = [v for k, v in values.items() if k == key]
    if not matches:
        raise ValueError(f'{stem}: missing section {key}')
    text = matches[0]
    if block.get('prose', False):
        text = re.sub(r'\[Screen:.*?\](?:\n|$)', '', text, flags=re.S)
        text = re.sub(r'^\*?(?:Caption:|Page number:).*$', '', text, flags=re.M)
    if block.get('heading'):
        text = key + '\n\n' + text
    return text

def rows_of(text):
    return [[clean(c) for c in line.strip().strip('|').split('|')]
            for line in text.splitlines() if line.startswith('|')
            and not re.match(r'^\|[\s:|\-]+\|?$', line)]

def font(name, size):
    return ImageFont.truetype(str(ROOT / 'font' / FONTS[name]), max(1, round(size)))

def wrap(text, face, width):
    result = []
    for paragraph in text.splitlines():
        if not paragraph.strip():
            result.append('')
            continue
        line = ''
        for word in paragraph.split():
            candidate = (line + ' ' + word).strip()
            if face.getlength(candidate) <= width:
                line = candidate
            else:
                if line:
                    result.append(line)
                if face.getlength(word) > width:
                    # Long words are split only at the actual drawing width.
                    part = ''
                    for letter in word:
                        if part and face.getlength(part + letter) > width:
                            result.append(part + '-')
                            part = letter
                        else:
                            part += letter
                    line = part
                else:
                    line = word
        result.append(line)
    return result

def draw_text(im, text, box, spec, scale, audit):
    x, y, w, h = box
    pad = round(spec.get('pad', 4) * scale)
    spacing = spec.get('leading', 1.22)
    maximum = spec.get('size', 17)
    minimum = spec.get('min_size', 11)
    for tenth in range(round(maximum*10), round(minimum*10)-1, -1):
        size = tenth/10
        face = font(spec.get('font', 'regular'), size * scale)
        if spec.get('nowrap'):
            lines = clean(text).splitlines()
            if any(face.getlength(line)>w-2*pad for line in lines):
                continue
        else:
            lines = wrap(clean(text), face, w-2*pad)
        step = round(size * scale * spacing)
        if len(lines)*step <= h-2*pad:
            break
    else:
        raise ValueError(f'Text overflow: {text[:90]!r} in {spec["box"]}')
    d = ImageDraw.Draw(im)
    ypos = y+pad
    if spec.get('valign') == 'center':
        ypos = y + (h-len(lines)*step)//2
    for line in lines:
        xpos = x+pad
        if spec.get('align') == 'center':
            xpos = x+(w-face.getlength(line))/2
        d.text((xpos, ypos), line, font=face, fill=spec.get('color', '#202020'), anchor='lt')
        ypos += step
    audit.append({'text': clean(text), 'box':spec['box'], 'size':size})

def draw_table(im, text, box, spec, scale, audit):
    rows = spec.get('rows') or rows_of(text)
    if 'columns' in spec:
        rows = [[row[i] if i < len(row) else '' for i in spec['columns']] for row in rows]
    if spec.get('headers'):
        rows[0] = spec['headers']
    x, y, w, h = box
    widths = spec.get('widths', [1]*len(rows[0]))
    widths = [w*value/sum(widths) for value in widths]
    weights = spec.get('row_weights', [1]*len(rows))
    if len(weights) != len(rows) or any(v <= 0 for v in weights):
        raise ValueError('row_weights must have one positive value per row')
    row_heights = [h*value/sum(weights) for value in weights]
    d = ImageDraw.Draw(im)
    consumed = 0
    for ri, row in enumerate(rows):
        yy = round(y+consumed)
        rowh = row_heights[ri]
        consumed += rowh
        xx = x
        if ri == 0:
            d.rectangle((x,yy,x+w-1,round(yy+rowh)), fill=spec.get('header_fill','#25251e'))
        elif ri % 2 == 0:
            d.rectangle((x,yy,x+w-1,round(yy+rowh)), fill=spec.get('stripe','#f2eddf'))
        for ci, width in enumerate(widths):
            cell = dict(spec, size=spec.get('size',14), min_size=spec.get('min_size',9),
                        pad=2, valign='center', leading=1.08,
                        font='bold' if ri == 0 else 'regular',
                        color='#ffffff' if ri == 0 else '#191919')
            cell['align'] = 'left' if ci == 0 else 'center'
            draw_text(im, row[ci] if ci < len(row) else '',
                      (round(xx), yy, round(width), round(rowh)),cell,scale,audit)
            xx += width
        d.line((x,round(yy+rowh),x+w,round(yy+rowh)),fill='#a49d8d',width=max(1,round(scale*.45)))

def render(layout_path):
    layout = json.loads(layout_path.read_text(encoding='utf-8'))
    stem = layout.get('stem', layout_path.stem)
    source = BASE / 'perfect-guide-hires' / (stem + '.jpg')
    original = Image.open(source).convert('RGB')
    im = original.copy()
    scale = im.width/900
    audit = []
    mask = Image.new('1', im.size)
    md = ImageDraw.Draw(mask)
    for spec in layout['blocks']:
        box = tuple(round(v*scale) for v in spec['box'])
        x,y,w,h = box
        if x < 0 or y < 0 or x+w > im.width or y+h > im.height:
            raise ValueError(f'{stem}: out of bounds {spec["box"]}')
        fill = spec.get('fill','#fbfaf4')
        if isinstance(fill, list):
            sample = tuple(round(v*scale) for v in fill)
            fill = tuple(round(v) for v in ImageStat.Stat(original.crop(sample)).median)
        patch = Image.new('RGB',(w,h),fill)
        if spec.get('clear_polygon'):
            patch = original.crop((x,y,x+w,y+h))
            polygon = [(round(xx*scale),round(yy*scale)) for xx,yy in spec['clear_polygon']]
            ImageDraw.Draw(patch).polygon(polygon,fill=fill)
        local = (0,0,w,h)
        text = resolve(spec,stem) if spec.get('kind') not in ('erase','image') else ''
        if spec.get('kind') == 'image':
            sx,sy,sw,sh = [round(v*scale) for v in spec['source_box']]
            fragment = original.crop((sx,sy,sx+sw,sy+sh))
            fragment = ImageOps.contain(fragment,(w,h),Image.Resampling.LANCZOS)
            patch.paste(fragment,((w-fragment.width)//2,(h-fragment.height)//2))
            audit.append({'text':spec.get('label','source glyph'),'box':spec['box'],'source_box':spec['source_box']})
        elif spec.get('kind') == 'table':
            draw_table(patch,text,local,spec,scale,audit)
        elif spec.get('kind') != 'erase':
            if spec.get('angle'):
                sh = round((spec.get('size',17)*spec.get('leading',1.22)*len(text.splitlines())+10)*scale)
                lettering = Image.new('RGBA',(w,sh))
                draw_text(lettering,text,(0,0,w,sh),spec,scale,audit)
                lettering = lettering.rotate(spec['angle'],expand=True,resample=Image.Resampling.BICUBIC)
                lettering = ImageOps.contain(lettering,(w,h),Image.Resampling.LANCZOS)
                patch.paste(lettering,((w-lettering.width)//2,(h-lettering.height)//2),lettering)
            elif spec.get('rotate'):
                patch = Image.new('RGB',(h,w),fill)
                draw_text(patch,text,(0,0,h,w),spec,scale,audit)
                patch = patch.rotate(spec['rotate'], expand=True)
            else:
                draw_text(patch,text,local,spec,scale,audit)
        im.paste(patch,(x,y))
        md.rectangle((x,y,x+w-1,y+h-1),fill=1)
    OUT.mkdir(parents=True,exist_ok=True)
    out = OUT/(stem+'.png')
    im.save(out,compress_level=6)
    # The compositing operation itself is restricted to the declared mask.
    from PIL import ImageChops
    diff = ImageChops.difference(original,im)
    outside = Image.composite(Image.new('RGB',im.size),diff,mask)
    if outside.getbbox():
        raise AssertionError(f'{stem}: pixels changed outside declared rectangles')
    report = {'source':str(source),'dimensions':im.size,'layout':str(layout_path),
              'outside_rectangles_changed':False,'blocks':len(layout['blocks']),
              'layout_sha256':hashlib.sha256(layout_path.read_bytes()).hexdigest(),
              'renderer_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
              'source_sha256':hashlib.sha256(source.read_bytes()).hexdigest(),
              'translation_sha256':hashlib.sha256((BASE/'perfect-guide-en'/(stem+'.md')).read_bytes()).hexdigest(),
              'text':audit,'status':'rendered; visual review pending'}
    (OUT/(stem+'.audit.json')).write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
    preview = im.copy()
    preview.thumbnail((900,1500))
    dest = LAYOUT/'rendered'
    dest.mkdir(parents=True,exist_ok=True)
    preview.save(dest/(stem+'.png'))
    print(f'{stem}: {len(layout["blocks"])} blocks, {im.width}x{im.height}, fits; outside pixels unchanged')

def main():
    p = argparse.ArgumentParser()
    p.add_argument('layouts',nargs='*')
    a = p.parse_args()
    paths = [Path(x) for x in a.layouts] if a.layouts else sorted((LAYOUT/'pages').glob('*.json'))
    errors=[]
    for path in paths:
        try:
            render(path)
        except Exception as exc:
            errors.append(f'{path.name}: {exc}')
    for err in errors:
        print('ERROR',err)
    if errors:
        raise SystemExit(1)

if __name__ == '__main__':
    main()
