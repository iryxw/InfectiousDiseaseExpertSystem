"""Build the stage-16 manuscript; no application modules are imported or changed."""
from pathlib import Path
import hashlib
import json
import re
import zipfile
import xml.etree.ElementTree as ET
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch
from PIL import Image
from docx import Document
from docx.shared import Cm, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent
ASSETS = OUT / 'figures'
ASSETS.mkdir(exist_ok=True)
plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 11})


def diagram(name, nodes, edges, size=(10, 7)):
    fig, ax = plt.subplots(figsize=size)
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 10)
    ax.axis('off')
    for edge in edges:
        a, b, *label = edge
        x, y, w, h, _ = nodes[a]
        xx, yy, ww, hh, _ = nodes[b]
        dx, dy = xx-x, yy-y
        if abs(dx) > abs(dy):
            start = (x + (w/2 if dx > 0 else -w/2), y)
            end = (xx - (ww/2 if dx > 0 else -ww/2), yy)
        else:
            start = (x, y + (h/2 if dy > 0 else -h/2))
            end = (xx, yy - (hh/2 if dy > 0 else -hh/2))
        ax.add_patch(FancyArrowPatch(start, end, arrowstyle='-|>', mutation_scale=13,
                                    linewidth=1.15, color='#334155', zorder=1))
        if label:
            ax.text((start[0]+end[0])/2, (start[1]+end[1])/2, label[0],
                    fontsize=8, ha='center', va='center', backgroundcolor='white', zorder=4)
    for x, y, w, h, label in nodes.values():
        ax.add_patch(FancyBboxPatch((x-w/2, y-h/2), w, h,
                                   boxstyle='round,pad=0.025,rounding_size=0.08',
                                   facecolor='#f1f5f9', edgecolor='#334155', linewidth=1.2, zorder=2))
        ax.text(x, y, label, fontsize=10.5, ha='center', va='center', zorder=3)
    fig.savefig(ASSETS/name, dpi=220, bbox_inches='tight', pad_inches=.12, facecolor='white')
    plt.close(fig)


