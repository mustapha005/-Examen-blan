"""Build the French illustrated report from source and real captured screenshots.

Dependencies: python-docx, Pillow, reportlab; pdftoppm on PATH.
The DOCX is exported to PDF with a Word-compatible renderer, then visually checked.
"""
from pathlib import Path
import math
import subprocess
from PIL import Image
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

DOCS = Path(__file__).resolve().parent
ROOT = DOCS.parent
FIGURES = DOCS / 'figures'
FIGURES.mkdir(exist_ok=True)
SCRATCH = ROOT.parents[1] / 'work/report-diagrams'
SCRATCH.mkdir(parents=True, exist_ok=True)
FONT = Path('C:/Windows/Fonts')
pdfmetrics.registerFont(TTFont('ArialReport', str(FONT / 'arial.ttf')))
pdfmetrics.registerFont(TTFont('ArialReportBold', str(FONT / 'arialbd.ttf')))
BLUE = '#1E5AA8'
NAVY = '#0B2A4A'
ORANGE = '#FF7A00'
LIGHT = '#EDF3FA'


def draw_diagram(name, width, height, draw):
    pdf = SCRATCH / (name + '.pdf')
    c = canvas.Canvas(str(pdf), pagesize=(width, height))
    c.setTitle(name)
    draw(c)
    c.save()
    subprocess.run(['pdftoppm', '-png', '-singlefile', '-r', '180', str(pdf), str(FIGURES / name)], check=True)


def box(c, x, y, w, h, title, lines=(), fill=LIGHT):
    c.setFillColor(fill)
    c.setStrokeColor(BLUE)
    c.setLineWidth(1.2)
    c.roundRect(x, y, w, h, 6, fill=1, stroke=1)
    c.setFillColor(NAVY)
    c.setFont('ArialReportBold', 14)
    c.drawCentredString(x + w / 2, y + h - 22, title)
    c.setFont('ArialReport', 12)
    for i, line in enumerate(lines):
        c.drawCentredString(x + w / 2, y + h - 42 - 17 * i, line)


def arrow(c, x1, y1, x2, y2, label='', dashed=False, color=BLUE):
    c.setStrokeColor(color)
    c.setFillColor(color)
    c.setLineWidth(1.3)
    c.setDash(4, 3) if dashed else c.setDash()
    c.line(x1, y1, x2, y2)
    c.setDash()
    angle = math.atan2(y2 - y1, x2 - x1)
    p = c.beginPath()
    p.moveTo(x2, y2)
    for d in (-.45, .45):
        p.lineTo(x2 - 8 * math.cos(angle + d), y2 - 8 * math.sin(angle + d))
    p.close()
    c.drawPath(p, fill=1, stroke=0)
    if label:
        c.setFont('ArialReport', 11)
        c.drawCentredString((x1 + x2) / 2, (y1 + y2) / 2 + 6, label)


def architecture(c):
    box(c, 270, 490, 210, 62, 'React / TypeScript', ['Interface :5173'])
    box(c, 20, 490, 210, 62, 'Keycloak :8080', ['OIDC · PKCE S256'])
    arrow(c, 270, 522, 230, 522)
    box(c, 270, 382, 210, 62, 'Gateway :8888', ['JWT · routes Eureka'])
    arrow(c, 375, 490, 375, 444, 'REST / SSE')
    for x, title, lines in (
        (20, 'Customer :8081', ['command / query', 'customer_db']),
        (270, 'Inventory :8082', ['command / query', 'inventory_db']),
        (520, 'Order :8083', ['command / query · saga', 'order_db · outbox']),
    ):
        box(c, x, 255, 210, 83, title, lines)
        arrow(c, 375, 382, x + 105, 338)
    box(c, 145, 132, 335, 69, 'Axon Server :8024 / :8124', ['Event store · bus de commandes / événements'])
    for x in (125, 375, 625):
        arrow(c, x, 255, 300 if x == 125 else 350 if x == 375 else 420, 201)
    box(c, 535, 145, 190, 57, 'Kafka KRaft', ['orders.created.v1'])
    arrow(c, 625, 255, 625, 202, 'outbox')
    box(c, 535, 37, 190, 67, 'Analytics :8084', ['Fenêtres de 5 s', 'REST / SSE · RocksDB'])
    arrow(c, 630, 145, 630, 104)
    box(c, 20, 27, 225, 65, 'Config :9999', ['config-repo · profil native'])
    box(c, 270, 27, 225, 65, 'Eureka :8761', ['Registre des services'])
    c.setFillColor(NAVY)
    c.setFont('ArialReport', 11)
    c.drawString(24, 112, 'MySQL : une base et un utilisateur par service métier ; base Keycloak séparée.')
    c.drawString(24, 5, 'Config et Eureka assurent les fonctions transversales. Les API métier passent par la gateway.')


def domain(c):
    box(c, 15, 330, 225, 145, 'Customer', ['id · name', 'address · email · phone', 'ownerSubject (contrôle d’accès)'])
    box(c, 450, 330, 225, 145, 'Category', ['id · name', 'description'])
    box(c, 450, 110, 225, 168, 'Product', ['id · name · categoryId', 'price : BigDecimal', 'stockQuantity : int', 'state : ProductState'])
    box(c, 15, 110, 225, 168, 'Order', ['id · customerId · orderDate', 'deliveryDate · deliveryAddress', 'status : OrderStatus', 'total : BigDecimal'])
    box(c, 245, 10, 200, 145, 'OrderLine', ['id · productId · productName', 'quantity · unitPrice', 'discount · lineTotal'])
    arrow(c, 125, 330, 125, 278, '1 client / 0..* commandes')
    arrow(c, 562, 330, 562, 278, '1 catégorie / 0..* produits')
    arrow(c, 240, 175, 295, 155, '1 / 1..*')
    arrow(c, 450, 175, 395, 155, '1 / 0..*')


def lifecycle(c):
    labels = [('CREATED', 15), ('ACTIVATED', 160), ('IN_PREPARATION', 305), ('SHIPPED', 475), ('DELIVERED', 620)]
    widths = [125, 125, 150, 125, 125]
    for (label, x), w in zip(labels, widths):
        box(c, x, 120, w, 53, label, fill='#F7FAFE')
    for i in range(4):
        arrow(c, labels[i][1] + widths[i], 146, labels[i + 1][1], 146)
    box(c, 88, 15, 200, 53, 'ABANDONED', ['Avant la préparation'], fill='#FFF3E8')
    arrow(c, 78, 120, 142, 68)
    arrow(c, 223, 120, 223, 68)
    c.setFillColor(NAVY)
    c.setFont('ArialReport', 12)
    c.drawString(327, 61, 'Activation : toutes les réservations doivent réussir.')
    c.drawString(327, 40, 'Refus : CREATED après compensation des succès.')
    c.drawString(327, 19, 'Abandon activé : restitution du stock réservé.')


def saga(c):
    cols = [(92, 'Order'), (270, 'Saga durable'), (452, 'Clavier K8'), (642, 'Écran IPS')]
    for x, label in cols:
        box(c, x - 76, 365, 152, 47, label)
        c.setStrokeColor('#B9C6D6')
        c.setDash(4, 4)
        c.line(x, 360, x, 35)
        c.setDash()
    arrow(c, 92, 336, 270, 336, 'Activation demandée')
    arrow(c, 270, 286, 452, 286, 'Réserver 1 clavier')
    arrow(c, 270, 244, 642, 244, 'Réserver 3 écrans')
    arrow(c, 642, 200, 270, 200, 'Refus : stock disponible = 2', color=ORANGE)
    arrow(c, 452, 156, 270, 156, 'Succès clavier, même s’il arrive après le refus')
    arrow(c, 270, 112, 452, 112, 'Compenser le clavier', color=ORANGE)
    arrow(c, 452, 72, 270, 72, 'Libération confirmée')
    arrow(c, 270, 34, 92, 34, 'Activation rejetée', color=ORANGE)
    c.setFillColor(NAVY)
    c.setFont('ArialReport', 11)
    c.drawString(16, 5, 'Résultat : commande CREATED ; stock clavier restauré ; aucune réservation partielle conservée.')


def cqrs_classes(c):
    rows = [
        (420, 'CustomerAggregate', ['id', 'handle(CreateCustomer / UpdateCustomer)'], 'CustomerView', ['id · name · address · email · phone', 'ownerSubject'], ['CustomerCreated', 'CustomerUpdated']),
        (320, 'CategoryAggregate', ['id', 'handle(CreateCategory)'], 'CategoryView', ['id · name · description'], ['CategoryCreated']),
        (220, 'ProductAggregate', ['id · stockQuantity · state', 'reservations : Map'], 'ProductView', ['id · name · price · categoryId', 'stockQuantity · state'], ['ProductCreated', 'StockReserved / StockReleased']),
        (120, 'OrderAggregate', ['id · customerId · status · total', 'activeActivationId · activationPending'], 'OrderView', ['id · lines · status · total', 'activationPending · activationFailure'], ['OrderCreated / OrderActivated', 'OrderStatusChanged']),
    ]
    for y, agg, fields, view, view_fields, events in rows:
        box(c, 10, y, 245, 85, agg, fields)
        box(c, 440, y, 245, 85, view, view_fields)
        arrow(c, 255, y + 41, 440, y + 41)
        c.setFillColor(NAVY)
        c.setFont('ArialReport', 10.5)
        for i, event in enumerate(events):
            c.drawCentredString(347, y + 64 - i * 43, event)
    box(c, 10, 20, 305, 65, 'OrderStockSaga', ['Reserve / Release · Confirm / Reject'])
    box(c, 375, 20, 310, 65, 'OrderOutbox → OrderCreatedMessage', ['Kafka Streams → WindowResult'])
    arrow(c, 130, 120, 162, 85)
    arrow(c, 562, 120, 530, 85)


draw_diagram('architecture', 750, 565, architecture)
draw_diagram('classes-domaine', 690, 490, domain)
draw_diagram('classes-cqrs', 695, 515, cqrs_classes)
draw_diagram('cycle-commande', 760, 195, lifecycle)
draw_diagram('saga-compensation', 735, 425, saga)


