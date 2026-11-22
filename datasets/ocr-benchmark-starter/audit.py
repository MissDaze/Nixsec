#!/usr/bin/env python3
"""Audit internal arithmetic, generated file coverage and printed PDF totals."""
import argparse
import json
from pathlib import Path
import pymupdf

def money(cents):return f'${cents/100:,.2f}'

def audit(dataset):
    records=[json.loads(s) for s in (dataset/'ground_truth.jsonl').read_text().splitlines()]
    assert len(records)==len(set(r['document_id'] for r in records)), 'Duplicate document ids'
    for r in records:
        assert all(ln['quantity']*ln['unit_price_cents']==ln['line_total_cents'] for ln in r['lines']),r['document_id']
        assert r['subtotal_cents']==sum(ln['line_total_cents'] for ln in r['lines']),r['document_id']
        assert r['gst_cents']==r['subtotal_cents']//10,r['document_id']
        assert r['calculated_total_cents']==r['subtotal_cents']+r['gst_cents'],r['document_id']
        assert r['arithmetic_mismatch']==(r['printed_total_cents']!=r['calculated_total_cents']),r['document_id']
        assert (dataset/'scan_images'/r['file']).is_file(),r['document_id']
        pdf=dataset/'pdf_source'/f'{r["document_id"]}.pdf'
        assert pdf.is_file(),r['document_id']
        with pymupdf.open(pdf) as p:
            text=' '.join(page.get_text() for page in p)
        for entry in [r['invoice_number'],r['issue_date'],r['due_date'],money(r['printed_total_cents']),money(r['gst_cents']),money(r['subtotal_cents'])]:
            assert entry in text,(r['document_id'],entry)
    print(f'AUDIT PASS: {len(records)} documents, labels and PDF printed fields')

if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--dataset',default='demo_dataset');args=ap.parse_args()
    audit(Path(args.dataset))
