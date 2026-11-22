#!/usr/bin/env python3
"""Deterministic fictional-invoice benchmark generator."""
import argparse
import io
import json
import random
from pathlib import Path

import pymupdf
from PIL import Image, ImageEnhance, ImageFilter, ImageOps
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas

ROOT = Path(__file__).resolve().parent
SUPPLIERS = ["Ironwood Office Supplies", "Lumen Freight Services", "Pinebridge Equipment", "Granite Paper Co", "Saltwater Components", "Alto Industrial Parts", "Juniper Workplace Goods"]
SCENARIOS = ["clean", "blur", "low_contrast", "skew", "noisy", "compression", "incorrect_total", "faded_and_incorrect_total"]


def currency(cents):
    return f"${cents / 100:,.2f}"


def invoice_pdf(path, d, layout):
    c = canvas.Canvas(str(path), pagesize=A4)
    W, H = A4
    dark = colors.HexColor('#142334')
    muted = colors.HexColor('#5A6878')
    if layout == 0:
        c.setFillColor(dark); c.rect(0, H - 124, W, 124, fill=1, stroke=0)
        c.setFillColor(colors.white); c.setFont('Helvetica-Bold', 26); c.drawString(45,H-63,'INVOICE')
        c.setFont('Helvetica', 10); c.drawString(45,H-89,d['supplier'])
        y = H - 166
    elif layout == 1:
        c.setFillColor(colors.HexColor('#13555D')); c.setFont('Helvetica-Bold', 29)
        c.drawString(45,H-69,d['supplier'])
        c.setFillColor(muted); c.setFont('Helvetica-Bold', 17); c.drawRightString(W-45,H-67,'TAX INVOICE')
        c.setStrokeColor(colors.HexColor('#13555D')); c.setLineWidth(3); c.line(45,H-91,W-45,H-91)
        y = H-148
    else:
        c.setFillColor(dark); c.setFont('Helvetica-Bold', 22); c.drawString(48,H-66,'TAX INVOICE')
        c.setFont('Helvetica',11); c.drawString(48,H-89,d['supplier'])
        c.setStrokeColor(colors.lightgrey); c.line(48,H-111,W-48,H-111)
        y = H-148
    c.setFillColor(dark); c.setFont('Helvetica-Bold', 10)
    fields = [ ('Invoice No',d['invoice_number']),('Issue Date',d['issue_date']),('Due Date',d['due_date']),('Currency',d['currency']) ]
    for j, (lab, val) in enumerate(fields):
        row = y - j*28
        c.setFont('Helvetica-Bold',10); c.drawString(48,row,lab + ':')
        c.setFont('Helvetica',10); c.drawString(150,row,val)
    y2 = y-142
    c.setFillColor(colors.HexColor('#F0F3F6')); c.rect(42,y2-14,W-84,32,stroke=0,fill=1)
    c.setFillColor(dark); c.setFont('Helvetica-Bold',10)
    c.drawString(55,y2,'Description'); c.drawRightString(395,y2,'Qty'); c.drawRightString(W-55,y2,'Amount')
    c.setFont('Helvetica',10)
    for j, line in enumerate(d['lines']):
        yy=y2-43-j*36
        c.drawString(55,yy,line['description'])
        c.drawRightString(395,yy,str(line['quantity']))
        c.drawRightString(W-55,yy,currency(line['line_total_cents']))
        c.setStrokeColor(colors.HexColor('#DDE2E6'));c.line(55,yy-12,W-55,yy-12)
    total_y=y2-43-len(d['lines'])*36-20
    for j,(lab,val) in enumerate([('Subtotal',d['subtotal_cents']),('GST (10%)',d['gst_cents']),('TOTAL DUE',d['printed_total_cents'])]):
        yy=total_y-j*31
        c.setFillColor(dark);c.setFont('Helvetica-Bold' if j==2 else 'Helvetica',12 if j==2 else 10)
        c.drawRightString(W-183,yy,lab);c.drawRightString(W-55,yy,currency(val))
    c.setFillColor(muted);c.setFont('Helvetica',9)
    c.drawString(48,95,'Fictional evaluation data. No real supplier, account or payment details.')
    c.drawString(48,79,'The printed total may intentionally differ from the calculated total.')
    c.save()