doc = Document()
section = doc.sections[0]
section.page_width = Inches(8.5)
section.page_height = Inches(11)
section.top_margin = Inches(.72)
section.bottom_margin = Inches(.7)
section.left_margin = section.right_margin = Inches(.8)
section.header_distance = section.footer_distance = Inches(.3)
section.different_first_page_header_footer = True
styles = doc.styles
# Remove decorative borders inherited from the bundled base template.
for border in list(styles.element.xpath('.//w:pBdr')):
    border.getparent().remove(border)
for name in ('Normal', 'Body Text'):
    st = styles[name]
    st.font.name = 'Calibri'
    st.font.size = Pt(11)
    st.font.color.rgb = RGBColor.from_string('151515')
    st.paragraph_format.line_spacing = 1.09
    st.paragraph_format.space_after = Pt(7)
for name, size in [('Title', 28), ('Subtitle', 15), ('Heading 1', 18), ('Heading 2', 13), ('Heading 3', 11.5)]:
    st = styles[name]
    st.font.name = 'Calibri'
    st.font.size = Pt(size)
    st.font.color.rgb = RGBColor(0, 0, 0)
    st.font.bold = name != 'Subtitle'
    st.paragraph_format.space_before = Pt(10 if name.startswith('Heading') else 0)
    st.paragraph_format.space_after = Pt(9)
    st.paragraph_format.keep_with_next = True
styles['Caption'].font.name = 'Calibri'
styles['Caption'].font.size = Pt(9.5)
styles['Caption'].font.color.rgb = RGBColor.from_string('3E3E3E')
styles['Caption'].font.italic = True
styles['Caption'].font.bold = False
styles['Caption'].paragraph_format.space_before = Pt(3)
styles['Caption'].paragraph_format.space_after = Pt(9)
styles['Caption'].paragraph_format.keep_with_next = False
styles['Caption'].paragraph_format.line_spacing = 1.02
styles['TOC Heading'].font.name = 'Calibri'
styles['TOC Heading'].font.size = Pt(18)
styles['TOC Heading'].font.color.rgb = RGBColor(0, 0, 0)
styles['TOC Heading'].font.bold = True
doc.core_properties.title = 'Gestion distribuée des commandes — Rapport illustré'
doc.core_properties.subject = 'Examen Systèmes Distribués — CQRS et Event Sourcing'
doc.core_properties.author = 'Mustapha Aarab'
doc.core_properties.keywords = 'SDIA, ENSET, Axon, CQRS, Kafka, Spring, Keycloak'
doc.core_properties.language = 'fr-FR'
settings = doc.settings.element
lang = OxmlElement('w:themeFontLang')
lang.set(qn('w:val'), 'fr-FR')
settings.append(lang)
update = OxmlElement('w:updateFields')
update.set(qn('w:val'), 'true')
settings.append(update)
header = section.header.paragraphs[0]
header.text = 'EXAMEN SYSTÈMES DISTRIBUÉS  ·  MASTER SDIA'
header.runs[0].font.size = Pt(8.5)
footer = section.footer.paragraphs[0]
footer.alignment = WD_ALIGN_PARAGRAPH.RIGHT
footer.add_run('Mustapha Aarab · SDIA     |     ')


def field(paragraph, instruction):
    r = paragraph.add_run()
    begin = OxmlElement('w:fldChar')
    begin.set(qn('w:fldCharType'), 'begin')
    code = OxmlElement('w:instrText')
    code.set(qn('xml:space'), 'preserve')
    code.text = ' ' + instruction + ' '
    sep = OxmlElement('w:fldChar')
    sep.set(qn('w:fldCharType'), 'separate')
    text = OxmlElement('w:t')
    text.text = '1'
    end = OxmlElement('w:fldChar')
    end.set(qn('w:fldCharType'), 'end')
    for el in (begin, code, sep, text, end):
        r._r.append(el)


field(footer, 'PAGE')
footer.add_run(' / ')
field(footer, 'NUMPAGES')
for r in footer.runs:
    r.font.size = Pt(8.5)

md = []
figures = []
listings = []
new_page = False


def page(title, level=1):
    global new_page
    p = doc.add_heading(title, level=level)
    if title == 'Sommaire':
        p.style = styles['TOC Heading']
    p.paragraph_format.page_break_before = True
    md.append('\n' + '#' * (level + 1) + ' ' + title + '\n')
    return p


def h(title):
    doc.add_heading(title, 2)
    md.append('\n### ' + title + '\n')


def p(text, bold_lead=None):
    para = doc.add_paragraph()
    if bold_lead and text.startswith(bold_lead):
        para.add_run(bold_lead).bold = True
        para.add_run(text[len(bold_lead):])
    else:
        para.add_run(text)
    md.append(text + '\n')
    return para


def bullet(text):
    doc.add_paragraph(text, style='List Bullet')
    md.append('- ' + text)


def figure(path, caption, width=6.8, max_height=5.35):
    path = DOCS / path
    with Image.open(path) as im:
        w, hi = im.size
    use_width = min(width, max_height * w / hi)
    para = doc.add_paragraph()
    para.alignment = WD_ALIGN_PARAGRAPH.CENTER
    para.paragraph_format.space_after = Pt(0)
    para.paragraph_format.keep_with_next = True
    para.add_run().add_picture(str(path), width=Inches(use_width))
    label = f'Figure {len(figures) + 1} — {caption}'
    cp = doc.add_paragraph(label, 'Caption')
    cp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    figures.append(label)
    md.append(f'![{caption}]({path.relative_to(DOCS).as_posix()})\n\n*{label}*\n')


def table(headers, rows, widths, center=()):
    t = doc.add_table(rows=1, cols=len(headers))
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    t.autofit = False
    for col, width in zip(t.columns, widths):
        col.width = Inches(width)
    props = t._tbl.tblPr
    borders = OxmlElement('w:tblBorders')
    for side in ('top', 'left', 'bottom', 'right', 'insideH', 'insideV'):
        edge = OxmlElement('w:' + side)
        edge.set(qn('w:val'), 'single')
        edge.set(qn('w:sz'), '4')
        edge.set(qn('w:color'), 'D9D9D9')
        borders.append(edge)
    props.append(borders)
    margins = OxmlElement('w:tblCellMar')
    for side, value in [('top', '80'), ('bottom', '80'), ('left', '100'), ('right', '100')]:
        el = OxmlElement('w:' + side)
        el.set(qn('w:w'), value)
        el.set(qn('w:type'), 'dxa')
        margins.append(el)
    props.append(margins)
    for j, text in enumerate(headers):
        t.rows[0].cells[j].text = text
    repeat = OxmlElement('w:tblHeader')
    t.rows[0]._tr.get_or_add_trPr().append(repeat)
    for values in rows:
        cells = t.add_row().cells
        for j, text in enumerate(values):
            cells[j].text = str(text)
    for i, row in enumerate(t.rows):
        no_split = OxmlElement('w:cantSplit')
        row._tr.get_or_add_trPr().append(no_split)
        for j, cell in enumerate(row.cells):
            cell.width = Inches(widths[j])
            cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
            shade = OxmlElement('w:shd')
            shade.set(qn('w:fill'), '0B2A4A' if i == 0 else ('EDF3FA' if i % 2 else 'FFFFFF'))
            cell._tc.get_or_add_tcPr().append(shade)
            for para in cell.paragraphs:
                para.paragraph_format.space_after = para.paragraph_format.space_before = Pt(0)
                para.paragraph_format.line_spacing = 1.05
                para.alignment = WD_ALIGN_PARAGRAPH.CENTER if j in center else WD_ALIGN_PARAGRAPH.LEFT
                for r in para.runs:
                    r.font.size = Pt(10.5)
                    r.bold = i == 0
                    r.font.color.rgb = RGBColor.from_string('FFFFFF' if i == 0 else '151515')
    doc.add_paragraph().paragraph_format.space_after = Pt(1)
    md.append('| ' + ' | '.join(headers) + ' |')
    md.append('|' + '|'.join('---' for _ in headers) + '|')
    for row in rows:
        md.append('| ' + ' | '.join(str(x).replace('\n', '<br/>') for x in row) + ' |')
    md.append('')


def code(text):
    para = doc.add_paragraph()
    para.paragraph_format.space_before = Pt(4)
    para.paragraph_format.space_after = Pt(10)
    para.paragraph_format.line_spacing = 1.04
    run = para.add_run(text)
    run.font.name = 'Consolas'
    run.font.size = Pt(9.5)
    md.append('```sh\n' + text + '\n```\n')


def listing(text, caption, lang='java'):
    para = doc.add_paragraph()
    para.paragraph_format.space_before = Pt(5)
    para.paragraph_format.space_after = Pt(2)
    para.paragraph_format.line_spacing = 1.02
    para.paragraph_format.keep_together = True
    para.paragraph_format.keep_with_next = True
    pr = para._p.get_or_add_pPr()
    shade = OxmlElement('w:shd')
    shade.set(qn('w:fill'), 'F4F7FB')
    pr.append(shade)
    borders = OxmlElement('w:pBdr')
    for side in ('top', 'left', 'bottom', 'right'):
        edge = OxmlElement('w:' + side)
        edge.set(qn('w:val'), 'single')
        edge.set(qn('w:sz'), '4')
        edge.set(qn('w:space'), '4')
        edge.set(qn('w:color'), 'D4E0EE')
        borders.append(edge)
    pr.append(borders)
    run = para.add_run(text)
    run.font.name = 'Consolas'
    run.font.size = Pt(8.5)
    label = 'Listing ' + str(len(listings) + 1) + ' — ' + caption
    cp = doc.add_paragraph(label, 'Caption')
    cp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    listings.append(label)
    md.append('```' + lang + '\n' + text + '\n```\n\n*' + label + '*\n')


def link(text, url):
    para = doc.add_paragraph()
    hyperlink = OxmlElement('w:hyperlink')
    rel_id = para.part.relate_to(url, 'http://schemas.openxmlformats.org/officeDocument/2006/relationships/hyperlink', is_external=True)
    hyperlink.set(qn('r:id'), rel_id)
    r = OxmlElement('w:r')
    rp = OxmlElement('w:rPr')
    color = OxmlElement('w:color')
    color.set(qn('w:val'), '1E5AA8')
    rp.append(color)
    r.append(rp)
    txt = OxmlElement('w:t')
    txt.text = text
    r.append(txt)
    hyperlink.append(r)
    para._p.append(hyperlink)
    md.append(f'[{text}]({url})\n')


