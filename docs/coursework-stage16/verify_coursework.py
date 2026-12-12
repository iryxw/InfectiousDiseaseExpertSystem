"""Inspect document package, rendered PDF, captions, protected files and page geometry."""
from pathlib import Path
import json
import hashlib
import re
import zipfile
import xml.etree.ElementTree as ET
import pymupdf
from PIL import Image, ImageDraw
from docx import Document

ROOT=Path(__file__).resolve().parents[2]
OUT=Path(__file__).resolve().parent
DOCX=ROOT/'Курсовая работа.docx'
PDF=ROOT/'Курсовая работа.pdf'
ns={'w':'http://schemas.openxmlformats.org/wordprocessingml/2006/main'}
baseline=json.loads((OUT/'baseline.json').read_text(encoding='utf-8'))
changed=[p for p,h in baseline.items() if not (ROOT/p).exists() or hashlib.sha256((ROOT/p).read_bytes()).hexdigest()!=h]
with zipfile.ZipFile(DOCX) as z:
    assert z.testzip() is None
    xml=ET.fromstring(z.read('word/document.xml'))
    paragraphs=[''.join(p.itertext()) for p in xml.findall('.//w:p',ns)]
    instructions=[el.text or '' for el in xml.findall('.//w:instrText',ns)]
    media=[p for p in z.namelist() if p.startswith('word/media/')]
    for path in media: Image.open(__import__('io').BytesIO(z.read(path))).verify()
    tables=len(xml.findall('.//w:tbl',ns))
    headings=[p.text for p in Document(DOCX).paragraphs if p.style.name.casefold() in ['heading 1','heading 2']]
doc=pymupdf.open(PDF)
alltext='\n'.join(p.get_text() for p in doc)
def compact(s):
    return re.sub(r'\s+','',s).casefold()
heading_set={compact(s) for s in headings}
toc_checks=[]
for p in xml.findall('.//w:p',ns):
    text=''.join((el.text or '') if el.tag.endswith('}t') else '\t' for el in p.iter() if el.tag in ['{'+ns['w']+'}t','{'+ns['w']+'}tab'])
    match=re.match(r'^(.*?)\t(\d+)\s*$',text)
    if not match or compact(match[1]) not in heading_set: continue
    title,expected=match[1],int(match[2])
    actual=[i+1 for i,page in enumerate(doc) if i>=3 and compact(title) in compact(page.get_text())]
    toc_checks.append({'title':title,'contents_page':expected,'body_pages':actual,'correct':expected in actual})
pages=[]; blank=[]; overflow=[]; replacement=[]; footers=[]
renders=OUT/'rendered'; renders.mkdir(exist_ok=True)
for i,p in enumerate(doc):
    text=p.get_text()
    body=p.get_text(clip=pymupdf.Rect(0,0,p.rect.width,p.rect.height-45))
    if not body.strip() and not p.get_images(): blank.append(i+1)
    if '\ufffd' in text or '\x00' in text: replacement.append(i+1)
    f=p.get_text(clip=pymupdf.Rect(0,p.rect.height-48,p.rect.width,p.rect.height)).strip()
    footers.append(f)
    for b in p.get_text('dict')['blocks']:
        if b['type']!=0: continue
        for line in b['lines']:
            for span in line['spans']:
                x0,y0,x1,y1=span['bbox']
                if x0<35 or x1>p.rect.width-30 or y0<25 or y1>p.rect.height-20:
                    overflow.append({'page':i+1,'text':span['text'],'box':span['bbox']})
    pix=p.get_pixmap(matrix=pymupdf.Matrix(.7,.7),alpha=False)
    pix.save(renders/f'page-{i+1:02d}.png')
    pages.append({'page':i+1,'characters':len(text),'images':len(p.get_images()),'footer':f,
                  'start':text[:140],'end':text[-180:]})
for start in range(0,len(doc),12):
    canvas=Image.new('RGB',(1400,4*510),'#d0d0d0'); draw=ImageDraw.Draw(canvas)
    for j in range(start,min(start+12,len(doc))):
        im=Image.open(renders/f'page-{j+1:02d}.png'); im.thumbnail((445,475))
        x=((j-start)%3)*465; y=((j-start)//3)*510
        canvas.paste(im,(x+8,y+24)); draw.text((x+10,y+6),str(j+1),fill='black')
    canvas.save(OUT/f'contact-{start//12+1:02d}.png')
captions_fig=re.findall(r'Рисунок\s+(\d+|[А-Я]\.\d+)\s*[—–-]',alltext)
captions_tab=re.findall(r'Таблица\s+(\d+|[А-Я]\.\d+)\s*[—–-]',alltext)
required=['ВВЕДЕНИЕ','ГЛАВА 1.','ГЛАВА 2.','ГЛАВА 3.','ГЛАВА 4.','ЗАКЛЮЧЕНИЕ',
          'СПИСОК ИСПОЛЬЗОВАННЫХ ИСТОЧНИКОВ','ПРИЛОЖЕНИЕ А.','ПРИЛОЖЕНИЕ Б.','ПРИЛОЖЕНИЕ В.']
report={'pages':len(doc),'tables':tables,'embedded_images':len(media),'figures_found':captions_fig,
        'tables_found':captions_tab,'toc_field':any('TOC ' in x for x in instructions),
        'sequence_fields':sum('SEQ ' in x for x in instructions),'blank_pages':blank,
        'replacement_characters_pages':replacement,'possible_overflow':overflow,
        'protected_files_changed':changed,'missing_sections':[s for s in required if s not in alltext],
        'toc_entries_checked':len(toc_checks),'toc_page_mismatches':[v for v in toc_checks if not v['correct']],
        'field_errors':bool(re.search(r'Ошибка!|Error!|Bookmark not defined|Reference source not found',alltext)),
        'page_number_sequence_valid':footers[0]=='' and all(f==str(i+1) for i,f in enumerate(footers) if i>0),
        'page_details':pages,'docx_sha256':hashlib.sha256(DOCX.read_bytes()).hexdigest(),
        'pdf_sha256':hashlib.sha256(PDF.read_bytes()).hexdigest()}
(OUT/'verification.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
(OUT/'pdf-text.txt').write_text(alltext,encoding='utf-8')
assert len(toc_checks)==len(headings)>0, (len(toc_checks),len(headings))
assert not report['toc_page_mismatches'], report['toc_page_mismatches']
assert not blank and not changed and not replacement and not overflow
assert report['page_number_sequence_valid'] and not report['field_errors']
assert len(captions_fig)==18 and len(captions_tab)==12
print(json.dumps({k:v for k,v in report.items() if k!='page_details'},ensure_ascii=False,indent=2))
