#!/usr/bin/env python3
"""Map the existing ADT word highlight to the unchanged printed timetable."""
from pathlib import Path
import json,re
from PIL import Image
from lxml import html,etree

ROOT=Path(__file__).resolve().parents[1]
image=Image.open(ROOT/'images/pg041_im003.png').convert('RGB')
width,height=image.size
assert (width,height)==(779,762),'Remeasure the timetable if its image changes.'
texts=json.loads((ROOT/'content/i18n/en-GB/texts.json').read_text())
tree=html.fromstring((ROOT/'pg041_sec001.html').read_text())
picture=tree.xpath('//*[@data-id="pg041_im003"]')[0]
caption=tree.xpath('//*[@data-id="pg041_n0002"]/parent::*')[0]
if picture.getparent().get('class')=='adt-source-stage':
    stage=picture.getparent()
    for mark in stage.xpath('./span[contains(@class,"adt-reader-mark")]'):stage.remove(mark)
else:
    holder=picture.getparent()
    figure=html.Element('figure',{'class':'adt-source-highlight mx-auto w-full'})
    stage=etree.SubElement(figure,'div',{'class':'adt-source-stage'})
    stage.append(picture);caption.tag='figcaption';figure.append(caption)
    holder.insert(0,figure)

def words(s):return re.findall(r"[^\W_]+(?:[’'-][^\W_]+)*",s)
def dark(x,y):return max(image.getpixel((x,y)))<130
ordinal={'third':'3rd','fourth':'4th','fifth':'5th','sixth':'6th','seventh':'7th','eighth':'8th'}
mapping=[]
for row in range(10):
    id=f'pg041_n{row+2:04d}'
    standard=words(texts[id]);easy=words(texts[id+'_easy_read'])
    assert easy[:5]==['At',*standard[:3],'Shabani'],(id,easy)
    y0=int(row*75.8)+13;y1=int(row*75.8)+61
    columns=[x for x in range(280,770) if any(dark(x,y) for y in range(y0,y1))]
    groups=[]
    for x in columns:
        if not groups or x-groups[-1][-1]>7:groups.append([x])
        else:groups[-1].append(x)
    assert len(groups)==len(standard)-3,(id,len(groups),standard)
    boxes=[(24,60),(68,104),(113,159)]+[(g[0]-3,g[-1]+4) for g in groups]
    easy_cursor=5
    for index,(x0,x1) in enumerate(boxes):
        if index<3:indices=[index+1]+([0] if index==0 else [])
        else:
            expected=['takes','part'] if standard[index]=='participates' else [ordinal.get(standard[index],standard[index])]
            assert easy[easy_cursor:easy_cursor+len(expected)]==expected,(id,easy,expected)
            indices=list(range(easy_cursor,easy_cursor+len(expected)))
            if index==3:indices.insert(0,4)
            easy_cursor+=len(expected)
        ys=[y for y in range(y0,y1) if any(dark(x,y) for x in range(x0,x1))]
        top=min(ys)-3;bottom=max(ys)+4
        box={'left':x0/width*100,'top':top/height*100,'width':(x1-x0)/width*100,'height':(bottom-top)/height*100}
        etree.SubElement(stage,'span',{'class':'adt-reader-mark','aria-hidden':'true','data-tts-id':id,'data-word-indices':str(index),'data-word-indices-easy':','.join(map(str,indices)),
            'style':'; '.join(f'--mark-{key}:{value:.5f}%' for key,value in box.items())+';'})
        mapping.append({'textId':id,'word':standard[index],'standardIndices':[index],'easyReadIndices':indices,'boxPercent':box})
    assert easy_cursor==len(easy),(id,easy_cursor,easy)

(ROOT/'pg041_sec001.html').write_text('<!DOCTYPE html>\n'+html.tostring(tree,encoding='unicode',method='html')+'\n')
(ROOT/'review/pg041-highlight-map.json').write_text(json.dumps({'image':'images/pg041_im003.png','size':[width,height],'marks':mapping},indent=2)+'\n')
print(f'Mapped {len(mapping)} printed words across ten rows in standard and Easy Read.')