# Cover
for text, size, bold in [
    ('UNIVERSITÉ HASSAN II — UH2C', 12, True),
    ('ENSET Mohammedia / Casablanca', 12, False),
    ('Master SDIA', 16, True),
    ('Systèmes Distribués et Intelligence Artificielle', 11, False),
]:
    para = doc.add_paragraph()
    para.alignment = WD_ALIGN_PARAGRAPH.CENTER
    rr = para.add_run(text)
    rr.font.size = Pt(size)
    rr.bold = bold
    para.paragraph_format.space_after = Pt(8)
sp = doc.add_paragraph()
sp.paragraph_format.space_after = Pt(36)
title = doc.add_paragraph('Gestion distribuée\ndes commandes', 'Title')
title.alignment = WD_ALIGN_PARAGRAPH.CENTER
sub = doc.add_paragraph('Event Sourcing · CQRS · Micro-services', 'Subtitle')
sub.alignment = WD_ALIGN_PARAGRAPH.CENTER
para = doc.add_paragraph('Rapport illustré de réalisation et de validation')
para.alignment = WD_ALIGN_PARAGRAPH.CENTER
para.paragraph_format.space_after = Pt(42)
for text in ['Examen Systèmes Distribués', 'Réalisé par : Mustapha Aarab', 'Enseignant : Pr Mohamed YOUSSFI', '30 novembre 2026']:
    para = doc.add_paragraph(text)
    para.alignment = WD_ALIGN_PARAGRAPH.CENTER
    para.paragraph_format.space_after = Pt(12)
para = doc.add_paragraph('Spring Boot · Axon · Kafka Streams · MySQL · Keycloak · React · Docker')
para.alignment = WD_ALIGN_PARAGRAPH.CENTER
para.paragraph_format.space_before = Pt(36)
para.runs[0].font.size = Pt(10)
md.extend(['# Gestion distribuée des commandes\n', '**Examen Systèmes Distribués — Rapport illustré**\n',
           '**Mustapha Aarab · Master SDIA**<br/>\nENSET Mohammedia / Casablanca · Université Hassan II — UH2C<br/>\nPr Mohamed YOUSSFI · 30 novembre 2026\n',
           '[Version Word](rapport-complet.docx) · [Version PDF](rapport-complet.pdf)\n'])

page('Présentation du projet')
h('Résumé')
p('SDIA Orders est une application de gestion des clients, du catalogue et des commandes. Son architecture sépare le traitement des écritures et les modèles de lecture selon CQRS. Les agrégats métier conservent leur historique sous forme d’événements dans Axon Server ; des projections alimentent les vues MySQL utilisées par les API et l’interface React.')
p('L’activation d’une commande coordonne plusieurs produits au moyen d’une saga persistée. La commande n’est activée qu’après confirmation de toutes les réservations. Un refus déclenche la restitution des réservations déjà acceptées. Les créations de commandes sont ensuite transmises à Kafka par une outbox transactionnelle, puis agrégées dans des fenêtres de cinq secondes par Kafka Streams.')
p('Le système inclut l’authentification Keycloak, les rôles ADMIN et CLIENT, une gateway, la découverte Eureka, un service de configuration et un déploiement Docker Compose. Le rapport décrit la réalisation correspondant aux onze questions techniques et présente les résultats réellement obtenus.')
h('Objectifs et périmètre')
bullet('Mettre en œuvre Event Sourcing et CQRS avec des agrégats, des commandes, des événements et des projections distincts.')
bullet('Préserver les règles de stock et le cycle de vie des commandes malgré des échanges asynchrones entre services.')
bullet('Afficher des indicateurs actualisés en direct et contrôler les accès par rôle et par propriétaire.')
bullet('Fournir un déploiement local reproductible, des tests exécutés et des preuves visuelles lisibles.')
h('Lecture des preuves')
p('Les captures proviennent de l’application et des consoles effectivement exécutées le 30 novembre 2026. Atlas Tech et les produits associés constituent des données fictives de démonstration. Les schémas expliquent la structure du code ; ils sont identifiés séparément des captures d’écran. Les résultats détaillés sont conservés dans docs/verification.md et dans les relevés JSON et texte du dépôt.')
table(['Élément vérifié', 'Résultat observé'], [
    ['Tests Maven', '27 tests ; 0 échec ; 0 erreur'],
    ['Déploiement Compose', '12 conteneurs déclarés healthy'],
    ['Commande illustrée', '1 007,20 MAD ; état final DELIVERED'],
    ['Refus de stock', 'Compensation terminée ; commande conservée CREATED'],
], [2.4, 4.5])

h('Correspondance avec les onze questions')
p('Le tableau ci-dessous situe chaque question du sujet dans le rapport et indique le code correspondant dans le dépôt. Les listings repris dans les sections suivantes sont des extraits réels de ces fichiers, abrégés pour la lecture mais non réécrits.')
table(['Question du sujet', 'Section', 'Code principal dans le dépôt'], [
    ['1. Architecture technique', '1', 'docs/architecture.md'],
    ['2. Diagramme de classe global', '2 et 2.1', 'docs/class-diagram.md ; common/Contracts.java'],
    ['3. Déployer Axon Server / Kafka', '3', 'docker-compose.yml ; infra/mysql/init.sql'],
    ['4. Customer-Service', '4', 'customer-service/src'],
    ['5. Inventory-Service', '5 et 5.1', 'inventory-service/src'],
    ['6. Order-Service', '6 à 6.4', 'order-service/src'],
    ['7. Gateway, Discovery, Config', '7', 'gateway-service/ ; discovery-service/ ; config-service/'],
    ['8. Analytics Kafka Streams 5 s', '8 et 8.1', 'analytics-service/src'],
    ['9. Frontend React', '9 à 9.2', 'frontend/'],
    ['10. OAuth2 / OIDC Keycloak', '10 et 10.1', 'common/ApiSecurity.java ; keycloak/realm-export.json'],
    ['11. docker-compose.yml', '11 et 11.1', 'docker-compose.yml ; Dockerfile de chaque service'],
], [2.45, 1.05, 3.4])
page('Sommaire')
toc = doc.add_paragraph()
field(toc, 'TOC \\o "1-2" \\h \\z \\u')
p('Les onze parties suivent l’ordre du sujet. Les annexes regroupent les commandes de lancement, les principales routes HTTP, les fichiers de preuve et les références techniques.')

page('1. Architecture technique')
p('Le navigateur utilise une interface React et un client OIDC public. Après connexion, ses requêtes REST et SSE passent par Spring Cloud Gateway. Celle-ci valide le JWT et résout les services grâce à Eureka. Customer, Inventory et Order possèdent chacun un côté command et un côté query dans des packages distincts.')
figure('figures/architecture.png', 'Schéma de l’architecture réalisée : accès, services métier, persistance et analytics.', max_height=5.25)
p('Axon Server assure le stockage des événements et les échanges Axon. Les projections métier utilisent MySQL, qui héberge aussi les données techniques de suivi, de saga et d’outbox. Les agrégats n’utilisent pas les entités JPA des vues comme état de référence. Des bases et des utilisateurs séparés sont prévus pour les trois services métier et pour Keycloak.')
p('Le flux analytique part de l’outbox Order vers Kafka, puis Kafka Streams. Il ne remplace pas le journal d’événements Axon. Config Service centralise les paramètres, tandis que le registre Eureka permet la découverte. Cette séparation rend les responsabilités visibles sans imposer une transaction distribuée globale.')

page('2. Modèle de domaine et classes')
p('Un client possède plusieurs commandes. Chaque commande contient au moins une ligne référençant un produit. Un produit appartient à une catégorie. Les références entre services sont transportées comme identifiants ; aucune association JPA ne relie les bases de services différents.')
figure('figures/classes-domaine.png', 'Classes du domaine et cardinalités principales ; les modèles de lecture reprennent les données utiles aux consultations.', max_height=4.85)
h('Conformité du modèle au sujet')
p('Chaque entité demandée par l’énoncé est réalisée avec les attributs attendus. Les quatre états de produit et les six statuts de commande du sujet sont repris sans omission ; les champs supplémentaires servent au contrôle d’accès ou conservent les valeurs historiques.')
table(['Entité', 'Attributs demandés par le sujet', 'Réalisation'], [
    ['Client', 'id, nom, adresse, mail, téléphone', 'CustomerView ; ownerSubject ajouté pour le lien OIDC'],
    ['Catégorie', 'id, nom, description', 'CategoryView'],
    ['Produit', 'id, nom, prix, quantité, état', 'ProductView ; ProductState à quatre valeurs'],
    ['États produit', 'Disponible, Rupture, Production, Abandon', 'AVAILABLE, OUT_OF_STOCK, IN_PRODUCTION, DISCONTINUED'],
    ['Commande', 'id, date, date livraison, adresse, statut', 'OrderView ; total conservé'],
    ['Statuts commande', 'Créé, Activée, Abandonnée, en Préparation, expédiée, livrée', 'CREATED, ACTIVATED, ABANDONED, IN_PREPARATION, SHIPPED, DELIVERED'],
    ['Ligne de commande', 'id, quantité, prix unitaire, remise', 'OrderLineView ; productName et lineTotal figés'],
], [1.35, 2.5, 3.05])
h('Organisation du code')
p('CustomerAggregate, CategoryAggregate, ProductAggregate et OrderAggregate traitent les commandes. Leurs EventSourcingHandler reconstruisent l’état uniquement depuis les événements. Les EventHandler des projections mettent à jour les vues de lecture dans une transaction locale. Le module common contient les contrats immuables et les règles transversales.')
p('Le prix et le libellé du produit sont copiés dans la ligne au moment de la création. La commande garde ainsi son montant historique si le catalogue évolue. Le champ ownerSubject du profil client relie les accès CLIENT au sujet OIDC. Le diagramme détaillé des commandes, événements, DTO, vues et de la saga est fourni dans docs/class-diagram.md.')

