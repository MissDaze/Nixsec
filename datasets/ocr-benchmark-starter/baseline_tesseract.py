#!/usr/bin/env python3
"""A basic, intentionally non-commercial OCR baseline using Tesseract and rules."""
import argparse
import json
import re
from pathlib import Path
import pytesseract
from PIL import Image

FIND={
 'invoice_number':r'Invoice No\s*:?\s*([A-Z0-9-]+)',
 'issue_date':r'Issue Date\s*:?\s*(\d{4}-\d{2}-\d{2})',
 'due_date':r'Due Date\s*:?\s*(\d{4}-\d{2}-\d{2})',
 'currency':r'Currency\s*:?\s*(AUD|USD|EUR)',
 'subtotal_cents':r'Subtotal\s*:?\s*\$?([\d,]+\.\d{2})',
 'gst_cents':r'GST\s*\(?10%\)?\s*:?\s*\$?([\d,]+\.\d{2})',
 'printed_total_cents':r'TOTAL DUE\s*:?\s*\$?([\d,]+\.\d{2})',
}


def parse(text, known_suppliers):
    result={}
    for field,pattern in FIND.items():
        match=re.search(pattern,text,re.IGNORECASE)
        if not match:continue
        raw=match.group(1)
        if field.endswith('_cents'):
            try:result[field]=round(float(raw.replace(',',''))*100)
            except ValueError:continue
        else:result[field]=raw
    for supplier in known_suppliers:
        if supplier.casefold() in text.casefold():result['supplier']=supplier;break
    if all(k in result for k in ['subtotal_cents','gst_cents','printed_total_cents']):
        result['arithmetic_mismatch'] = result['subtotal_cents']+result['gst_cents'] != result['printed_total_cents']
    return result

if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--dataset',default='demo_dataset');ap.add_argument('--limit',type=int,default=0);ap.add_argument('--out',default='baseline_predictions.jsonl');args=ap.parse_args()
    path=Path(args.dataset);truth=[json.loads(x) for x in (path/'ground_truth.jsonl').read_text().splitlines()]
    suppliers=sorted({t['supplier'] for t in truth})
    if args.limit:truth=truth[:args.limit]
    with open(args.out,'w') as f:
        for t in truth:
            im=Image.open(path/'scan_images'/t['file'])
            extracted=pytesseract.image_to_string(im,config='--psm 6')
            result={'document_id':t['document_id'],**parse(extracted,suppliers)}
            f.write(json.dumps(result)+'\n')
    print(f'Saved {len(truth)} actual Tesseract-extracted predictions to {args.out}')
