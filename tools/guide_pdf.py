"""Build a searchable, lossless PDF of the 99 English Perfect Guide scans.

Requires Pillow and PyMuPDF (also finds a local install in work/guide-pdf-deps).
The invisible text layer replays the existing typesetting layouts, including
table cells, rotated headings and slanted labels. No OCR or image edits.
"""
from pathlib import Path
import argparse
import hashlib
import json
import math
import re
import struct
import sys
import unicodedata

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'work/guide-pdf-deps'))
import pymupdf as pdf
from PIL import Image
import guide_typeset as typeset
import guide_characters as characters

IMAGES = ROOT / 'work/ref/perfect-guide-hires-en'
LAYOUTS = ROOT / 'work/ref/guide-layout/pages'
DEFAULT = ROOT / 'docs/perfect-guide-en.pdf'


def load_layout(stem):
    path = LAYOUTS / (stem + '.json')
    if path.exists():
        return json.loads(path.read_text(encoding='utf-8'))
    return characters.layout(typeset.BASE/'perfect-guide-hires'/(stem+'.jpg')).data


def fitted_lines(text, box, spec, scale):
    """Replay the raster renderer's exact wrapping and integer-pixel placement."""
    x, y, w, h = box
    pad = round(spec.get('pad', 4)*scale)
    for tenth in range(round(spec.get('size',17)*10), round(spec.get('min_size',11)*10)-1, -1):
        size = tenth/10
        face = typeset.font(spec.get('font','regular'),size*scale)
        if spec.get('nowrap'):
            lines = typeset.clean(text).splitlines()
            if any(face.getlength(line)>w-2*pad for line in lines):
                continue
        else:
            lines = typeset.wrap(typeset.clean(text),face,w-2*pad)
        step = round(size*scale*spec.get('leading',1.22))
        if len(lines)*step <= h-2*pad:
            break
    else:
        raise ValueError(f'Unfittable PDF text: {text[:80]}')
    yy = y+pad
    if spec.get('valign') == 'center':
        yy = y+(h-len(lines)*step)//2
    result=[]
    for line in lines:
        xx=x+pad
        if spec.get('align') == 'center':
            xx=x+(w-face.getlength(line))/2
        if line.strip():
            baseline=yy-face.getbbox(line,anchor='ls')[1]
            result.append(dict(text=line,x=xx,y=baseline,size=face.size,
                               width=face.getlength(line),font=spec.get('font','regular')))
        yy+=step
    return result