page('2.1. Agrégats, contrats et projections', level=2)
p('Le modèle d’implémentation distingue les agrégats Axon et les vues JPA. Les événements alimentent les projections ; ils ne sont pas des entités JPA. Les entrées HTTP sont validées avant l’envoi des commandes immuables définies dans common/Contracts.java.')
figure('figures/classes-cqrs.png', 'Classes d’implémentation CQRS, événements de projection, saga et chaîne analytique.', max_height=5.05)
table(['Agrégat', 'Commandes principales'], [
    ['Customer / Category', 'CreateCustomer, UpdateCustomer ; CreateCategory'],
    ['Product', 'CreateProduct, RestockProduct, ChangeProductState, ReserveProduct, ReleaseProduct'],
    ['Order', 'CreateOrder, RequestOrderActivation, ConfirmOrderActivation, RejectOrderActivation, ChangeOrderStatus'],
], [1.65, 5.25])
p('OrderInput et LineInput décrivent l’entrée HTTP ; Line porte les valeurs historiques de la ligne. CommandReceipt retourne l’identifiant accepté. OrderCreatedMessage transporte eventId, orderId, occurredAt et total vers Kafka ; WindowResult expose start, end, count et total aux consultations analytiques.')

page('3. Infrastructure Axon, Kafka et MySQL')
p('Axon Server 2024.1.4 fonctionne en mode standalone. Son interface est publiée sur le port 8024 et sa connexion gRPC sur 8124. La console montre les connexions des trois services métier qui exécutent les agrégats, projections et gestionnaires de commandes.')
figure('captures/03-axon-server.jpg', 'Console Axon Server : connexions Customer, Inventory et Order sur l’instance locale.', max_height=4.75)
table(['Composant', 'Configuration du projet'], [
    ['Kafka 3.9.1', 'Mode KRaft ; aucun ZooKeeper ; topic orders.created.v1'],
    ['Adresses Kafka', 'localhost:9092 pour l’hôte ; kafka:29092 dans Compose'],
    ['MySQL 8.4.3', 'customer_db, inventory_db, order_db et keycloak_db'],
    ['Durabilité locale', 'Volumes nommés pour MySQL, Axon et Kafka ; Keycloak persiste dans MySQL'],
], [1.65, 5.25])
listing(r'''$ docker compose exec kafka /opt/kafka/bin/kafka-topics.sh \
        --bootstrap-server localhost:29092 --list

__consumer_offsets
__transaction_state
orders.created.v1                                     <- topic métier
sdia-order-analytics-v1-order-windows-changelog       <- état Kafka Streams
sdia-order-analytics-v1-order-windows-repartition
sdia-order-analytics-v1-seen-order-events-changelog   <- magasin de dédoublonnage

$ ... kafka-topics.sh --describe --topic orders.created.v1

Topic: orders.created.v1   PartitionCount: 1   ReplicationFactor: 1
Configs: retention.ms=604800000

$ ... kafka-get-offsets.sh --topic orders.created.v1

orders.created.v1:0:10''', 'Broker Kafka en service : topic métier, topics internes de Kafka Streams et messages publiés.', 'text')
p('Ce relevé a été pris sur le broker en fonctionnement. Le topic orders.created.v1 reçoit les créations transmises par l’outbox ; son offset final de 10 correspond aux dix commandes créées dans l’environnement de démonstration. Les trois topics préfixés sdia-order-analytics-v1 sont créés par Kafka Streams : ils sauvegardent les fenêtres et le magasin de dédoublonnage décrits à la section 8, ce qui rend ces magasins restaurables après un redémarrage.')
p('Les contrôles de santé conditionnent le démarrage des services dépendants. La console Axon indique explicitement que l’authentification et TLS internes sont désactivés dans cette démonstration locale. La protection JWT des API ne remplace pas le durcissement de ces canaux techniques pour un déploiement de production.')

page('4. Customer-Service')
p('Le service reçoit CreateCustomer et UpdateCustomer via CommandGateway. CustomerCreated et CustomerUpdated décrivent les faits persistés ; la projection met à jour customer_view. Les données sont validées à la frontière des commandes, notamment le nom et la forme de l’adresse électronique.')
figure('captures/07-clients.jpg', 'Liste des clients dans l’interface ADMIN ; Atlas Tech sert au scénario illustré.', max_height=4.25)
p('Les deux extraits suivants montrent la séparation effective des deux côtés du micro-service. L’agrégat décide et publie un fait ; il ne touche aucune table. La projection consomme ce fait et met à jour la vue de lecture dans une transaction locale.')
listing(r'''@Aggregate
public class CustomerAggregate {
    @AggregateIdentifier private String id;
    private String name; private String address; private String email; private String phone;

    protected CustomerAggregate() {}

    @CommandHandler                                   // côté commande : décide
    public CustomerAggregate(CreateCustomer cmd) {
        validate(cmd.name(), cmd.address(), cmd.email(), cmd.phone());
        apply(new CustomerCreated(Rules.text(cmd.id(), "Id"), cmd.name(), cmd.address(),
                cmd.email(), cmd.phone(), cmd.ownerSubject()));
    }

    @EventSourcingHandler                             // état reconstruit depuis les événements
    public void on(CustomerCreated event) {
        id = event.id(); name = event.name(); address = event.address();
        email = event.email(); phone = event.phone();
    }

    private static void validate(String name, String address, String email, String phone) {
        Rules.text(name, "Name"); Rules.text(address, "Address"); Rules.text(phone, "Phone");
        Rules.require(Rules.text(email, "Email").matches("[^\\s@]+@[^\\s@]+\\.[^\\s@]+"),
                "Invalid email");
    }
}''', 'Agrégat Customer : validation, publication et reconstruction par événements.', 'java')
listing(r'''@Component @RequiredArgsConstructor @Transactional @ProcessingGroup("customer-projection")
public class CustomerProjection {
    private final CustomerRepository customers;

    @EventHandler                                     // côté query : alimente customer_view
    public void on(CustomerCreated event) {
        CustomerView view = new CustomerView();
        view.setId(event.id()); view.setName(event.name()); view.setAddress(event.address());
        view.setEmail(event.email()); view.setPhone(event.phone());
        view.setOwnerSubject(event.ownerSubject());
        customers.save(view);
    }
}''', 'Projection Customer : mise à jour de la vue de lecture.', 'java')
table(['Opération', 'Route HTTP'], [
    ['Créer / lister', 'POST / GET /api/customers'],
    ['Consulter / modifier', 'GET / PUT /api/customers/{id}'],
    ['Créer / lire son profil', 'POST / GET /api/customers/me'],
], [2.0, 4.9])
p('ADMIN gère les clients. CLIENT crée et consulte son propre profil ; son identifiant est dérivé du sujet du JWT. Un contrôle de propriété interdit la consultation ou la modification d’un profil tiers. Une écriture répond 202 Accepted : l’événement est enregistré, puis la projection devient visible de façon asynchrone.')

page('5. Inventory-Service : catalogue')
p('Inventory regroupe les agrégats Category et Product ainsi que leurs projections. Le catalogue expose le prix, la quantité disponible, la catégorie et l’état du produit. L’interface permet de filtrer les produits par catégorie et de réapprovisionner le stock avec un compte ADMIN.')
figure('captures/08-catalogue-avant.jpg', 'Catalogue avant activation : 12 claviers K8, 2 écrans IPS et 20 souris M2.', max_height=4.25)
table(['État', 'Signification dans le domaine'], [
    ['AVAILABLE', 'Produit disponible à la commande, avec stock positif'],
    ['OUT_OF_STOCK', 'Stock épuisé ; indisponible à la réservation'],
    ['IN_PRODUCTION', 'Produit en production ; non commandable'],
    ['DISCONTINUED', 'Produit retiré du catalogue actif'],
], [1.75, 5.15])
p('Les écritures du catalogue sont réservées à ADMIN. Les deux rôles peuvent consulter les catégories et les produits. La validation empêche un prix négatif et vérifie la cohérence entre stock et état. Les réservations internes passent par les agrégats produits, plutôt que par une mise à jour directe des tables de lecture.')

page('5.1. Réservation et cohérence du stock', level=2)
p('Une réservation porte un identifiant d’activation et une quantité. Axon sérialise les commandes ciblant un même agrégat produit ; la décision de réservation se prend sur son état reconstruit. Une répétition de la même réservation ou de la même libération ne modifie pas une seconde fois le stock.')
figure('captures/11-catalogue-apres.jpg', 'Catalogue après activation réussie de la commande #751CC07E.', max_height=4.25)
table(['Produit', 'Avant', 'Réservé', 'Après'], [
    ['Clavier mécanique K8', '12', '2', '10'],
    ['Écran IPS 24 pouces', '2', '0', '2'],
    ['Souris sans fil M2', '20', '1', '19'],
], [3.6, 1.1, 1.1, 1.1], center=(1, 2, 3))
p('Le stock diminue pendant les réservations de la tentative d’activation ; sa réussite confirme leur maintien. La création seule ne réserve rien. Le scénario de refus présenté plus loin conserve les valeurs 10, 2 et 19 après compensation. Les tests vérifient aussi la protection contre la survente entre commandes distinctes et la restitution exacte de la quantité réservée.')
listing(r'''@CommandHandler
public void handle(ReserveProduct cmd) {
    Rules.require(cmd.quantity() > 0, "Reservation quantity must be positive");
    if (reservations.containsKey(cmd.activationId())) return;      // rejeu : sans effet
    if (released.contains(cmd.activationId()) || state != ProductState.AVAILABLE
            || stockQuantity < cmd.quantity()) {
        apply(new StockReservationRejected(id, cmd.activationId(), cmd.orderId(),
                "Product unavailable or insufficient stock"));
        return;
    }
    apply(new StockReserved(id, cmd.activationId(), cmd.orderId(), cmd.quantity()));
}

@EventSourcingHandler
public void on(StockReserved event) {
    reservations.put(event.activationId(), event.quantity());
    stockQuantity -= event.quantity();
    if (stockQuantity == 0) state = ProductState.OUT_OF_STOCK;
}

@EventSourcingHandler
public void on(StockReleased event) {                              // compensation
    reservations.remove(event.activationId());
    released.add(event.activationId());
    stockQuantity += event.quantity();
    if (state == ProductState.OUT_OF_STOCK && stockQuantity > 0) state = ProductState.AVAILABLE;
}''', 'Agrégat Product : réservation idempotente et restitution du stock.', 'java')
p('La clé activationId rend l’opération idempotente : une réservation déjà enregistrée est ignorée, et une réservation dont la libération est déjà passée est refusée. L’état AVAILABLE ou OUT_OF_STOCK découle du stock recalculé, sans écriture directe dans la table de lecture.')
p('Routes complémentaires : POST /api/products/{id}/restock pour ajouter du stock et PUT /api/products/{id}/state pour changer l’état. Les projections restent consultables via GET /api/products et le filtre categoryId.')

