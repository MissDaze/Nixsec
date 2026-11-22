#!/usr/bin/env python3
"""Scores submitted machine extractions against the original invoice truth."""
import argparse
import json
from pathlib import Path

FIELDS=['supplier','invoice_number','issue_date','due_date','currency','subtotal_cents','gst_cents','printed_total_cents','arithmetic_mismatch']
FINANCIAL=['subtotal_cents','gst_cents','printed_total_cents']

def read_jsonl(path):
    rows={}
    for n,line in enumerate(Path(path).read_text(encoding='utf8').splitlines(),1):
        if not line.strip():continue
        record=json.loads(line)
        ident=record['document_id']
        if ident in rows:raise ValueError(f'Duplicate document_id {ident} on line {n}')
        rows[ident]=record
    return rows

def normalize(field,value):
    if value is None:return None
    if field in FINANCIAL:
        # Model outputs must be integer cents, not a float-valued amount.
        return value if type(value)==int else None
    if field=='arithmetic_mismatch':return value if type(value)==bool else None
    if not isinstance(value,str):return None
    value=value.strip()
    if field in ['supplier','currency']:return ' '.join(value.casefold().split())
    return value

def score(truth,predictions):
    per_field={k:{'correct':0,'total':0} for k in FIELDS}
    per_case={}
    total=0;doc_pass=0;present=0
    failures=[]
    for ident,t in truth.items():
        total+=1
        p=predictions.get(ident,{})
        if ident in predictions:present+=1
        scenario=t['scenario']; stat=per_case.setdefault(scenario,{'documents':0,'fully_correct':0,'fields_correct':0,'fields_total':0})
        stat['documents']+=1
        all_good=True
        for field in FIELDS:
            correct=normalize(field,p.get(field))==normalize(field,t[field])
            per_field[field]['total']+=1;stat['fields_total']+=1
            if correct:
                per_field[field]['correct']+=1;stat['fields_correct']+=1
            else:
                all_good=False
                failures.append({'document_id':ident,'scenario':scenario,'field':field,'expected':t[field],'actual':p.get(field)})
        if all_good:doc_pass+=1;stat['fully_correct']+=1
    denom=total*len(FIELDS)
    return {'documents_in_ground_truth':total,'documents_submitted':present,
            'field_accuracy':round(sum(s['correct'] for s in per_field.values())/denom,4) if denom else 0,
            'complete_document_accuracy':round(doc_pass/total,4) if total else 0,
            'by_field':{f:dict(**s,accuracy=round(s['correct']/s['total'],4) if s['total'] else 0) for f,s in per_field.items()},
            'by_scenario':{k:dict(**v,field_accuracy=round(v['fields_correct']/v['fields_total'],4),complete_accuracy=round(v['fully_correct']/v['documents'],4)) for k,v in per_case.items()},
            'failures':failures}

if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--truth',required=True);ap.add_argument('--predictions',required=True);ap.add_argument('--out',default='results.json');args=ap.parse_args()
    t=read_jsonl(args.truth);p=read_jsonl(args.predictions)
    extras=set(p)-set(t)
    if extras:raise ValueError(f'Unknown document IDs: {sorted(extras)[:5]}')
    result=score(t,p);Path(args.out).write_text(json.dumps(result,indent=2)+'\n')
    print('Document coverage:',result['documents_submitted'],'/',result['documents_in_ground_truth'])
    print('Field accuracy:',f'{result["field_accuracy"]:.1%}')
    print('Fully correct documents:',f'{result["complete_document_accuracy"]:.1%}')
    print('Saved:',args.out)
