from io import BytesIO
from pathlib import Path
from html import escape
from datetime import datetime, timezone
from reportlab.pdfgen import canvas
from reportlab.platypus import SimpleDocTemplate,Paragraph,Spacer,Table,TableStyle,HRFlowable,KeepTogether
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet,ParagraphStyle
from reportlab.lib.enums import TA_LEFT
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from .presentation import presentation,md
ROOT=Path(__file__).parent
for name,file in [('Sentinel','DejaVuSans.ttf'),('SentinelBold','DejaVuSans-Bold.ttf')]:
    if name not in pdfmetrics.getRegisteredFontNames():pdfmetrics.registerFont(TTFont(name,str(ROOT/'assets'/file)))
pdfmetrics.registerFontFamily('Sentinel',normal='Sentinel',bold='SentinelBold',italic='Sentinel',boldItalic='SentinelBold')
STATUS={'completed':'Completada','awaiting_approval':'Requiere aprobación','running':'En ejecución','failed':'Fallida','interrupted':'Interrumpida','rejected':'Rechazada','queued':'En cola'}
def inline(tokens):
    out=[]
    for t in tokens or []:
        if t.type=='text':out.append(escape(t.content))
        elif t.type in ('softbreak','hardbreak'):out.append('<br/>')
        elif t.type=='strong_open':out.append('<b>')
        elif t.type=='strong_close':out.append('</b>')
        elif t.type=='em_open':out.append('<i>')
        elif t.type=='em_close':out.append('</i>')
        elif t.type=='code_inline':out.append('<font color="#0e7490">'+escape(t.content)+'</font>')
        elif t.type=='image':out.append(escape(t.content))
    return ''.join(out)
def pdf_report(run):
    out=BytesIO();s=run.state;data=presentation(s)
    styles=getSampleStyleSheet()
    styles.add(ParagraphStyle(name='BodyS',fontName='Sentinel',fontSize=9,leading=14,textColor=colors.HexColor('#334155'),spaceAfter=7,splitLongWords=True))
    styles.add(ParagraphStyle(name='TitleS',fontName='SentinelBold',fontSize=24,leading=30,textColor=colors.HexColor('#0f172a'),spaceAfter=8))
    styles.add(ParagraphStyle(name='H1S',parent=styles['BodyS'],fontName='SentinelBold',fontSize=13,leading=19,spaceBefore=14,spaceAfter=8,textColor=colors.HexColor('#0e7490'),keepWithNext=True))
    styles.add(ParagraphStyle(name='H2S',parent=styles['H1S'],fontSize=10.5,leading=16))
    styles.add(ParagraphStyle(name='BulletS',parent=styles['BodyS'],leftIndent=13,firstLineIndent=-9,spaceAfter=5))
    styles.add(ParagraphStyle(name='SmallS',parent=styles['BodyS'],fontSize=8,leading=12,textColor=colors.HexColor('#64748b')))
    def p(text,style='BodyS'):return Paragraph(text,styles[style])
    story=[p('NOVAMARKET / OPERACIONES','SmallS'),p('Informe de investigación','TitleS'),p(escape(run.objective)),Spacer(1,10)]
    created=str(run.created_at).replace('T',' ')[:19]
    rows=[['INVESTIGACIÓN','ESTADO','FECHA DE CREACIÓN'],[run.id[:8],STATUS.get(run.status,run.status),created]]
    table=Table([[p(escape(str(c)),'SmallS' if i==0 else 'BodyS') for c in row] for i,row in enumerate(rows)],colWidths=[145,145,205])
    table.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,-1),colors.HexColor('#f1f5f9')),('TOPPADDING',(0,0),(-1,-1),9),('BOTTOMPADDING',(0,0),(-1,-1),7),('LEFTPADDING',(0,0),(-1,-1),12),('VALIGN',(0,0),(-1,-1),'TOP')]))
    story += [table,Spacer(1,15),p('Alcance','H2S'),p(escape(', '.join(s.get('order_ids',[])))),p('Resumen operativo','H1S')]
    if s.get('results') is not None:
        c=data['counts'];story.append(p(f"<b>{c['recovered']}</b> recuperados y verificados &nbsp; / &nbsp; <b>{c['escalated']}</b> escalados &nbsp; / &nbsp; <b>{c['already_resolved']}</b> ya resueltos"))
    else:story.append(p('Investigación sin resultados operativos definitivos.'))
    if s.get('error'):story.append(p(escape(s['error'])))
    story += [p('Diagnóstico','H1S')]
    text=data['diagnosis'] or 'Todavía no hay un diagnóstico disponible para esta investigación.'
    tokens=md.parse(text); heading=None;bullet=False
    for t in tokens:
        if t.type=='heading_open':heading='H1S' if t.tag in ('h1','h2') else 'H2S'
        elif t.type=='list_item_open':bullet=True
        elif t.type=='inline':
            story.append(p(('• ' if bullet and not heading else '')+inline(t.children),heading or ('BulletS' if bullet else 'BodyS')));heading=None;bullet=False
        elif t.type in ('fence','code_block'):story.append(p(escape(t.content).replace('\n','<br/>')))
    story += [KeepTogether([Spacer(1,10),HRFlowable(width='100%',color=colors.HexColor('#e2e8f0')),Spacer(1,9),p('Entorno simulado. NovaMarket es una empresa ficticia. El diagnóstico de IA debe contrastarse con los registros operativos. Este documento refleja el estado guardado de la investigación.','SmallS')])]
    def page(c,doc):
        c.saveState();c.setFont('SentinelBold',9);c.setFillColor(colors.HexColor('#0e7490'));c.drawString(50,810,'SENTINEL')
        c.setFont('Sentinel',8);c.setFillColor(colors.HexColor('#64748b'));c.drawRightString(545,810,'AI OPERATIONS AGENT')
        c.line(50,800,545,800);c.drawString(50,30,'NovaMarket · Informe operativo');c.drawRightString(545,30,f'Página {doc.page}');c.restoreState()
    doc=SimpleDocTemplate(out,pagesize=(595.28,841.89),leftMargin=50,rightMargin=50,topMargin=60,bottomMargin=50,title='SENTINEL - Investigación '+run.id[:8],author='NovaMarket / SENTINEL')
    doc.build(story,onFirstPage=page,onLaterPages=page)
    return out.getvalue()