page('6. Order-Service : création et montant')
p('Lors d’une création, Order vérifie l’accès au client et consulte les produits avec le JWT de l’appelant. Le prix est lu dans le catalogue côté serveur. L’entrée API fournit le produit, la quantité et la remise ; elle ne permet pas d’imposer un prix ou un total arbitraire. Chaque produit ne peut apparaître qu’une fois dans une commande.')
table(['Ligne', 'Calcul', 'Montant'], [
    ['2 claviers K8, remise 10 %', '2 × 449 × (1 − 0,10)', '808,20 MAD'],
    ['1 souris M2, sans remise', '1 × 199 × (1 − 0)', '199,00 MAD'],
    ['Total de la commande', '808,20 + 199,00', '1 007,20 MAD'],
], [2.55, 2.85, 1.5], center=(2,))
figure('captures/09-commande-creee.jpg', 'Commande #751CC07E créée pour Atlas Tech ; total calculé de 1 007,20 MAD.', width=6.45, max_height=4.65)
p('La remise est un taux compris entre 0 inclus et 1 exclu dans l’API, affiché en pourcentage dans le formulaire. BigDecimal et un arrondi à deux décimales déterminent le montant de chaque ligne. La date de livraison ne peut précéder la date courante. Après création, la commande est CREATED et peut demander son activation.')

page('6.1. Cycle de vie et activation', level=2)
figure('figures/cycle-commande.png', 'Transitions autorisées du cycle de vie d’une commande.', max_height=1.75)
p('La demande d’activation crée un identifiant de tentative et démarre la saga. activationPending distingue le traitement en cours d’un succès final. La commande devient ACTIVATED seulement lorsque toutes les lignes disposent d’une réservation confirmée. Une activation en cours ne peut pas être abandonnée.')
figure('captures/10-commande-activee.jpg', 'Activation confirmée de #751CC07E ; l’action Préparer devient disponible.', width=6.3, max_height=4.5)
p('Une réponse 202 confirme l’acceptation de la commande technique, pas l’achèvement de tous les échanges distribués. Le frontend recharge la projection et affiche les états d’attente. Les transitions logistiques IN_PREPARATION, SHIPPED puis DELIVERED sont réservées à ADMIN et doivent respecter cet ordre.')

page('6.2. Exécution de la livraison', level=2)
p('La commande illustrée a suivi dans l’interface les étapes activation, préparation, expédition puis livraison. Le détail final conserve les lignes et les prix d’origine. Le badge Livrée et l’absence d’action de transition indiquent que le parcours logistique est terminé.')
figure('captures/12-commande-livree.jpg', 'État final DELIVERED de la commande #751CC07E.', width=6.6, max_height=4.75)
table(['Action', 'Condition métier principale'], [
    ['Activer', 'CREATED ; aucune activation déjà en attente'],
    ['Préparer', 'ACTIVATED ; rôle ADMIN'],
    ['Expédier', 'IN_PREPARATION ; rôle ADMIN'],
    ['Livrer', 'SHIPPED ; rôle ADMIN'],
    ['Abandonner', 'CREATED ou ACTIVATED ; restitution si réservation confirmée'],
], [1.6, 5.3])
listing(r'''@CommandHandler
public void handle(ChangeOrderStatus cmd) {
    Rules.require(!activationPending, "Wait for stock reservation to finish");
    if (cmd.status() == OrderStatus.ABANDONED) {
        Rules.require(status == OrderStatus.CREATED || status == OrderStatus.ACTIVATED,
                "This order can no longer be abandoned");
        apply(new OrderAbandoned(id, activeActivationId, lines));  // déclenche la restitution
        return;
    }
    boolean valid = status == OrderStatus.ACTIVATED && cmd.status() == OrderStatus.IN_PREPARATION
            || status == OrderStatus.IN_PREPARATION && cmd.status() == OrderStatus.SHIPPED
            || status == OrderStatus.SHIPPED && cmd.status() == OrderStatus.DELIVERED;
    Rules.require(valid, "Invalid order status transition: " + status + " -> " + cmd.status());
    apply(new OrderStatusChanged(id, cmd.status()));
}''', 'Agrégat Order : transitions autorisées imposées côté serveur.', 'java')
p('Les boutons reflètent les actions possibles, mais les règles sont également imposées dans l’agrégat et dans les API. Un appel HTTP direct ne peut donc pas sauter la préparation ni accorder à CLIENT une fonction logistique réservée à ADMIN.')

page('6.3. Refus de stock observé', level=2)
p('La seconde commande demande un clavier et trois écrans, alors que seuls deux écrans sont disponibles. Son montant théorique est de 449 + 3 × 1 899 = 6 146,00 MAD. La création est possible ; la disponibilité de toutes les lignes est décidée lors de l’activation par les agrégats produits.')
figure('captures/13-refus-stock.jpg', 'Refus d’activation de #34BE6D75 : stock insuffisant et réservations compensées.', width=6.2, max_height=5.15)
p('Après le refus, la projection indique activationPending = false et renseigne activationFailure. La commande reste CREATED. Le clavier provisoirement réservé a été libéré : le stock observé reste 10 claviers, 2 écrans et 19 souris. L’application évite ainsi une activation partielle de la commande.')
p('Une nouvelle tentative utilise un nouvel identifiant d’activation après correction du stock. Les confirmations tardives d’une ancienne tentative sont ignorées. Le test d’intégration couvre le réapprovisionnement et cette reprise ; les tests de saga couvrent également le cas où un succès arrive après un refus.')

page('6.4. Saga et compensation', level=2)
p('OrderStockSaga est persistée dans la base Order. Elle suit les résultats attendus pour chaque produit et les libérations à confirmer. En cas de rejet, elle attend encore les réponses des autres produits avant de terminer la compensation : une réservation tardivement acceptée doit elle aussi être libérée.')
listing(r'''@Saga @ProcessingGroup("order-stock-saga")
public class OrderStockSaga {
    private String orderId; private String activationId; private String failure;
    private Set<String> pending = new LinkedHashSet<>();
    private Set<String> reserved = new LinkedHashSet<>();
    @Autowired @JsonIgnore private transient CommandGateway commands;

    @StartSaga @SagaEventHandler(associationProperty = "id")
    public void on(OrderActivationRequested event) {
        orderId = event.id(); activationId = event.activationId();
        SagaLifecycle.associateWith("activationId", activationId);
        event.lines().forEach(line -> pending.add(line.productId()));
        for (Line line : event.lines())
            commands.sendAndWait(new ReserveProduct(line.productId(), activationId,
                    orderId, line.quantity()));
    }

    @SagaEventHandler(associationProperty = "activationId")
    public void on(StockReserved event) {
        if (!pending.remove(event.productId())) return;
        reserved.add(event.productId()); finishWhenReady();
    }

    @SagaEventHandler(associationProperty = "activationId")
    public void on(StockReservationRejected event) {
        if (!pending.remove(event.productId())) return;
        failure = event.reason(); finishWhenReady();
    }

    private void finishWhenReady() {
        if (!pending.isEmpty()) return;              // on attend TOUTES les réponses
        if (failure == null) {
            commands.sendAndWait(new ConfirmOrderActivation(orderId, activationId));
        } else {
            for (String productId : reserved)        // compensation des succès, même tardifs
                commands.sendAndWait(new ReleaseProduct(productId, activationId, orderId));
            commands.sendAndWait(new RejectOrderActivation(orderId, activationId, failure));
        }
        SagaLifecycle.end();
    }
}''', 'Saga de stock : coordination des réservations et compensation.', 'java')
figure('figures/saga-compensation.png', 'Séquence explicative du refus : le succès tardif est pris en compte avant la fin de la compensation.', max_height=4.6)
p('Le schéma représente un ordre d’arrivée défavorable pris en charge par les tests. Il explique le mécanisme ; la capture précédente montre le résultat réellement observé du scénario de stock insuffisant. Les clés de réservation rendent les reprises idempotentes en cas de nouvelle livraison d’une commande ou d’un événement.')
p('La saga fournit une coordination métier avec compensation, sans transaction atomique couvrant plusieurs bases. Un abandon après activation restitue les réservations. En revanche, les étapes de préparation et d’expédition ferment cette possibilité dans le périmètre retenu.')

page('7. Configuration, découverte et gateway')
p('Config Service expose config-repo en mode native sur 9999. Eureka reçoit les inscriptions ; la gateway résout les destinations lb://customer-service, lb://inventory-service, lb://order-service et lb://analytics-service. Les services conservent des valeurs locales de repli.')
figure('captures/04-eureka.jpg', 'Eureka : cinq applications enregistrées UP, dont la gateway et les quatre services fonctionnels.', width=6.35, max_height=3.45)
figure('captures/05-swagger-orders.jpg', 'Swagger UI d’Order-Service : commandes, requêtes et autorisation Bearer.', width=6.35, max_height=3.45)
p('Gateway contrôle le JWT et les origines CORS autorisées. Les API directes des services vérifient aussi le jeton. Les spécifications OpenAPI facilitent l’exploration des routes et sont incluses dans les vérifications d’intégration.')

