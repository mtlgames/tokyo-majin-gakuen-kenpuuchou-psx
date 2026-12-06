"""Apply the shared character-page layout to guide pages 7–32.

English is read directly from the verified per-page translations. The original
colored attack/weakness/hit diagrams are retained, including their scan texture.
"""
from pathlib import Path
import json
import re
import argparse
from PIL import Image
from guide_typeset import BASE, clean, sections, rows_of, render

ELEMENTS = {'PSN':'Poison','PAR':'Paralyze','BLD':'Blind','CHM':'Charm',
            'CNF':'Confuse','PET':'Petrify','CRS':'Curse','SLP':'Sleep',
            'RAS':'Rasetsu','KON':'Adamant','BLS':'Blessing','KUJ':'Peacock'}

def elements(text):
    text = re.sub(r'\b(?:'+ '|'.join(ELEMENTS) +r')\b',lambda m:ELEMENTS[m[0]],text)
    return re.sub(r'\s*/\s*', ' / ', text)

class Layout:
    def __init__(self, stem, blocks):
        self.stem = stem
        self.name = stem
        self.data = {'stem':stem, 'blocks':blocks}
    def read_text(self, **kw):
        return json.dumps(self.data, ensure_ascii=False)
    def read_bytes(self):
        return self.read_text().encode('utf-8')
    def __str__(self):
        return f'tools/guide_characters.py:{self.stem}'

