"""Generate three text-based fictional PDF agreements for the live extraction check."""
from pathlib import Path
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4
from textwrap import wrap
ROOT=Path(__file__).resolve().parent
out=ROOT/'data'/'sample_pdfs';out.mkdir(exist_ok=True)
for name in ('statement_of_work','service_level_agreement','vendor_agreement'):
    source=(ROOT/'data'/'sample_agreements'/f'{name}.txt').read_text(encoding='utf-8')
    c=canvas.Canvas(str(out/f'{name}.pdf'),pagesize=A4)
    c.setTitle(name.replace('_',' ').title()+' (fictional)')
    y=A4[1]-55;c.setFont('Helvetica',12)
    for line in source.splitlines():
        for segment in wrap(line,85) or ['']:
            c.drawString(45,y,segment);y-=19
    c.save()
    print(out/f'{name}.pdf')