page('8. Analytics avec Kafka Streams')
p('La projection Order écrit l’événement de création dans une outbox au sein de sa transaction MySQL. Un publieur transmet ensuite la ligne vers orders.created.v1 et réessaie en cas d’échec. La livraison de l’outbox est au moins une fois ; eventId permet d’éliminer les répétitions dans le traitement analytique.')
listing(r'''@Component @Transactional @RequiredArgsConstructor @ProcessingGroup("order-projection")
public class OrderProjection {
    @EventHandler
    public void on(OrderCreated event, EventMessage<?> message) throws JsonProcessingException {
        OrderView view = new OrderView();
        /* ... report des lignes, du statut et du total dans la vue de lecture ... */
        orders.save(view);
        if (!outbox.existsById(message.getIdentifier())) {   // MÊME transaction MySQL
            OrderOutbox row = new OrderOutbox();
            row.setEventId(message.getIdentifier());
            row.setCreatedAt(event.orderDate());
            row.setPayload(json.writeValueAsString(new OrderCreatedMessage(
                    message.getIdentifier(), event.id(), event.orderDate(), event.total())));
            outbox.save(row);                                // publie vers Kafka ensuite
        }
    }
}''', 'Outbox transactionnelle : la vue et le message partagent la transaction.', 'java')
listing(r'''public static KTable<Windowed<String>, Totals> build(StreamsBuilder builder, ObjectMapper json) {
    builder.addStateStore(Stores.keyValueStoreBuilder(
            Stores.persistentKeyValueStore(SEEN), Serdes.String(), Serdes.Long()));

    KStream<String, OrderCreatedMessage> input = builder
            .stream(TOPIC, Consumed.with(Serdes.String(), Serdes.String())
                    .withTimestampExtractor((record, partitionTime) ->   // temps d’événement
                            read(json, (String) record.value(), OrderCreatedMessage.class)
                                    .occurredAt().toEpochMilli()))
            .mapValues(value -> read(json, value, OrderCreatedMessage.class));

    return input.transform(Deduplicate::new, SEEN)           // dédoublonnage par eventId
            .groupByKey(Grouped.with(Serdes.String(), serde(json, OrderCreatedMessage.class)))
            .windowedBy(TimeWindows.ofSizeAndGrace(Duration.ofSeconds(5), Duration.ofDays(1)))
            .aggregate(() -> new Totals(0, new BigDecimal("0.00")),
                    (key, event, total) -> new Totals(total.count() + 1,     // nombre
                            total.total().add(event.total())),               // et montant
                    Materialized.<String, Totals, WindowStore<Bytes, byte[]>>as(WINDOWS)
                            .withKeySerde(Serdes.String())
                            .withValueSerde(serde(json, Totals.class))
                            .withRetention(Duration.ofDays(2)).withCachingDisabled());
}''', 'Topologie Kafka Streams : fenêtres de 5 secondes, nombre et total.', 'java')
figure('captures/14-analytics.jpg', 'Analyse en direct alimentée par le flux SSE : nombre et montant des créations par fenêtre de cinq secondes.', max_height=4.25)
table(['Paramètre', 'Valeur ou comportement'], [
    ['Horloge', 'Temps d’événement occurredAt ; fenêtres non chevauchantes de 5 s'],
    ['Agrégats', 'Nombre de créations et somme des montants BigDecimal'],
    ['Traitement Kafka', 'exactly_once_v2 ; magasin de dédoublonnage durable'],
    ['Retard et conservation', 'Grâce de 1 jour ; rétention des fenêtres de 2 jours'],
    ['Affichage', 'REST et SSE authentifiés ; fenêtres récentes provisoires'],
], [1.8, 5.1])
p('Une création supplémentaire de 449,00 MAD a produit dans l’interface une fenêtre contenant 1 commande et 449,00 MAD. Les créations restent comptées si les commandes sont ensuite abandonnées : cet indicateur mesure le flux de création, tandis que le montant du tableau de bord exclut les commandes abandonnées.')

page('8.1. Garanties et interfaces analytiques', level=2)
p('Cette section précise ce que la chaîne analytique garantit réellement, puis les interfaces offertes aux consultations. Elle distingue les garanties du transport Kafka de celles des échanges HTTP et Axon, afin qu’aucune propriété ne soit supposée au-delà de sa portée.')
h('De la projection au navigateur')
p('Le découplage par outbox évite de perdre une publication entre l’écriture de la projection et l’envoi Kafka. Un arrêt après envoi mais avant marquage de la ligne peut toutefois provoquer une répétition ; la clé eventId et le magasin durable de dédoublonnage couvrent ce cas. exactly_once_v2 s’applique au traitement Kafka et ne transforme pas les échanges HTTP ou Axon en transaction globale.')
p('Kafka Streams utilise un state store persistant, restaurable depuis Kafka. Les API de consultation lisent les fenêtres dans ce magasin. Le service n’annonce pas sa disponibilité si le moteur Streams est en erreur ; le navigateur peut distinguer une absence de résultat d’un moteur indisponible.')
table(['Route', 'Données retournées'], [
    ['GET /api/analytics/windows?limit=60', 'Fenêtres, bornes temporelles, nombre et montant ; intervalles vides inclus'],
    ['GET /api/analytics/status', 'État du moteur de traitement'],
    ['GET /api/analytics/stream', 'Flux text/event-stream authentifié, actualisé chaque seconde'],
], [3.35, 3.55])
h('Fenêtres provisoires et événements retardés')
p('Une fenêtre est affectée d’après occurredAt, et non d’après l’heure de réception de la requête HTTP par le dashboard. La grâce d’un jour autorise les arrivées tardives dans cette limite. Les fenêtres récentes peuvent donc évoluer et sont signalées comme provisoires. Les tests vérifient les frontières de cinq secondes, les doublons et une livraison hors ordre dans la période de grâce.')
p('La rétention de deux jours s’applique au magasin des fenêtres. Les identifiants déjà vus sont conservés sans purge dans le magasin de dédoublonnage de cette version ; sa croissance constitue une limite explicite du périmètre pédagogique.')

page('9. Frontend React : accès à l’application')
p('L’interface est développée avec React 18, Vite et TypeScript. La page d’accueil explique la fonction de l’application et oriente l’utilisateur vers Keycloak. Le nom du projet, le contexte Master SDIA et l’identité de l’auteur sont présents dans l’interface.')
figure('captures/01-accueil.jpg', 'Accueil public de SDIA Orders, avant authentification.', max_height=4.3)
h('Identité visuelle et navigation')
p('Les variables CSS centralisent le bleu principal #1E5AA8, le bleu sombre #0B2A4A, l’orange #FF7A00 et le fond clair #F5F8FC. Les statuts utilisent des badges cohérents : création en bleu, activation en orange, expédition et livraison en vert, abandon en rouge.')
p('La navigation donne accès aux clients, au catalogue, aux commandes et à l’analyse en direct selon les droits de l’utilisateur. Les formulaires gardent le focus clavier dans les modales. Les tableaux disposent d’un défilement propre sur les petits écrans ; le menu s’adapte au format mobile.')
p('Une vérification responsive à 390 px a été réalisée pendant la validation initiale, avec navigation et absence de débordement horizontal de la page. Les captures de cette version du rapport documentent les écrans de bureau effectivement enregistrés.')

page('9.1. Tableau de bord de gestion', level=2)
figure('captures/15-dashboard.jpg', 'Vue d’ensemble ADMIN : commandes, montant, activité, stock et dernières commandes.', max_height=4.35)
p('Le tableau de bord rassemble des indicateurs lisibles et des accès directs aux opérations courantes. Lors de la capture, il affiche 10 commandes, un montant de 8 242,20 MAD hors commandes abandonnées et 4 commandes livrées. Ces valeurs proviennent des données présentes dans l’environnement de démonstration, y compris les scénarios de vérification précédents.')
table(['Zone', 'Usage'], [
    ['Indicateurs supérieurs', 'Nombre total, montant hors abandons, commandes en cours et livrées'],
    ['Graphique', 'Nombre en bleu et montant en orange par fenêtre de cinq secondes'],
    ['Stock', 'Produits disponibles, seuil faible ≤ 5 et ruptures'],
    ['Dernières commandes', 'Client, date, montant, statut et accès au détail'],
], [2.0, 4.9])
p('La liste des dernières commandes fait apparaître la commande livrée #751CC07E, la commande refusée #34BE6D75 et la création de 449,00 MAD utilisée pour observer une nouvelle fenêtre analytique.')

page('9.2. Formulaires et retour utilisateur', level=2)
p('La création de commande associe un client, une date, une adresse et une ou plusieurs lignes. L’utilisateur choisit les produits et les quantités, puis voit le calcul du montant. L’API recalcule les prix et les remises côté serveur afin que l’affichage ne constitue pas une source de confiance.')
figure('captures/17-formulaire-commande.jpg', 'Formulaire de création : Atlas Tech, un clavier K8 et total prévisionnel de 449,00 MAD.', width=6.1, max_height=5.05)
p('Les actions déclenchent des notifications de succès ou d’erreur. Pour une écriture CQRS, l’interface distingue l’acceptation de la commande et la mise à jour de la projection. Elle attend le résultat consultable avant de présenter un nouvel état comme acquis. Le détail d’une commande conserve le message d’un refus d’activation et permet une nouvelle tentative lorsque les conditions sont corrigées.')
p('Les jetons sont conservés en mémoire dans le navigateur et renouvelés par le client OIDC. Une actualisation complète peut donc ramener vers l’authentification. Le frontend ne stocke pas un jeton durable dans localStorage.')

