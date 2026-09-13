#!/usr/bin/env python3
"""Connect every meaningful picture to a reviewed description and narration job."""
import json
from pathlib import Path
from lxml import html

ROOT=Path(__file__).resolve().parents[1]
def read(p):return json.loads((ROOT/p).read_text())
def write(p,v):(ROOT/p).write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n')
texts=read('content/i18n/en-GB/texts.json');changes=read('review/content-changes.json')
pages=read('content/pages.json');trees={p['section_id']:html.fromstring((ROOT/p['href']).read_text()) for p in pages}
revised={
 'pg008_im004':'A red and orange butterfly with its wings spread.',
 'pg008_im016':'A brown ant viewed from the side.',
 'pg033_im007':'A brown hare with long ears, sitting side-on.',
 'pg061_im012':'Green broccoli with a thick stalk.',
 'pg028_im003':'An adult giraffe stands with a small calf behind her. Both have brown spots.',
 'pg045_im003':'A boy washes clothes by hand in a basin of soapy water.',
 'pg045_im004':'A boy dances beside a radio playing music.',
 'pg045_im005':'A girl mops the floor beside a bucket and a sofa.',
 'pg045_im006':'A boy stirs food in a cooking pot while a woman sits beside him.',
 'pg045_im007':'A child sits on a sofa and watches cartoons on television.',
 'pg045_im008':'A schoolgirl waters flowers with a hose.',
 'pg050_im004':'A mother carries her son on her back as she and his father walk towards the hospital.',
 'pg021_im003':'A dialogue between Maswi and Luta, with spaces to complete.',
 'pg031_im003':'The words of a song about things people have.',
 'pg031_im004':'A reading passage called Poultry farm, about Bora and his family.',
 'pg042_im004':'A reading passage called My day, about Nasha’s daily routine, followed by five questions.',
 'pg064_im003':'The end of the story about Monde catching a fish, followed by three questions.',
}
for id,value in revised.items():
    texts[id]=value;texts[id+'_easy_read']=value

def node(page,id):return trees[page].xpath('//*[@data-id=$id]',id=id)[0]
def before(page,id,anchor):
    item=node(page,id);target=node(page,anchor)
    if item is target.getprevious():return
    item.getparent().remove(item);target.addprevious(item)
def add_description(page,id,text,anchor):
    texts[id]=text;texts[id+'_easy_read']=text
    if not trees[page].xpath('//*[@data-id=$id]',id=id):
        el=html.Element('span',{'data-id':id,'class':'review-audio-only'});el.text=text
        node(page,anchor).addprevious(el)

add_description('pg016_sec002','pg016_im_pronouns','A smiling boy holds a large sign above his head. The sign lists personal pronouns.','pg016_n0019')
add_description('pg018_sec001','pg018_im_siblings_intro','A boy, Musa, and his sister, Aisha, stand beside each other.','pg018_n0009')
add_description('pg018_sec001','pg018_im_siblings_together','Musa and Aisha stand together and talk about being siblings.','pg018_n0017')
add_description('pg018_sec001','pg018_im_friends','Three boys in school uniform stand together with their arms around each other.','pg018_n0020')
before('pg019_sec001','pg019_im003','pg019_n0004')
before('pg019_sec001','pg019_im004','pg019_n0008')
before('pg054_sec001','pg054_im003','pg054_n0004')

# The DOM determines narration order. CSS order retains the authored columns.
for page,id in [('pg028_sec001','pg028_im003'),('pg037_sec001','pg037_im005'),('pg037_sec001','pg037_im007'),('pg037_sec001','pg037_im009')]:
    picture=node(page,id).getparent();row=picture.getparent()
    other=next(c for c in row if c is not picture)
    picture.set('style','order: 1;');other.set('style','order: 0;')
    row.remove(picture);row.insert(0,picture)
picture=node('pg029_sec002','pg029_im003').getparent();card=picture.getparent()
card.set('style','display: flex; flex-direction: column;')
for child in card:
    child.set('style','order: '+('2' if child is picture else '1' if child.tag=='p' else '0')+';')
card.remove(picture);card.insert(1,picture)

for page,id in [('cover_sec001','cover_im_description'),('back_cover_sec001','back_cover_im_description')]:
    im=trees[page].xpath('//*[@id="content"]//img')[0]
    im.set('data-id',id);texts[id]=im.get('alt');texts[id+'_easy_read']=im.get('alt')

entries=[];excluded=[];all_ids=set();orders=[]
for page in pages:
    tree=trees[page['section_id']]
    for im in tree.xpath('//*[@id="content"]//img'):
        id=im.get('data-id');source=im.get('src');figure=im.xpath('ancestor::figure')
        if id:ids=[id]
        elif figure:
            ids=[e.get('data-id') for e in figure[0].xpath('.//*[@data-id]') if '_im' in e.get('data-id')]
            if not ids:raise ValueError('Undescribed illustrated panel: '+source)
            im.set('data-description-ids',' '.join(ids))
        elif 'rabbit' in source:
            excluded.append({'section':page['section_id'],'source':source,'reason':'Repeated decorative unit mascot, already marked aria-hidden.'});continue
        elif im.get('aria-hidden')=='true' and 'hidden' in im.get('class','').split():
            excluded.append({'section':page['section_id'],'source':source,'reason':'Hidden duplicate of the illustrated panel with a separate accessible transcript.'});continue
        else:raise ValueError('Image has no narration identity: '+source)
        entries.append({'section':page['section_id'],'source':source,'descriptionIds':ids})
        for id in ids:
            value=texts.get(id,'').strip()
            if not value:raise ValueError('Missing description: '+id)
            texts.setdefault(id+'_easy_read',value)
            for variant in [id,id+'_easy_read']:
                all_ids.add(variant)
            el=node(page['section_id'],id);el.set('data-picture-description','true')
            if el.tag=='img':el.set('alt',value)
            else:el.text=value
    # Existing neighbouring caption/answer IDs are retained for order checks.
    for el in tree.xpath('//*[@data-picture-description="true"]'):
        after=el.xpath('following::*[@data-id and not(@data-picture-description)][1]/@data-id')
        if after:orders.append({'section':page['section_id'],'descriptionId':el.get('data-id'),'beforeId':after[0]})

# The table description already has a verified clip from the timetable pass.
existing=set(read('review/time-recordings.json')) & all_ids
scope={'version':1,'voice':'Daniel','language':'en-GB','scannedSections':len(pages),
       'sections':sorted({r['section'] for r in entries}),'imageCount':len(entries)+len(excluded),
       'entries':entries,'excluded':excluded,'textIds':sorted(all_ids-existing),'existingIds':sorted(existing),
       'readingOrder':orders,'visuallyReviewed':True}
for id in all_ids:
    if id not in changes['changedTextIds']:changes['changedTextIds'].append(id)
write('content/i18n/en-GB/texts.json',texts);write('review/content-changes.json',changes);write('review/picture-scope.json',scope)
for page in pages:
    if trees[page['section_id']].xpath('//*[@data-picture-description="true"]'):
        (ROOT/page['href']).write_text('<!DOCTYPE html>\n'+html.tostring(trees[page['section_id']],encoding='unicode',method='html')+'\n')
print(f'{len(entries)} meaningful images; {len(excluded)} decorative/duplicate images; {len(all_ids)//2} descriptions; {len(all_ids-existing)} IDs to record.')