def layout(path):
    stem=path.stem
    number=int(stem.split('_')[1])
    text=(BASE/'perfect-guide-en'/(stem+'.md')).read_text(encoding='utf-8')
    sec=sections(stem)
    im=Image.open(path)
    h=round(im.height*900/im.width)
    small=im.resize((900,h)).convert('L')
    px=small.load()
    dark=lambda y: sum(px[x,y]<90 for x in range(25,875))
    peak=max(range(780,820),key=dark)
    top=peak
    while dark(top-1)>400:
        top-=1
    bottom=max(y for y in range(1200,min(1290,h)) if dark(y)>650)
    yy=peak
    left=next(x for x in range(25,80) if px[x,yy]<90)
    right=max(x for x in range(810,880) if px[x,yy]<90)
    split=round(left+(right-left)*.59)
    sy=h/1348
    blocks=[]
    def add(box,txt,**kw):
        blocks.append(dict(box=box,text=txt,**kw))
    name=re.search(r'^# p\.\d+ — (.+)',text)[1]
    header=sec.get('Profile',sec.get('Header',text.split('## ')[0]))
    meta=[clean(line).lstrip('- ') for line in header.splitlines()
          if 'Born' in line or 'School:' in line]
    meta=' | '.join(meta).replace('School: ','').replace(' | Born','\nBorn')
    meta=meta.replace('Magami Academy High School, Shinjuku Ward','Magami Academy, Shinjuku Ward')
    meta=meta.replace('blood type ','Type ')
    add([left+10,round(69*sy),split-left-18,round(92*sy)],name,
        font='display',size=43,min_size=28,fill='#242419',color='#fffce9',valign='center')
    add([left+10,round(168*sy),split-left-11,round(30*sy)],meta,
        size=14,min_size=11,leading=1.02,pad=1,fill='#ec3930',font='bold',valign='center')
    add([split+9,round(76*sy),right-split-20,round(30*sy)],name,
        font='serif',size=18,min_size=14,fill='#fffdf0',align='center',valign='center',pad=1)
    skip=('Profile','Header','Attack Zone','Range (','Weak Points','Stats','Techniques','Combo','Footer')
    title=next(key for key in sec if not key.startswith(skip))
    body=sec[title]
    # This paragraph explains literal kanji choices, so preserve the semantics
    # with their English readings; the project Latin fonts do not contain kanji.
    if number==7:
        title='The Transfer Student with the Dragon Within'
        body=('The hero is your alter ego. You may change his name, birthday and blood type. '
              'These stats use the default name and birthplace, January 1, and Type A.\n\n'
              'Name kanji meaning fire, water, ice, thunder, light, darkness, ki, poison, stone, '
              'numb, sleep, confusion, charm, dark, curse or absorb grant the matching + element '
              '(ice gives Freeze; numb gives Paralyze). Even with several such kanji, only one '
              '+ element is gained.\n\nA northern birthplace gives Freeze; a southern one, Fire; '
              'other regions give Water or Thunder. Birthplace, birthday and blood type also '
              'affect weak points. There are eight patterns.')
    add([left+9,round(207*sy),split-left-11,round(370*sy)],'',
        kind='erase',fill='#fff2d5')
    add([left+10,round(212*sy),split-left-12,round(50*sy)],title,
        font='bold',size=23,min_size=16,fill='#fff2d5',color='#b52e25',pad=2)
    add([left+10,round(263*sy),split-left-12,round(312*sy)],body,
        font='regular',size=19,min_size=13.5,fill='#fff2d5',pad=3,leading=1.2)
    if number==7:
        # The kanji themselves are gameplay data. Reuse the source glyphs,
        # preserving their exact forms without substituting a system font.
        blocks.pop()
        add([left+10,263,split-left-12,118],
            'Your alter ego. Name, birthday and blood type are yours to choose. '
            'These stats use the default name and birthplace, January 1, Type A.\n\n'
            'A name kanji below grants its + element. Even with several, only one is gained:',
            size=18,min_size=15,fill='#fff2d5',pad=3)
        glyphs=[('火','Fire',438,366),('水','Water',473,366),
                ('氷','Freeze',69,390),('雷','Thunder',103,390),
                ('光','Light',137,390),('闇','Darkness',171,390),
                ('気','Ki',205,390),('毒','Poison',239,390),
                ('石','Petrify',273,390),('痺','Paralyze',307,390),
                ('眠','Sleep',341,390),('乱','Confuse',375,390),
                ('魅','Charm',409,390),('暗','Blind',443,390),
                ('呪','Curse',477,390),('吸','Drain',69,417)]
        for i,(kanji,english,gx,gy) in enumerate(glyphs):
            xx=left+14+(i%4)*113
            yy=385+(i//4)*26
            blocks.append(dict(kind='image',box=[xx,yy,19,20],source_box=[gx,gy,21,22],
                               label=kanji,fill='#fff2d5'))
            add([xx+22,yy,88,23],english,size=16,min_size=13,pad=1,fill='#fff2d5')
        add([left+10,493,split-left-12,81],
            'Northern birthplace: Freeze. Southern: Fire. Elsewhere: Water or Thunder. '
            'Birthplace, birthday and blood type also determine one of eight weak-point patterns.',
            size=18,min_size=15,fill='#fff2d5',pad=3)
    # Original range and weakness diagrams stay untouched.
    add([left+1,top-175,54,157],'ATTACK ZONE',rotate=90,font='bold',size=20,
        fill='#ec3930',align='center',valign='center')
    add([left+round((split-left)*.5),top-175,55,157],'WEAK POINTS',rotate=90,
        font='bold',size=20,fill='#ec3930',align='center',valign='center')
    stattext=next(v for k,v in sec.items() if k.startswith('Stats'))
    stats=[row for row in rows_of(stattext) if row[0] and row[0]!='Stat']
    add([split+3,top-191,128,169], '\n'.join(f'{k}   {v}' for k,v in stats[:5]),
        font='bold',size=22,min_size=17,fill='#ec3930',leading=1.35,pad=7)
    for i,(key,val) in enumerate(stats[5:]):
        key=key.replace('attribute','Element').replace('+Element','+ Element').replace('−Element','− Element')
        add([split+139,top-190+i*60,right-split-149,50],elements(f'{key}: {val}'),
            size=20,min_size=15,fill='#fff2d5',valign='center')
    tech=rows_of(sec['Techniques'])
    assert len(tech)==13, (stem,len(tech))
    tech=[[elements(value) for value in row[:9]] for row in tech]
    tech[0]=['Technique','Lv','Attack','AP','Range','Type','Element','Area','Push']
    blocks.append(dict(box=[left+8,top+2,right-left-87,bottom-top-8],text='',rows=tech,
        kind='table',size=17,min_size=10,widths=[220,35,48,36,46,69,88,37,40],
        fill='#fff2d5',stripe='#f4e7c9',header_fill='#242419'))
    add([right-79,top+2,72,29],'Target',font='bold',size=15,color='#ffffff',
        fill='#242419',align='center',valign='center',pad=1)
    foot=next((v for k,v in sec.items() if k.startswith(('Footer','Combo'))),'')
    foot=re.sub(r'^\*?Page number:.*$', '',foot,flags=re.M)
    foot=re.sub(r'^\d+\s*\|\s*','',foot,flags=re.M)
    foot=re.sub(r'\s*\|\s*\d+\s*$', '',foot,flags=re.M)
    foot=elements(clean(foot)).strip()
    if number==8:
        foot='* Sword Palm: Kikei is learned in the Chapter 18 battle.\n'+foot
    if number==10:
        foot='* Four Gods: Byakko is learned in the Chapter 10 event.\n'+foot
    if number==11:
        foot='Piercing Arrow: Push = A5 is a guide column misprint, retained as printed.\n'+foot
    # Parenthetical notes describe printed glyphs; only combo data is typeset.
    foot=re.sub(r'\n\([^\n]*\)', '',foot)
    add([left+45,bottom+20,right-left-75,min(57,h-bottom-30)],foot,
        size=15,min_size=10,fill='#ffffff',pad=1,align='center')
    return Layout(stem,blocks)

def main():
    p=argparse.ArgumentParser()
    p.add_argument('pages',type=int,nargs='*')
    args=p.parse_args()
    for path in sorted((BASE/'perfect-guide-hires').glob('Page_*.jpg')):
        n=int(path.stem.split('_')[1])
        if 7<=n<=32 and (not args.pages or n in args.pages):
            render(layout(path))

if __name__=='__main__':
    main()