page('10. Sécurité OAuth2 et OIDC')
p('Keycloak 26.0.7 fournit le realm sdia, importé depuis keycloak/realm-export.json. Le client public sdia-frontend utilise le flux Authorization Code avec PKCE S256. Le navigateur est redirigé vers Keycloak pour la saisie des identifiants ; l’application ne recueille pas elle-même le mot de passe.')
figure('captures/02-keycloak-login.jpg', 'Page de connexion Keycloak du realm SDIA, atteinte depuis l’application.', max_height=4.25)
h('Validation des jetons')
p('Après connexion, les appels API portent un Bearer JWT. Gateway et services vérifient la signature, l’expiration, l’issuer public http://localhost:8080/realms/sdia et l’audience sdia-api. Dans Compose, les services chargent les clés publiques à partir de l’adresse interne de Keycloak tout en conservant cet issuer public.')
listing(r'''@Bean
JwtDecoder jwtDecoder(@Value("${security.issuer}") String issuer,
                      @Value("${security.jwk-uri}") String jwks) {
    NimbusJwtDecoder decoder = NimbusJwtDecoder.withJwkSetUri(jwks).build();
    decoder.setJwtValidator(new DelegatingOAuth2TokenValidator<>(
            JwtValidators.createDefaultWithIssuer(issuer),       // signature, exp, issuer
            jwt -> jwt.getAudience() != null && jwt.getAudience().contains("sdia-api")
                    ? OAuth2TokenValidatorResult.success()       // audience obligatoire
                    : OAuth2TokenValidatorResult.failure(new OAuth2Error(
                            "invalid_token", "Missing sdia-api audience", null))));
    return decoder;
}

@Bean
JwtAuthenticationConverter jwtAuthenticationConverter() {
    JwtAuthenticationConverter converter = new JwtAuthenticationConverter();
    converter.setJwtGrantedAuthoritiesConverter(jwt -> {
        Map<String, Object> realm = jwt.getClaim("realm_access");
        if (realm == null || !(realm.get("roles") instanceof Collection<?> roles))
            return List.of();
        return roles.stream()                                    // realm_access -> ROLE_*
                .map(role -> new SimpleGrantedAuthority("ROLE_" + role)).toList();
    });
    return converter;
}''', 'Validation du jeton et conversion des rôles du realm en autorités Spring.', 'java')
p('Les règles de rôle interviennent ensuite, puis les contrôles d’appartenance sur les profils et les commandes. Un JWT valide ne donne donc pas accès aux données d’un autre client. Les six tests unitaires de sécurité couvrent un jeton correct, une audience absente ou incorrecte, un issuer incorrect, l’expiration et une signature invalide.')

page('10.1. Rôles et isolation des ressources', level=2)
figure('captures/06-keycloak-roles.jpg', 'Console Keycloak : rôles ADMIN et CLIENT définis dans le realm sdia.', max_height=3.75)
table(['Fonction', 'ADMIN', 'CLIENT'], [
    ['Catalogue : consultation', 'Oui', 'Oui'],
    ['Catalogue : création, stock, état', 'Oui', 'Non'],
    ['Gestion des clients', 'Tous', 'Son profil'],
    ['Création / lecture des commandes', 'Toutes', 'Ses commandes'],
    ['Activation / abandon autorisé', 'Oui', 'Ses commandes'],
    ['Préparation / expédition / livraison', 'Oui', 'Non'],
    ['Analytics', 'Oui', 'Non'],
], [3.75, 1.3, 1.85], center=(1, 2))
p('Deux comptes de démonstration sont prévus : admin / admin, avec ADMIN et CLIENT ; client / client, avec CLIENT. Le client sdia-dev-cli sert uniquement aux tests locaux. Le realm importé et les comptes simplifient la reproduction de l’examen ; leurs mots de passe sont des valeurs de développement.')
p('Les tests d’intégration ont vérifié les refus d’accès anonymes, les rôles, la confidentialité entre clients et les réponses 401 pour les jetons sans audience ou à signature altérée. Le flux SSE est soumis à l’authentification comme les autres interfaces analytiques.')

page('11. Docker Compose et reproductibilité')
p('Le déploiement regroupe douze conteneurs sur un réseau commun. Les sept applications Java et le frontend possèdent des Dockerfile multi-stage. Les images de base sont épinglées par digest ; les healthchecks, les dépendances conditionnées et les limites mémoire organisent leur démarrage.')
listing(r'''x-java-env: &java-env                       # configuration partagée par les 7 services Java
  CONFIG_SERVER_URL: http://config-service:9999
  EUREKA_URL: http://discovery-service:8761/eureka/
  AXON_SERVERS: axonserver:8124
  KAFKA_SERVERS: kafka:29092
  JWT_ISSUER: http://localhost:8080/realms/sdia
  JWT_JWK_URI: http://keycloak:8080/realms/sdia/protocol/openid-connect/certs
services:
  mysql:
    image: mysql:8.4.3
    mem_limit: 640m
    ports: ["127.0.0.1:3306:3306"]          # publication limitée à la machine locale
    volumes:
      - mysql-data:/var/lib/mysql
      - ./infra/mysql/init.sql:/docker-entrypoint-initdb.d/01-init.sql:ro
    healthcheck:
      test: ["CMD-SHELL", "mysqladmin ping -h localhost -p$$MYSQL_ROOT_PASSWORD --silent"]
      interval: 10s
      timeout: 5s
      retries: 30
      start_period: 30s
  order-service:
    build: {context: ., dockerfile: order-service/Dockerfile}
    environment:
      <<: *java-env
      DB_URL: jdbc:mysql://mysql:3306/order_db?serverTimezone=UTC
    depends_on:                             # démarrage ordonné par l’état de santé réel
      <<: *business-dependencies            # config, eureka, mysql, axonserver, keycloak
      customer-service:  {condition: service_healthy}
      inventory-service: {condition: service_healthy}
      kafka:             {condition: service_healthy}
    ports: ["127.0.0.1:8083:8083"]''', 'Extrait de docker-compose.yml : ancres, santé et dépendances ordonnées.', 'yaml')
listing(r'''FROM maven:3.9.11-eclipse-temurin-17@sha256:e4a7ace3dc0d645ed97f8d9ad... AS build
WORKDIR /workspace
COPY . .
RUN --mount=type=cache,target=/root/.m2,sharing=locked mvn -q -DskipTests package

FROM eclipse-temurin:17-jre@sha256:4faa9eaf440514dd4f7ef71fecb92526e13...
WORKDIR /app
COPY --from=build /workspace/order-service/target/order-service-1.0.0-SNAPSHOT.jar app.jar
RUN groupadd --system sdia && useradd --system --gid sdia --home-dir /app sdia \
    && chown -R sdia:sdia /app
USER sdia                                   # exécution sans privilège root
EXPOSE 8083
HEALTHCHECK --interval=20s --timeout=5s --start-period=120s --retries=30 \
    CMD ... GET /actuator/health/readiness ... attend une réponse 200
ENTRYPOINT ["java","-jar","app.jar"]''', 'Dockerfile multi-stage d’Order-Service : digest figé, utilisateur non root, healthcheck.', 'dockerfile')
p('Chaque service Java suit ce même modèle : compilation du réacteur Maven dans une première étape, puis image d’exécution JRE contenant le seul JAR. Les digests figés rendent la reconstruction déterministe et le healthcheck conditionne le démarrage des services qui en dépendent.')
table(['Service', 'Port hôte principal', 'État relevé'], [
    ['frontend', '5173', 'healthy'], ['gateway-service', '8888', 'healthy'],
    ['customer-service', '8081', 'healthy'], ['inventory-service', '8082', 'healthy'],
    ['order-service', '8083', 'healthy'], ['analytics-service', '8084', 'healthy'],
    ['config-service', '9999', 'healthy'], ['discovery-service', '8761', 'healthy'],
    ['keycloak', '8080', 'healthy'], ['axonserver', '8024 / 8124', 'healthy'],
    ['kafka', '9092', 'healthy'], ['mysql', '3306', 'healthy'],
], [3.3, 1.8, 1.8], center=(1, 2))
p('Le relevé docs/container-health.json du 30 novembre 2026 contient les douze états running / healthy. Les ports publiés sont liés à 127.0.0.1. Les données restent dans les volumes nommés lors d’un arrêt par docker compose down ; Keycloak persiste dans sa base MySQL séparée.')
h('Versions utilisées')
table(['Couche', 'Versions du projet'], [
    ['Backend', 'Java 17 ; Spring Boot 3.2.12 ; Spring Cloud 2023.0.3'],
    ['Événements', 'Axon Framework 4.9.4 ; Axon Server 2024.1.4 ; Kafka 3.9.1'],
    ['Données et identité', 'MySQL 8.4.3 ; Keycloak 26.0.7'],
    ['Interface', 'React 18 ; Vite 5 ; TypeScript'],
], [1.75, 5.15])

page('11.1. Validation exécutée', level=2)
p('La validation combine les tests unitaires, la compilation de production du frontend, le déploiement réel et les scénarios d’intégration. Les résultats indiqués ci-dessous proviennent des commandes exécutées sur l’environnement local, et non d’une estimation à partir du code.')
table(['Suite Maven', 'Tests', 'Échecs / erreurs'], [
    ['CustomerAggregate', '3', '0 / 0'], ['ProductAggregate', '6', '0 / 0'],
    ['OrderAggregate', '7', '0 / 0'], ['OrderStockSaga', '3', '0 / 0'],
    ['ApiSecurity', '6', '0 / 0'], ['OrderTopology', '2', '0 / 0'],
    ['TOTAL', '27', '0 / 0'],
], [3.7, 1.2, 2.0], center=(1, 2))
table(['Vérification', 'Résultat observé'], [
    ['mvn -q verify', 'Réussi ; 27 tests'],
    ['npm ci puis npm run build', 'TypeScript et build Vite de production réussis'],
    ['docker compose config --quiet', 'Configuration valide'],
    ['Déploiement complet', '12 conteneurs healthy'],
    ['python scripts/smoke.py --stage all', 'Code retour 0 ; ALL INTEGRATION CHECKS PASSED'],
    ['Parcours navigateur', 'Création, activation, préparation, expédition, livraison et SSE observés'],
], [3.2, 3.7])
listing(r'''$ docker compose ps --format "table {{.Name}}\t{{.Image}}\t{{.Status}}"

NAME                            IMAGE                              STATUS
sdia-exam-analytics-service-1   sdia-exam-analytics-service        Up 2 hours (healthy)
sdia-exam-axonserver-1          axoniq/axonserver:2024.1.4         Up 2 hours (healthy)
sdia-exam-config-service-1      sdia-exam-config-service           Up 2 hours (healthy)
sdia-exam-customer-service-1    sdia-exam-customer-service         Up 2 hours (healthy)
sdia-exam-discovery-service-1   sdia-exam-discovery-service        Up 2 hours (healthy)
sdia-exam-frontend-1            sdia-exam-frontend                 Up 2 hours (healthy)
sdia-exam-gateway-service-1     sdia-exam-gateway-service          Up 2 hours (healthy)
sdia-exam-inventory-service-1   sdia-exam-inventory-service        Up 2 hours (healthy)
sdia-exam-kafka-1               apache/kafka:3.9.1                 Up 2 hours (healthy)
sdia-exam-keycloak-1            quay.io/keycloak/keycloak:26.0.7   Up 2 hours (healthy)
sdia-exam-mysql-1               mysql:8.4.3                        Up 2 hours (healthy)
sdia-exam-order-service-1       sdia-exam-order-service            Up 2 hours (healthy)''', 'Sortie réelle de docker compose ps : les douze conteneurs sont healthy.', 'text')
p('Ce relevé provient de la pile effectivement en service le 30 novembre 2026, après deux heures de fonctionnement continu et après les scénarios illustrés dans ce rapport. Il confirme que les dépendances conditionnées et les healthchecks décrits à la section 11 se vérifient à l’exécution.')
p('Le smoke test couvre les sept spécifications OpenAPI, les clients, le catalogue, les prix, les transitions, la compensation, une nouvelle tentative après réapprovisionnement, l’abandon, les rôles, les fenêtres Kafka et le SSE. Les preuves sont docs/unit-test-results.json, docs/integration-results.txt et docs/verification.md.')
p('Un workflow GitHub Actions est fourni. Aucune réussite de CI distante n’est affirmée sans exécution observée. Le build frontend réussit avec un avertissement de taille de bundle ; son optimisation reste une amélioration possible.')

