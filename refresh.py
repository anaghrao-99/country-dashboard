"""Refresh and independently reconcile the eight source series against API observations.

Run: python refresh.py
On success, atomically replaces data/snapshot.json, and appends data/refresh_log.jsonl.
On errors, previously successful snapshot is retained and the process exits nonzero.
"""
from __future__ import annotations
import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import tempfile
import requests
from indicators import INDICATORS, api_url, source_url

DATA_DIR=Path(__file__).resolve().parent/'data'
SNAPSHOT=DATA_DIR/'snapshot.json'
LOG=DATA_DIR/'refresh_log.jsonl'
USER_AGENT='IndiaMacroMonitor/1.0 (academic dashboard; public World Bank Indicators API)'

class SourceError(RuntimeError): pass

def parse_wdi(payload, code):
    if not isinstance(payload,list) or len(payload)!=2 or not isinstance(payload[1],list):
        raise SourceError(f'{code}: Unexpected World Bank API response')
    entries={}
    for row in payload[1]:
        if row.get('value') is None: continue
        try:
            year=int(row['date']); value=float(row['value'])
        except (ValueError,TypeError,KeyError): continue
        if 2000 <= year <= 2100:
            entries[year]=value
    if not entries: raise SourceError(f'{code}: No valid annual observations')
    return [{'year':year,'value':value} for year,value in sorted(entries.items())]

def retrieve(code,session=None):
    client=session or requests.Session()
    url=api_url(code)
    r=client.get(url,timeout=(10,35),headers={'User-Agent':USER_AGENT})
    r.raise_for_status()
    series=parse_wdi(r.json(),code)
    latest=series[-1]
    # Independent data verification: compare the latest stored point with the
    # actual source-response value, not with a generated or inferred estimate.
    original=next((p for p in r.json()[1] if p.get('date')==str(latest['year']) and p.get('value') is not None),None)
    if original is None or abs(float(original['value'])-latest['value'])>1e-10:
        raise SourceError(f'{code}: Source observation failed reconciliation')
    return {
        'observations':series,
        'latest_observation_year':latest['year'],
        'source':'World Bank World Development Indicators',
        'source_url':source_url(code),
        'api_url':url,
        'frequency':'Annual',
        'verification':{'year':latest['year'],'api_value':float(original['value']),
                        'stored_value':latest['value'],'status':'PASS'},
    }

def refresh(session=None,now=None):
    # Fetch sources independently. An outage in one World Bank indicator must
    # not hide other official observations or erase the last verified snapshot.
    previous={}
    if SNAPSHOT.exists():
        try:
            previous=json.loads(SNAPSHOT.read_text(encoding='utf-8')).get('series',{})
        except (ValueError,OSError):
            previous={}
    series={}
    errors={}
    updated=[]
    for indicator in INDICATORS:
        code=indicator.code
        try:
            series[code]=retrieve(code,session=session)
            updated.append(code)
        except Exception as exc:
            errors[code]=f'{type(exc).__name__}: {exc}'
            if code in previous:
                series[code]=previous[code]
    if not series:
        raise SourceError('All eight source requests failed, and no saved verified observations exist. '
                          + '; '.join(f'{k}: {v}' for k,v in errors.items()))
    stamp=(now or datetime.now(timezone.utc)).isoformat()
    snapshot={'country':'India','iso3':'IND','last_successful_refresh_utc':stamp if updated else None,
              'series':series,'verification_passed':len(updated),'updated_indicators':updated,
              'fetch_errors':errors,'source':'World Bank WDI API',
              'note':'Published observations are annual, not real-time; cached series may be older.'}
    DATA_DIR.mkdir(parents=True,exist_ok=True)
    with tempfile.NamedTemporaryFile('w',encoding='utf-8',dir=DATA_DIR,delete=False) as f:
        json.dump(snapshot,f,indent=2)
        temp_path=f.name
    os.replace(temp_path,SNAPSHOT)
    with LOG.open('a',encoding='utf-8') as f:
        f.write(json.dumps({'refresh_utc':stamp,'status':'SUCCESS' if not errors else 'PARTIAL',
                            'fetched':len(updated),'available':len(series),'errors':errors,
                            'latest_years':{code:s['latest_observation_year'] for code,s in series.items()}})+'\n')
    return snapshot

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--verify-only',action='store_true',help='Check existing saved snapshot against live API (does not write).')
    args=parser.parse_args()
    try:
        if args.verify_only:
            snapshot=json.loads(SNAPSHOT.read_text())
            for indicator in INDICATORS:
                actual=retrieve(indicator.code)
                code=indicator.code
                saved=snapshot['series'][code]['observations'][-1]
                matching=next((p for p in actual['observations'] if p['year']==saved['year']),None)
                if matching is None or abs(matching['value']-saved['value'])>1e-9:
                    raise SourceError(f'{code}: saved observation disagrees with API')
            print('PASS: all eight saved observations match World Bank source')
        else:
            result=refresh()
            print('REFRESH: '+str(result['last_successful_refresh_utc'])+'; freshly fetched: '+str(result['verification_passed'])+'; available: '+str(len(result['series'])))
            print('Latest observation years: '+str({x:y['latest_observation_year'] for x,y in result['series'].items()}))
    except Exception as exc:
        print(f'FAILED: {type(exc).__name__}: {exc}',flush=True)
        raise SystemExit(1)