def figures():
    diagram('architecture.png', {
        'b':(5,9.3,4,.9,'Браузер: HTML / CSS / JavaScript'),
        'f':(5,7.8,5,1,'Flask: страницы и JSON API'),
        'r':(1.7,5.8,2.7,1,'RecordService\nRepository'),
        'd':(5,5.8,2.7,1,'DiagnosisService\nPrologService / PySWIP'),
        'm':(8.3,5.8,2.7,1,'HybridService\nMLService'),
        's':(1.7,3.8,2.7,1,'SQLite\nснимки и история'),
        'p':(5,3.8,2.7,1,'SWI-Prolog\nфакты, правила, фреймы'),
        'ml':(8.3,3.8,2.7,1,'Доверенный\nML pipeline'),
        'e':(1.7,1.5,2.7,1.1,'ExplanationService\nсохранённые основания'),
        'n':(5,1.5,2.7,1.1,'NetworkX\nсемантическая сеть'),
        'o':(8.3,1.5,2.7,1.1,'OWL / Owlready2\nHermiT — явно'),
    }, [('b','f'),('f','r'),('f','d'),('f','m'),('r','s'),('r','d'),('d','p'),('m','ml'),('m','d'),('s','e'),('p','n'),('p','o')], (10,7.2))
    diagram('er.png', {
        'p':(2.4,8.5,4.2,2,'patients\nPK id\nfull_name, age_months, sex\nis_synthetic, revision'),
        'c':(7.5,8.5,4.2,2,'patient_conditions\nPK/FK patient_id\nPK condition_id\nstate'),
        'e':(2.4,4.9,4.2,2.5,'encounters\nPK id; FK patient_id (NULL)\nstatus, observed_at, revision\npatient_snapshot_json\ncontext_json, asked_json'),
        'd':(7.5,4.9,4.2,2.5,'diagnosis_results\nPK/FK encounter_id\ninput_snapshot_json, result_json\nalgorithm_version\nknowledge_version, SHA-256'),
        's':(2.4,1.2,4.2,2,'symptom_observations\nPK/FK encounter_id, PK position\nsymptom_id, state, severity\nduration_json'),
        'l':(7.5,1.2,4.2,2,'lab_results\nPK/FK encounter_id, PK position\ntest_id, analyte_id, specimen\nworkflow, value_json, quality, timing_json'),
    }, [('p','c','1 : 0..N'),('p','e','0..1 : 0..N'),('e','d','1 : 0..1'),('e','s','1 : 0..N'),('e','l','1 : 0..N')], (10,8.5))
    diagram('lifecycle.png', {
        'a':(5,9.2,7,.9,'Создание черновика → снимок карточки и анамнеза'),
        'b':(5,7.6,7,.9,'Правка observations / labs / context с revision'),
        'c':(5,6,7,.9,'Чтение и валидация revision → вывод Prolog без write-lock'),
        'd':(5,4.4,7,.9,'BEGIN IMMEDIATE → повторная проверка revision / status'),
        'e':(2.6,2.6,4.4,1.1,'Совпадают: INSERT result\nUPDATE completed → COMMIT'),
        'f':(7.5,2.6,4.2,1.1,'Конфликт / исключение:\nROLLBACK, безопасная ошибка'),
        'g':(2.6,.8,4.4,.9,'История читает неизменный снимок'),
    }, [('a','b'),('b','c'),('c','d'),('d','e'),('d','f'),('e','g')], (10,7))
    diagram('inference.png', {
        'a':(5,9.3,7,.8,'Валидированный ground-снимок'),
        's':(1.6,7.6,2.7,1,'Safety и контекст\nнезависимо от балла'),
        'o':(5,7.6,3,1,'Состояния и конфликты\nродители, visited'),
        'f':(8.4,7.6,2.7,1,'Прямой вывод\nновые заключения'),
        'g':(5,5.5,3,1,'Evidence groups\nбез двойного вклада'),
        'fp':(8.4,5.5,2.7,1,'Повтор до fixed point\nproof / ≤1000 раундов'),
        'b':(1.6,5.5,2.7,1,'Обратная цель\nусловия, Seen'),
        'bc':(1.6,3.4,2.7,1,'proved / not_proved\ncycle — не доказательство'),
        'r':(5,3.4,3,1,'M, C и ранг\nлибо undefined'),
        'z':(5,1,7,1,'Отчёт: safety, гипотезы, основания, вопросы\nОбъяснение сохранённого результата'),
    }, [('a','s'),('a','o'),('a','f'),('o','g'),('f','fp'),('a','b'),('b','bc'),('g','r'),('s','z'),('bc','z'),('r','z'),('fp','z')], (10,8))
    diagram('ontology-schema.png', {
        't':(5,9.4,2,.7,'owl:Thing'),
        'e':(5,8,2,.7,'Entity'),
        'd':(2.4,6.1,3.8,1,'Disease, DiseaseGroup\nPathogen, DiseaseStage'),
        's':(7.5,6.1,3.8,1,'Symptom\nSymptomObservation'),
        'l':(2.4,3.9,3.8,1,'LaboratoryTest, TestResult\nTreatment, Contraindication'),
        'p':(7.5,3.9,3.8,1,'Patient, Examination\nChronicCondition'),
        'n':(5,1.4,9,1.4,'13 непосредственных подклассов Entity попарно disjoint\nDisease → Pathogen: causedBy; Disease → LaboratoryTest: detectedBy\nСвойства: domain / range / inverse; три only-ограничения\nНет обязательных симптомов и диагностических SWRL-правил'),
    }, [('t','e'),('e','d'),('e','s'),('e','l'),('e','p')], (10,7.3))
    diagram('hybrid-schema.png', {
        'i':(5,9.4,6,.8,'Общая структурная проверка DiagnosisInput'),
        'p':(5,7.8,6,.9,'Попытка Prolog → результат либо статус отказа'),
        'm':(5,6.2,6,.9,'ML-проекция → независимая попытка ML\nпотери данных фиксируются'),
        'v':(5,4.5,6,.9,'Пригодны оба результата и известен класс ML?'),
        'y':(2.5,2.8,4.2,1.1,'Да: кандидаты и лидеры\nagreement / overlap /\ndisagreement'),
        'n':(7.5,2.8,4.2,1.1,'Нет: частичные результаты\nnot_comparable'),
        'r':(5,.8,8,1,'Primary и safety — Prolog; баллы не усредняются\nНет Prolog → safety unavailable_not_safe'),
    }, [('i','p'),('p','m'),('m','v'),('v','y'),('v','n'),('y','r'),('n','r')], (10,7.6))