def collect_lines(layout,stem,width):
    scale=width/900
    all_lines=[]
    for spec in layout['blocks']:
        x,y,w,h=[round(v*scale) for v in spec['box']]
        kind=spec.get('kind')
        if kind=='erase':
            continue
        if kind=='image':
            all_lines.append(dict(text=spec['label'],x=x,y=y+h*.82,size=h*.85,
                                  width=w,font='japan',angle=0))
            continue
        text=typeset.resolve(spec,stem)
        local=[]
        angle=spec.get('angle',spec.get('rotate',0))
        factor=1
        if kind=='table':
            def capture(im,cell,box,cell_spec,cell_scale,audit):
                local.extend(fitted_lines(cell,box,cell_spec,cell_scale))
            old=typeset.draw_text
            try:
                typeset.draw_text=capture
                typeset.draw_table(Image.new('RGB',(w,h)),text,(0,0,w,h),spec,scale,[])
            finally:
                typeset.draw_text=old
        elif spec.get('rotate'):
            local=fitted_lines(text,(0,0,h,w),spec,scale)
            for line in local:
                xx,yy=line['x'],line['y']
                if angle==90:
                    line['x'],line['y']=yy,h-xx
                elif angle==270:
                    line['x'],line['y']=w-yy,xx
                else:
                    raise ValueError(f'Unsupported right-angle rotation: {angle}')
        elif spec.get('angle'):
            sh=round((spec.get('size',17)*spec.get('leading',1.22)*len(text.splitlines())+10)*scale)
            local=fitted_lines(text,(0,0,w,sh),spec,scale)
            # PIL's expanded rotation dimensions, then the renderer's contain.
            rw,rh=Image.new('1',(w,sh)).rotate(angle,expand=True).size
            factor=min(w/rw,h/rh)
            tw,th=round(rw*factor),round(rh*factor)
            ox,oy=(w-tw)//2,(h-th)//2
            a=math.radians(angle)
            for line in local:
                xx,yy=line['x']-w/2,line['y']-sh/2
                line['x']=ox+(math.cos(a)*xx+math.sin(a)*yy+rw/2)*factor
                line['y']=oy+(-math.sin(a)*xx+math.cos(a)*yy+rh/2)*factor
                line['size']*=factor
                line['width']*=factor
        else:
            local=fitted_lines(text,(0,0,w,h),spec,scale)
        for line in local:
            line['x']+=x
            line['y']+=y
            line['angle']=angle
        all_lines.extend(local)
    if stem=='Page_006_2':
        # The original element-key kanji are intentionally preserved in the PNG.
        glyphs=['氷','石','麻','眠','乱','魅','暗','呪','吸','羅','金','孔','祝','回','状']
        for i,glyph in enumerate(glyphs):
            all_lines.append(dict(text=glyph,x=[44,117,189][i%3]*scale,
                                  y=(753+(i//3)*27)*scale,size=17*scale,
                                  width=17*scale,font='japan',angle=0))
    return all_lines


def normalized(text):
    return re.sub(r'\s+','',unicodedata.normalize('NFKC',text)).replace('\u00ad','')


def insert_lossless_png(doc,page,path):
    """Reuse PNG's filtered IDAT stream, avoiding much larger raw-RGB deflate."""
    raw=path.read_bytes()
    assert raw[:8]==b'\x89PNG\r\n\x1a\n'
    width,height,depth,color,compression,filtering,interlace=struct.unpack('>IIBBBBB',raw[16:29])
    assert (depth,color,compression,filtering,interlace)==(8,2,0,0,0)
    offset=8
    chunks=[]
    while offset<len(raw):
        size=struct.unpack('>I',raw[offset:offset+4])[0]
        if raw[offset+4:offset+8]==b'IDAT':
            chunks.append(raw[offset+8:offset+8+size])
        offset+=size+12
    xref=page.insert_image(page.rect,stream=raw)
    doc.update_stream(xref,b''.join(chunks),compress=False)
    doc.xref_set_key(xref,'Filter','/FlateDecode')
    doc.xref_set_key(xref,'DecodeParms',f'<</Predictor 15 /Colors 3 /BitsPerComponent 8 /Columns {width}>>')


def exact_unicode_maps(doc,manifest,font_objects):
    """Map glyph IDs to the actual input characters, not duplicate font aliases.

    These fonts alias '-' to soft hyphen, ';' to Greek question mark, etc.
    MuPDF's reverse cmap may choose those aliases, breaking ordinary PDF search.
    Explicit ToUnicode maps preserve the literal English characters instead.
    """
    used={key:set() for key in typeset.FONTS}
    for entry in manifest:
        for line in entry['lines']:
            if line['font'] in used:
                used[line['font']].update(line['text'])
    seen=set()
    for page in doc:
        for xref,ext,kind,name,key,*rest in page.get_fonts(full=True):
            if xref in seen or key not in used:
                continue
            seen.add(xref)
            glyphs={}
            for ch in sorted(used[key],key=ord,reverse=True):
                gid=font_objects[key].has_glyph(ord(ch))
                if not gid:
                    raise ValueError(f'Unsupported PDF glyph {ch!r} in {key}')
                glyphs[gid]=ch
            lines=['/CIDInit /ProcSet findresource begin','12 dict begin','begincmap',
                   '/CIDSystemInfo <</Registry(Adobe)/Ordering(UCS)/Supplement 0>> def',
                   '/CMapName /Guide-Exact-Unicode def','/CMapType 2 def',
                   '1 begincodespacerange','<0000> <FFFF>','endcodespacerange']
            pairs=sorted(glyphs.items())
            for start in range(0,len(pairs),100):
                group=pairs[start:start+100]
                lines.append(f'{len(group)} beginbfchar')
                lines.extend(f'<{gid:04x}> <{ch.encode("utf-16-be").hex()}>' for gid,ch in group)
                lines.append('endbfchar')
            lines.extend(['endcmap','CMapName currentdict /CMap defineresource pop','end','end'])
            ref=int(doc.xref_get_key(xref,'ToUnicode')[1].split()[0])
            doc.update_stream(ref,'\n'.join(lines).encode('ascii'))


def validate(path,manifest):
    doc=pdf.open(path)
    assert len(doc)==len(manifest)==99, 'Expected all 99 pages'
    failures=[]
    probes=[]
    count=0
    for page,entry in zip(doc,manifest):
        extracted=page.get_text(sort=False)
        norm=normalized(extracted)
        for line in entry['lines']:
            count+=1
            if normalized(line['text']) not in norm:
                failures.append((entry['stem'],line['text']))
        # Check find/search returns actual selection rectangles on every page.
        candidates=[line['text'] for line in entry['lines']
                    if len(line['text'])>8 and not line.get('angle')]
        query=max(candidates,key=len) if candidates else entry['lines'][0]['text']
        hits=page.search_for(query)
        if not hits:
            failures.append((entry['stem'],'search failed: '+query))
        probes.append({'page':page.number+1,'label':page.get_label(),'query':query,'hits':len(hits)})
        images=page.get_images(full=True)
        if len(images)!=1 or tuple(images[0][2:4])!=tuple(entry['dimensions']):
            failures.append((entry['stem'],'image resolution changed'))
    report={'pages':len(doc),'text_lines_checked':count,'search_probes':probes,
            'failures':failures,'pdf_sha256':hashlib.sha256(path.read_bytes()).hexdigest(),
            'bytes':path.stat().st_size}
    dest=ROOT/'work/qa/guide-pdf'
    dest.mkdir(parents=True,exist_ok=True)
    (dest/'validation.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
    for n in [0,3,8,14,47,88,98]:
        page=doc[n]
        page.get_pixmap(matrix=pdf.Matrix(900/page.rect.width,900/page.rect.width)).save(str(dest/f'page-{n+1:03d}.png'))
    doc.close()
    if failures:
        raise ValueError(f'{len(failures)} PDF validation failures; first: {failures[:8]}')
    print(f'Validated {len(manifest)} pages, {count} text lines, 99 search probes and full-resolution images.',flush=True)


def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--out',type=Path,default=DEFAULT)
    ap.add_argument('--validate-only',action='store_true')
    args=ap.parse_args()
    manifest=[]
    doc=pdf.open()
    font_objects={key:pdf.Font(fontfile=str(ROOT/'font'/value)) for key,value in typeset.FONTS.items()}
    font_objects['japan']=pdf.Font('japan')
    source_paths=sorted((typeset.BASE/'perfect-guide-hires').glob('*.jpg'))
    assert len(source_paths)==99
    toc=[]
    for index,original in enumerate(source_paths):
        stem=original.stem
        image_path=IMAGES/(stem+'.png')
        with Image.open(image_path) as im:
            width,height=im.size
        layout=load_layout(stem)
        audit=json.loads((IMAGES/(stem+'.audit.json')).read_text(encoding='utf-8'))
        assert audit['renderer_sha256']==hashlib.sha256(Path(typeset.__file__).read_bytes()).hexdigest()
        assert audit['source_sha256']==hashlib.sha256(original.read_bytes()).hexdigest()
        translation=typeset.BASE/'perfect-guide-en'/(stem+'.md')
        assert audit['translation_sha256']==hashlib.sha256(translation.read_bytes()).hexdigest()
        lp=LAYOUTS/(stem+'.json')
        layout_bytes=lp.read_bytes() if lp.exists() else characters.Layout(stem,layout['blocks']).read_bytes()
        assert audit['layout_sha256']==hashlib.sha256(layout_bytes).hexdigest(), f'Stale image layout: {stem}'
        lines=collect_lines(layout,stem,width)
        manifest.append({'stem':stem,'dimensions':[width,height],'lines':lines})
        if args.validate_only:
            continue
        k=842/height
        page=doc.new_page(width=width*k,height=842)
        insert_lossless_png(doc,page,image_path)
        used={line['font'] for line in lines}
        for key in used:
            if key=='japan':
                page.insert_font(fontname='japan')
            else:
                page.insert_font(fontname=key,fontfile=str(ROOT/'font'/typeset.FONTS[key]))
        shape=page.new_shape()
        for line in lines:
            text=line['text']
            point=pdf.Point(line['x']*k,line['y']*k)
            size=line['size']*k
            natural=font_objects[line['font']].text_length(text,fontsize=size)
            stretch=line['width']*k/natural if natural else 1
            matrix=pdf.Matrix(stretch,1)*pdf.Matrix(line.get('angle',0))
            shape.insert_text(point,text,fontsize=size,fontname=line['font'],
                              render_mode=3,morph=(point,matrix))
        shape.commit()
        md=(typeset.BASE/'perfect-guide-en'/(stem+'.md')).read_text(encoding='utf-8')
        title=md.splitlines()[0].lstrip('# ').strip()
        toc.append([1,title,index+1])
        if (index+1)%10==0:
            print(f'Added {index+1}/99 pages',flush=True)
    if not args.validate_only:
        exact_unicode_maps(doc,manifest,font_objects)
        doc.set_metadata({'title':'Tokyo Majin Gakuen Kenpuuchou — Perfect Guide (English)',
                          'subject':'English guide scans with aligned searchable text',
                          'creator':'guide_pdf.py / PyMuPDF',
                          'keywords':'Tokyo Majin Gakuen, Kenpuuchou, Perfect Guide, English'})
        doc.set_toc(toc)
        doc.set_page_labels([{'startpage':0,'prefix':'Cover'},
                             {'startpage':1,'prefix':'Inside cover'},
                             {'startpage':2,'style':'D','firstpagenum':1}])
        args.out.parent.mkdir(parents=True,exist_ok=True)
        print('Saving PDF...',flush=True)
        doc.save(args.out,garbage=3,deflate=True,deflate_fonts=True,use_objstms=1)
    doc.close()
    validate(args.out,manifest)
    print(f'{args.out} ({args.out.stat().st_size/2**20:.1f} MiB)',flush=True)


if __name__=='__main__':
    main()