def degraded(png_bytes, scenario, rng):
    im=Image.open(io.BytesIO(png_bytes)).convert('RGB')
    if scenario in ('blur',):
        im=im.filter(ImageFilter.GaussianBlur(1.25))
    elif scenario in ('low_contrast','faded_and_incorrect_total'):
        im=ImageEnhance.Contrast(im).enhance(0.45)
        im=ImageEnhance.Brightness(im).enhance(1.10)
    elif scenario == 'skew':
        im=im.rotate(rng.choice([-2.0,-1.25,1.25,2.0]),resample=Image.Resampling.BICUBIC,expand=False,fillcolor='white')
    elif scenario == 'noisy':
        # Bounded speckle noise deliberately excludes any hidden label/image data.
        px=im.load();w,h=im.size
        for _ in range((w*h)//270):
            xx=rng.randrange(w); yy=rng.randrange(h)
            col=rng.choice([165,180,205,220,235]);px[xx,yy]=(col,col,col)
    elif scenario == 'compression':
        b=io.BytesIO();im.save(b,format='JPEG',quality=28,subsampling=2);b.seek(0)
        im=Image.open(b).convert('RGB')
    return im


def generate(count, seed, out):
    rng=random.Random(seed)
    for sub in ['pdf_source','scan_images']:(out/sub).mkdir(parents=True,exist_ok=True)
    truths=[]
    for i in range(count):
        n=i+1
        scenario=SCENARIOS[i%len(SCENARIOS)]
        lines=[]
        for j in range(2+(i%3)):
            qty=rng.randint(1,4); unit=rng.randint(150,2400)*10
            lines.append({'description':f'{["Maintenance kit","Notebook pack","Cable assembly","Dispatch fee","Storage case"][j%5]} {j+1}',
                          'quantity':qty,'unit_price_cents':unit,'line_total_cents':qty*unit})
        subtotal=sum(ln['line_total_cents'] for ln in lines)
        gst=subtotal//10
        calculated=subtotal+gst
        incorrect='incorrect_total' in scenario
        printed=calculated+(2700 if incorrect else 0)
        date=f'2026-{(i%12)+1:02d}-{(i%27)+1:02d}'
        due=f'2026-{(i%12)+1:02d}-{(i%27)+2:02d}'
        d={'document_id':f'INV-{n:04d}','file':f'INV-{n:04d}.png',
           'supplier':SUPPLIERS[i%len(SUPPLIERS)],'invoice_number':f'NX-{202600+n:06d}',
           'issue_date':date,'due_date':due,'currency':'AUD','lines':lines,
           'subtotal_cents':subtotal,'gst_cents':gst,'printed_total_cents':printed,
           'calculated_total_cents':calculated,'arithmetic_mismatch':incorrect,
           'scenario':scenario,'layout_id':i%3}
        pdf=out/'pdf_source'/f'INV-{n:04d}.pdf'
        invoice_pdf(pdf,d,i%3)
        with pymupdf.open(pdf) as doc:
            pix=doc[0].get_pixmap(dpi=135,alpha=False)
            png=pix.tobytes('png')
        im=degraded(png,scenario,rng)
        im.save(out/'scan_images'/d['file'],optimize=True)
        truths.append(d)
    with open(out/'ground_truth.jsonl','w',encoding='utf8') as f:
        for d in truths:f.write(json.dumps(d,ensure_ascii=False)+'\n')
    with open(out/'manifest.json','w',encoding='utf8') as f:
        json.dump({'count':count,'seed':seed,'generator':'generate.py','synthetic':True,'tested_medium':'scan_images/*.png','scenarios':SCENARIOS,'fields':['supplier','invoice_number','issue_date','due_date','currency','subtotal_cents','gst_cents','printed_total_cents','arithmetic_mismatch']},f,indent=2)
    print(f'Generated {len(truths)} invoices and images in {out}')

if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--count',type=int,default=30);ap.add_argument('--seed',type=int,default=20261123);ap.add_argument('--out',default='demo_dataset');args=ap.parse_args()
    generate(args.count,args.seed,ROOT/args.out)