page('Bilan et limites')
h('Résultats obtenus')
p('La réalisation couvre le périmètre fonctionnel demandé : clients, catégories, produits, commandes et analyse en direct. Le parcours illustré relie une commande de 1 007,20 MAD à ses réservations de stock puis à sa livraison. Le scénario de 6 146,00 MAD démontre le refus de stock insuffisant et le retour à un état cohérent après compensation.')
p('La séparation CQRS est concrète : les commandes produisent les événements, les agrégats se reconstruisent à partir du journal, et les lectures utilisent leurs propres vues MySQL. La saga traite les réponses tardives et les reprises ; l’outbox et le dédoublonnage sécurisent le transfert vers les analytics dans les limites de leurs garanties respectives.')
h('Limites du déploiement pédagogique')
bullet('Les projections sont asynchrones : une écriture acceptée peut précéder la disponibilité de sa vue. Le frontend doit gérer cette cohérence éventuelle.')
bullet('Compose utilise des instances uniques. La présence de volumes et de healthchecks ne constitue pas une architecture à haute disponibilité ni une stratégie complète de sauvegarde.')
bullet('Axon et Kafka restent configurés pour l’usage local, sans sécurité interne de production. Le durcissement doit couvrir TLS, authentification interservices, secrets et exposition réseau.')
bullet('La validation des références client et produit à la création repose sur des appels synchrones. Une indisponibilité de ces services peut empêcher une nouvelle commande.')
bullet('Le magasin des identifiants analytiques ne purge pas ses clés. Une politique de rétention maîtrisée est nécessaire avant un usage de longue durée.')
bullet('Les analytics mesurent des créations de commandes. Ils ne constituent pas un chiffre d’affaires encaissé et ne retranchent pas les abandons ultérieurs.')
h('Perspectives')
p('Les prolongements cohérents seraient la réplication des composants critiques, la sauvegarde et la restauration testées, une observabilité distribuée, la gestion externe des secrets et l’optimisation du frontend. Ces évolutions prolongent la démonstration sans modifier le rôle des agrégats, des projections et de la saga.')
h('Conclusion')
p('Le projet montre comment associer Event Sourcing, CQRS et une coordination par saga à une application utilisable. Les captures et les tests relient les choix d’architecture à des comportements vérifiables : montants calculés côté serveur, transitions contrôlées, stock compensé, accès isolés et fenêtres analytiques actualisées.')

page('Annexe A — Lancement et exploitation locale')
p('Prérequis : Docker Desktop avec Compose ; pour les tests hors Docker, Java 17, Maven 3.9+, Node 22+ et Python 3. Le premier build télécharge les images et dépendances. Le README recommande environ 8 Go de mémoire Docker et 20 Go de disque disponible pour les builds et caches.')
code('git clone https://github.com/mustapha005/-Examen-blan.git\ncd ./-Examen-blan\ndocker compose config --quiet\ndocker compose up --build -d --wait --wait-timeout 900\ndocker compose ps\n# Interface : http://localhost:5173\n# Comptes locaux : admin/admin ; client/client\n# Gateway : http://localhost:8888\npython scripts/smoke.py --stage all\ndocker compose logs --tail 50 order-service analytics-service')
table(['Interface', 'Adresse locale'], [
    ['Application', 'http://localhost:5173'],
    ['Keycloak / realm', 'http://localhost:8080 / sdia'],
    ['Axon Server', 'http://localhost:8024'],
    ['Eureka', 'http://localhost:8761'],
    ['Swagger Order', 'http://localhost:8083/swagger-ui.html'],
    ['Configuration Customer', 'http://localhost:9999/customer-service/default'],
    ['Santé gateway', 'http://localhost:8888/actuator/health'],
], [2.2, 4.7])
p('Arrêt conservant les données : docker compose down. Ne pas exécuter simultanément les JVM locales et les services Compose sur les mêmes ports. Sous Windows, arrêter les seules JVM du projet avant de remplacer leurs JAR par Maven afin d’éviter les verrous de fichiers.')
p('Le realm est importé lors de la première initialisation. Modifier le fichier JSON ne remplace pas automatiquement un realm déjà présent. Les identifiants fournis sont ceux de l’environnement de développement.')

page('Annexe B — API et fichiers utiles')
table(['Domaine', 'Routes principales via la gateway :8888'], [
    ['Clients', 'GET / POST /api/customers\nGET / PUT /api/customers/{id}\nGET / POST /api/customers/me'],
    ['Catégories', 'GET / POST /api/categories\nGET /api/categories/{id}'],
    ['Produits', 'GET / POST /api/products\nGET /api/products/{id}\nPOST /api/products/{id}/restock\nPUT /api/products/{id}/state'],
    ['Commandes', 'GET / POST /api/orders\nGET /api/orders/{id}\nPOST /api/orders/{id}/activate\nPOST /api/orders/{id}/abandon\nPUT /api/orders/{id}/status'],
    ['Analytics', 'GET /api/analytics/windows\nGET /api/analytics/status\nGET /api/analytics/stream'],
], [1.45, 5.45])
p('Les paramètres et schémas exacts sont exposés dans OpenAPI ; requests.http fournit des requêtes exécutables. Les écritures métier renvoient 202 Accepted avec l’identifiant et l’emplacement de la ressource. Les erreurs de validation, d’accès et de transition sont traitées côté serveur.')
table(['Emplacement', 'Contenu'], [
    ['common/', 'Contrats, règles métier, validation JWT et erreurs'],
    ['Services métier', 'Packages command et query ; agrégats, projections et tests'],
    ['order-service/', 'Saga de stock et outbox transactionnelle'],
    ['analytics-service/', 'Topologie Kafka Streams, magasins, REST et SSE'],
    ['docs/', 'Schémas, rapport, captures et relevés de validation'],
    ['scripts/', 'Smoke test d’intégration et collecte des résultats JUnit'],
], [2.0, 4.9])

page('Annexe C — Sources et traçabilité')
p('Le dépôt et les relevés d’exécution constituent les sources primaires de ce rapport. Les versions citées correspondent à celles épinglées dans le projet ; les références ci-dessous permettent de retrouver les concepts et les documentations de cette génération de la pile.')
link('Dépôt du projet — Mustapha Aarab / Examen-blan', 'https://github.com/mustapha005/-Examen-blan')
link('Spring Boot 3.2 — prise en main et prérequis Java', 'https://docs.spring.io/spring-boot/docs/3.2.x/reference/html/getting-started.html')
link('Spring Cloud — projet et compatibilité des versions', 'https://spring.io/projects/spring-cloud/')
link('Axon Framework — intégration Spring Boot', 'https://docs.axoniq.io/axon-framework-reference/development/spring-boot-integration/')
link('Axon Server — déploiement Docker', 'https://docs.axoniq.io/axon-server-installation/developer/docker/')
link('Apache Kafka 3.9 — démarrage KRaft', 'https://kafka.apache.org/39/getting-started/quickstart/')
link('Keycloak 26.0 — documentation serveur', 'https://www.keycloak.org/docs/26.0.0/server_admin/')
h('Preuves présentes dans le dépôt')
p('docs/unit-test-results.json détaille les six suites et les 27 cas exécutés. docs/integration-results.txt conserve la sortie du test complet. docs/container-health.json contient le relevé des douze conteneurs. docs/report-scenario.json conserve l’état final des commandes et produits utilisés pour les captures. Aucun jeton d’accès n’est inclus dans ces fichiers.')
p('Les seize captures réelles figurent dans docs/captures. Les cinq schémas explicatifs figurent dans docs/figures. Les listings numérotés sont des extraits des fichiers cités dans le tableau de correspondance ; ils sont raccourcis par des coupures signalées, sans réécriture du code livré. Les versions Word, PDF et Markdown partagent le contenu source de docs/build-report.py. Les noms abrégés #751CC07E et #34BE6D75 correspondent aux identifiants complets conservés dans le relevé du scénario.')
h('Reproduction du rapport')
p('Le script Python génère les schémas, le Markdown et le document Word à partir des captures enregistrées. Le PDF est exporté depuis Word afin de mettre à jour le sommaire, les champs et la pagination, puis toutes les pages sont rendues en images pour contrôler les figures, les tableaux et les sauts de page.')
p('Auteur : Mustapha Aarab — Master SDIA, ENSET Mohammedia / Casablanca, UH2C. Rapport arrêté au 30 novembre 2026.')

import os
doc.save(Path(os.environ.get('REPORT_DOCX') or (DOCS / 'rapport-complet.docx')))
(DOCS / 'rapport.md').write_text('\n'.join(md).rstrip() + '\n', encoding='utf-8')
print(f'DOCX et Markdown générés ; {len(figures)} figures ({len(figures)-5} captures réelles et 5 schémas) ; {len(listings)} listings.')