def field(paragraph, instruction, fallback=''):
    run = paragraph.add_run()
    start = OxmlElement('w:fldChar'); start.set(qn('w:fldCharType'), 'begin')
    ins = OxmlElement('w:instrText'); ins.set(qn('xml:space'), 'preserve'); ins.text = ' '+instruction+' '
    sep = OxmlElement('w:fldChar'); sep.set(qn('w:fldCharType'), 'separate')
    text = OxmlElement('w:t'); text.text = fallback
    end = OxmlElement('w:fldChar'); end.set(qn('w:fldCharType'), 'end')
    for el in [start, ins, sep, text, end]: run._r.append(el)


def font(style, name, size, bold=False):
    style.font.name = name
    style.font.size = Pt(size)
    style.font.bold = bold
    style.font.color.rgb = RGBColor(0,0,0)
    rpr = style.element.get_or_add_rPr()
    rf = rpr.find(qn('w:rFonts'))
    if rf is not None:
        for key in ['asciiTheme','hAnsiTheme','eastAsiaTheme','cstheme','csTheme']:
            rf.attrib.pop(qn('w:'+key),None)
        for key in ['ascii','hAnsi','eastAsia','cs']: rf.set(qn('w:'+key),name)


def build():
    doc = Document()
    sec = doc.sections[0]
    sec.page_width, sec.page_height = Cm(21), Cm(29.7)
    sec.top_margin, sec.bottom_margin, sec.left_margin, sec.right_margin = Cm(2),Cm(2),Cm(3),Cm(1.5)
    sec.header_distance = sec.footer_distance = Cm(1.25)
    sec.different_first_page_header_footer = True
    normal = doc.styles['Normal']; font(normal,'Times New Roman',14)
    pf = normal.paragraph_format
    pf.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    pf.first_line_indent = Cm(1.25); pf.line_spacing = 1.5
    pf.space_before = Pt(0); pf.space_after = Pt(0); pf.widow_control = True
    for name in ['Heading 1','Heading 2','Heading 3']:
        st = doc.styles[name]; font(st,'Times New Roman',14,True)
        st.paragraph_format.first_line_indent = Cm(0)
        st.paragraph_format.line_spacing = 1.15
        st.paragraph_format.space_before = Pt(12)
        st.paragraph_format.space_after = Pt(10)
        st.paragraph_format.keep_with_next = True
    doc.styles['Heading 1'].paragraph_format.page_break_before = True
    doc.styles['Heading 1'].paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
    for name,size in [('Caption',12),('TOC Heading',14)]:
        font(doc.styles[name],'Times New Roman',size,name=='TOC Heading')
    for i in [1,2,3]:
        name=f'TOC {i}'
        st=doc.styles.add_style(name,1) if name not in doc.styles else doc.styles[name]
        font(st,'Times New Roman',12)
        st.paragraph_format.first_line_indent=Cm(0)
        st.paragraph_format.alignment=WD_ALIGN_PARAGRAPH.LEFT
        st.paragraph_format.line_spacing=1.15
        st.paragraph_format.space_after=Pt(3)
    settings=doc.settings.element
    upd=OxmlElement('w:updateFields'); upd.set(qn('w:val'),'true'); settings.append(upd)
    lang=OxmlElement('w:themeFontLang'); lang.set(qn('w:val'),'ru-RU'); settings.append(lang)
    doc.styles['Normal'].element.get_or_add_rPr().append(ET_to_oxml_lang())
    footer=sec.footer.paragraphs[0]
    footer.alignment=WD_ALIGN_PARAGRAPH.CENTER
    footer.paragraph_format.first_line_indent=Cm(0)
    field(footer,'PAGE','1')
    def plain(text='', size=14, bold=False, align=WD_ALIGN_PARAGRAPH.CENTER, before=0, after=0):
        p=doc.add_paragraph(); p.alignment=align
        p.paragraph_format.first_line_indent=Cm(0)
        p.paragraph_format.space_before=Pt(before); p.paragraph_format.space_after=Pt(after)
        p.paragraph_format.line_spacing=1.15
        r=p.add_run(text); r.font.size=Pt(size); r.bold=bold
        return p
    plain('[Наименование образовательной организации]',before=6)
    plain('[Институт / факультет]')
    plain('[Кафедра]')
    plain('КУРСОВАЯ РАБОТА',16,True,before=85,after=15)
    plain('по дисциплине «Языки инженерии знаний»',after=15)
    plain('СИСТЕМА ДИАГНОСТИКИ\nИНФЕКЦИОННЫХ ЗАБОЛЕВАНИЙ',16,True,after=15)
    plain('Вариант 1\nПояснительная записка',after=55)
    plain('Выполнил(а): [ФИО студента]\nГруппа: [номер группы]\nРуководитель: [ФИО, должность]',align=WD_ALIGN_PARAGRAPH.RIGHT,after=30)
    plain('[Город] — 2026',before=35)
    doc.add_page_break()
    plain('СОДЕРЖАНИЕ',14,True,after=16)
    p=doc.add_paragraph(); p.paragraph_format.first_line_indent=Cm(0)
    field(p,'TOC \\o "1-2" \\h \\z \\u','Содержание обновляется в Microsoft Word.')
    figures_used=[]; tables_used=[]
    def caption(kind,num,title):
        p=doc.add_paragraph(style='Caption')
        p.paragraph_format.first_line_indent=Cm(0)
        p.paragraph_format.line_spacing=1.0
        p.paragraph_format.space_before=Pt(5); p.paragraph_format.space_after=Pt(8)
        p.alignment=WD_ALIGN_PARAGRAPH.CENTER if kind=='Рисунок' else WD_ALIGN_PARAGRAPH.LEFT
        p.paragraph_format.keep_with_next=kind=='Таблица'
        p.add_run(kind+' ')
        if '.' in num:
            prefix,n=num.split('.'); p.add_run(prefix+'.'); seq=('Figure' if kind=='Рисунок' else 'Table')+prefix
        else: n=num; seq='Figure' if kind=='Рисунок' else 'Table'
        field(p,f'SEQ {seq} \\r {n}',n)
        p.add_run(' — '+title)
        return p
    def table(num,title,rows):
        caption('Таблица',num,title)
        t=doc.add_table(rows=1,cols=len(rows[0])); t.style='Table Grid'; t.autofit=False
        total=16.5
        if len(rows[0])==2: widths=[10,6.5]
        elif len(rows[0])==3: widths=[4.2,6.15,6.15]
        elif len(rows[0])==5: widths=[5.3,2.3,3.1,2.8,3]
        else: widths=[total/len(rows[0])]*len(rows[0])
        for col,w in zip(t.columns,widths): col.width=Cm(w)
        for ri,row in enumerate(rows):
            cells=t.rows[0].cells if ri==0 else t.add_row().cells
            for ci,(c,txt) in enumerate(zip(cells,row)):
                c.width=Cm(widths[ci]); p=c.paragraphs[0]
                p.paragraph_format.first_line_indent=Cm(0)
                p.paragraph_format.line_spacing=1.05
                gap=2 if num=='Б.1' else 4
                p.paragraph_format.space_after=Pt(gap); p.paragraph_format.space_before=Pt(gap)
                p.paragraph_format.keep_with_next=False
                p.alignment=WD_ALIGN_PARAGRAPH.LEFT
                r=p.add_run(txt); r.font.size=Pt(9.5 if num=='Б.1' else 10.5); r.bold=ri==0
                if ri==0:
                    sh=OxmlElement('w:shd'); sh.set(qn('w:fill'),'E9EEF4'); c._tc.get_or_add_tcPr().append(sh)
            trpr=t.rows[ri]._tr.get_or_add_trPr()
            cant=OxmlElement('w:cantSplit'); trpr.append(cant)
            if ri==0: trpr.append(OxmlElement('w:tblHeader'))
        tables_used.append({'number':num,'title':title,'rows':len(rows)-1})
        p=doc.add_paragraph(); p.paragraph_format.line_spacing=1; p.paragraph_format.space_after=Pt(3)
        p.add_run().font.size=Pt(2)
    def picture(path,num,title):
        src=ASSETS/path if (ASSETS/path).exists() else ROOT/path
        im=Image.open(src); w,h=im.size
        width=min(16.5,18.3*w/h)
        p=doc.add_paragraph(); p.alignment=WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.first_line_indent=Cm(0); p.paragraph_format.line_spacing=1
        p.paragraph_format.keep_with_next=True
        p.add_run().add_picture(str(src),width=Cm(width))
        caption('Рисунок',num,title)
        figures_used.append({'number':num,'title':title,'source':str(src.relative_to(ROOT)),
                             'sha256':hashlib.sha256(src.read_bytes()).hexdigest()})
    def code(lines):
        for line in lines:
            # Insert safe visual wrap opportunities for very long command strings.
            p=doc.add_paragraph(); p.paragraph_format.first_line_indent=Cm(0)
            p.paragraph_format.line_spacing=1; p.paragraph_format.space_after=Pt(1)
            p.paragraph_format.keep_with_next=False
            r=p.add_run(line); r.font.name='Courier New'; r.font.size=Pt(9)
    sources=re.findall(r'^source\((s\d+), "([^"]*)", "([^"]*)", "([^"]*)"\)\.',
                       (ROOT/'knowledge/facts.pl').read_text(encoding='utf-8'),re.M)
    assert len(sources)==48,len(sources)
    local=[
        ('Комплект документации проекта. Этап 15','docs/project-documentation.md'),
        ('Архитектура и передача данных','docs/architecture.md'),
        ('Предметная область и модели знаний','docs/domain-reference.md'),
        ('Алгоритмы фактической реализации','docs/algorithms.md'),
        ('База данных SQLite','docs/database.md'),
        ('API и маршруты приложения','docs/api.md'),
        ('Проверки, качество и производительность','docs/testing.md'),
        ('Подтверждённые ограничения и нерешённые вопросы','docs/limitations.md'),
        ('Сопоставление требований и пробелы','docs/requirements-traceability.md'),
        ('Сохранённый отчёт синтетического ML-эксперимента','data/ml/artifacts/report.json'),
        ('Сравнение Prolog, ML и гибрида на фиксированном тесте','docs/hybrid-stage13-results/comparison.json'),
        ('Инструкции и доступная постановка проекта','AGENTS.md'),
        ('Образец оформления пояснительной записки другого варианта','Kursovoy_otchet.docx'),
    ]
    lines=(OUT/'manuscript.txt').read_text(encoding='utf-8').splitlines()
    i=0
    while i<len(lines):
        line=lines[i]
        if line.startswith('# '): doc.add_heading(line[2:],level=1)
        elif line.startswith('## '): doc.add_heading(line[3:],level=2)
        elif line.startswith('@figure '):
            path,num,title=line[8:].split('|'); picture(path,num,title)
        elif line.startswith('@table '):
            num,title=line[7:].split('|'); rows=[]; i+=1
            while lines[i]!='@end': rows.append(lines[i].split('|')); i+=1
            table(num,title,rows)
        elif line.startswith('@code'):
            block=[]; i+=1
            while lines[i]!='@end': block.append(lines[i]); i+=1
            code(block)
        elif line.startswith('@equation '):
            text,num=line[10:].split('|')
            p=plain(text+'    ('+num+')',12,False,before=8,after=8)
            p.paragraph_format.keep_together=True
        elif line=='@example':
            code((ROOT/'docs/examples/requests/diagnosis-basic.json').read_text(encoding='utf-8').splitlines())
            p=doc.add_paragraph('Листинг А.3 — Существующий пример диагностического снимка.'); p.style='Caption'
        elif line=='@bibliography':
            for n,(title,path) in enumerate(local,1):
                p=doc.add_paragraph(f'{n}. {title} [Электронный ресурс проекта]. {path}. Этап '+('15.' if n<=9 else '12–14.') if n<=11 else f'{n}. {title}. Файл проекта: {path}.')
                p.alignment=WD_ALIGN_PARAGRAPH.LEFT
                p.paragraph_format.first_line_indent=Cm(0)
                p.paragraph_format.line_spacing=1.15; p.paragraph_format.space_after=Pt(6)
                for r in p.runs: r.font.size=Pt(12)
            for n,(sid,title,url,date) in enumerate(sources,14):
                p=doc.add_paragraph(f'{n}. {title} [Электронный ресурс]. URL: {url} (дата сверки, зафиксированная в базе знаний: {date}; {sid}).')
                p.alignment=WD_ALIGN_PARAGRAPH.LEFT
                p.paragraph_format.first_line_indent=Cm(0); p.paragraph_format.line_spacing=1.0
                p.paragraph_format.space_after=Pt(6)
                for r in p.runs: r.font.size=Pt(11)
        elif line=='@medical_sources':
            rows=[['ID и ссылка в списке','Дата сверки в базе','ID и ссылка в списке','Дата сверки в базе']]
            for a,b in zip(list(enumerate(sources,14))[::2],list(enumerate(sources,14))[1::2]):
                rows.append([a[1][0]+f' → [{a[0]}]',a[1][3],b[1][0]+f' → [{b[0]}]',b[1][3]])
            table('Б.1','Соответствие source ID библиографическим записям',rows)
        elif line:
            doc.add_paragraph(line)
        i+=1
    doc.core_properties.title='Система диагностики инфекционных заболеваний. Вариант 1'
    doc.core_properties.subject='Курсовая работа по дисциплине «Языки инженерии знаний»'
    doc.core_properties.author=''
    doc.core_properties.keywords='учебная экспертная система, Prolog, SQLite, OWL, ML'
    doc.core_properties.comments='Реквизиты титула требуют заполнения; официальная методичка не предоставлена.'
    target=ROOT/'Курсовая работа.docx'
    doc.save(target)
    manifest={'figures':figures_used,'tables':tables_used,'medical_sources':len(sources),
              'manuscript_words':len((OUT/'manuscript.txt').read_text(encoding='utf-8').split()),
              'protected_hashes':'baseline.json'}
    (OUT/'build-manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps({'docx':str(target),'figures':len(figures_used),'tables':len(tables_used),
                      'words':manifest['manuscript_words']},ensure_ascii=False))


def ET_to_oxml_lang():
    el=OxmlElement('w:lang'); el.set(qn('w:val'),'ru-RU'); return el


if __name__=='__main__':
    figures()
    build()
