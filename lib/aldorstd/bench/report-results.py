#!/usr/bin/env python3
# report-results.py: Create auditable comparison tables from completed
# competitive.py samples.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Create auditable comparison tables from completed competitive.py samples.

A censored, busy or incomplete provider is never used to invent a speedup.
All raw provider samples remain available in the explicitly selected run root.
"""
from pathlib import Path
import argparse,csv,json,math,re,statistics

def collect(root,required):
    grouped={}
    for path in sorted(root.glob('*/*/*-r*.json')):
        if not re.search(r'-r[0-9]+$',path.stem):continue
        d=json.loads(path.read_text())
        key=(d['name'],d['provider'])
        row=grouped.setdefault(key,dict(name=d['name'],provider=d['provider'],family=d['family'],op=d['op'],bits=d['bits'],yBits=d['yBits'],native64Digits=d['native64Digits'],old16Digits=d['old16Digits'],quotientDigitBound=d.get('quotientDigitBound'),actualQuotientBits=d.get('actualQuotientBits'),iterations=d['iterations'],budget=int(d['argv'][7]),segment=root.name,runs=[],samples=[],metadata=[]))
        row['runs'].append(dict(exit=d['exit'],qualified=d.get('timingQualified',False),path=str(path.relative_to(root)),loadBefore=d['loadBefore'],loadAfter=d['loadAfter']))
        lines=path.with_suffix('.out').read_text().splitlines()
        row['metadata']+=sorted(set(s for s in lines if s.startswith(('META','PLAN','RADIX'))))
        if not d.get('timingQualified')or d['exit']!=0:continue
        for line in lines:
            if not line.startswith('SAMPLE '):continue
            _,_,batch,elapsed,allocated,gc,gcount,gbytes,rss,workspace,objects=line.split()
            n=int(batch);factor=4 if row['family']=='loop'and row['op']>=30 else 1
            row['samples'].append(dict(batch=n,normalizationFactor=factor,ns=int(elapsed)/n/factor,allocatedBytes=int(allocated)/n/factor,collections=int(gc),gmpAllocations=int(gcount)/n/factor,gmpBytes=int(gbytes)/n/factor,peakRSS=int(rss),workspaceDigits=int(workspace),objects=int(objects)/n/factor if int(objects)>=0 else None))
    for row in grouped.values():
        s=row['samples'];times=sorted(v['ns']for v in s)
        row['completed']=len(s)
        row['timeouts']=sum(v['exit']==124 for v in row['runs'])
        row['setupTimeouts']=sum(v['exit']==125 for v in row['runs'])
        row['busy']=sum(not v['qualified']for v in row['runs'])
        row['maxObservedLoad']=max(max(v['loadBefore'][0],v['loadAfter'][0])for v in row['runs'])
        row['complete']=len(s)>=required and not(row['timeouts']or row['setupTimeouts']or row['busy'])
        if times:
            row.update(median_ns=statistics.median(times),min_ns=times[0],max_ns=times[-1],p90_ns=times[math.ceil(.9*len(times))-1])
            for field in ['allocatedBytes','gmpAllocations','gmpBytes','peakRSS','workspaceDigits']:
                row[field]=statistics.median(v[field]for v in s)
            row['collections']=sum(v['collections']for v in s)
            free=[v['ns']for v in s if v['collections']==0]
            row['gcFreeSamples']=len(free);row['gcFreeMedian_ns']=statistics.median(free)if free else None
            objs=[v['objects']for v in s if v['objects']is not None]
            row['objects']=statistics.median(objs)if objs else None
        row['metadata']=sorted(set(row['metadata']))
    return sorted(grouped.values(),key=lambda r:(r['family'],r['op'],r['bits'],r['name'],r['provider']))

def fmt(row):
    if row is None:return '—'
    if row['timeouts']:return '>'+str(row['budget'])+' s batch (budget)'
    if row['setupTimeouts']:return 'setup/validation timeout'
    if not row['complete']:return 'incomplete ('+str(row['completed'])+')'
    n=row['median_ns']
    if n<=0:return 'below clock resolution'
    return ('%.3f ms'%(n/1e6))if n>=1e6 else('%.3f µs'%(n/1e3))if n>=1e3 else('%.2f ns'%n)
def ratio(a,b):
    return '%.2f×'%(a['median_ns']/b['median_ns'])if a and b and a['complete']and b['complete']and a['median_ns']>0 and b['median_ns']>0 else '—'

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('root',type=Path);p.add_argument('--overlay',type=Path,action='append',default=[],help='Later complete segment replaces whole cases, never pools samples');p.add_argument('--allow-incomplete',action='store_true',help='Progress report only: retain incomplete rows with ratios suppressed');p.add_argument('--output',type=Path,required=True);p.add_argument('--samples',type=int,default=5);a=p.parse_args()
    rows=collect(a.root,a.samples);a.output.mkdir(parents=True,exist_ok=True)
    qualification=json.loads((a.root/'load-qualification.json').read_text())if(a.root/'load-qualification.json').exists()else dict(series='quiet-window series',quiet=True,limit=6)
    if qualification['quiet']and any(r['maxObservedLoad']>6 for r in rows):
        qualification.update(quiet=False,series='ambient/provisional: observed load exceeds quiet gate')
    qualification['segments']=[str(a.root)]
    qualification['segmentQualifications']=[dict(path=str(a.root),limit=qualification['limit'],quiet=qualification['quiet'])]
    for overlay in a.overlay:
        extra=collect(overlay,a.samples)
        if not a.allow_incomplete and any(len(r['runs'])<a.samples or any(not v['qualified']for v in r['runs'])for r in extra):raise RuntimeError('Overlay segment is incomplete or busy; do not silently replace cases: '+str(overlay))
        names={r['name']for r in extra};rows=[r for r in rows if r['name']not in names]+extra
        qualification['segments'].append(str(overlay))
        q=overlay/'load-qualification.json'
        oq=json.loads(q.read_text())if q.exists()else dict(quiet=False,limit='unrecorded')
        qualification['segmentQualifications'].append(dict(path=str(overlay),limit=oq['limit'],quiet=oq['quiet']))
        if not oq['quiet']:qualification['quiet']=False
    rows.sort(key=lambda r:(r['family'],r['op'],r['bits'],r['name'],r['provider']))
    limits=list(dict.fromkeys(str(q['limit'])for q in qualification['segmentQualifications']))
    qualification['limit']=limits[0]if len(limits)==1 else'mixed ('+', '.join(limits)+')'
    (a.output/'load-qualification.json').write_text(json.dumps(qualification,indent=2)+'\n')
    (a.output/'samples-summary.json').write_text(json.dumps(rows,indent=2)+'\n')
    fields=['name','provider','family','op','bits','yBits','native64Digits','old16Digits','quotientDigitBound','actualQuotientBits','iterations','budget','segment','complete','completed','timeouts','setupTimeouts','busy','maxObservedLoad','median_ns','min_ns','max_ns','p90_ns','allocatedBytes','objects','gmpAllocations','gmpBytes','collections','gcFreeSamples','gcFreeMedian_ns','peakRSS','workspaceDigits']
    with(a.output/'performance.tsv').open('w')as f:
        w=csv.DictWriter(f,fields,delimiter='\t',extrasaction='ignore',lineterminator='\n');w.writeheader()
        for r in rows:w.writerow({key:r[key]if r.get(key)is not None else'NA'for key in fields})
    lookup={(r['name'],r['provider']):r for r in rows};names=list(dict.fromkeys(r['name']for r in rows))
    text=['# AldorStd measured performance curves','', 'Series: **'+qualification['series']+'**; configured load ceiling '+str(qualification['limit'])+'. '+('Background activity remains a qualification; these are diagnostic comparisons, not quiet-host acceptance results.'if not qualification['quiet']else'The load gate is a coarse screen; it does not prove absence of background activity.'),'', 'Medians of five load-qualified, independently validated rounds. No ratios use censored or incomplete observations. Throughput loops are normalized per one of four independent operations; four-step recurrence time is per call. Public, prepared and conversion boundaries remain separate. GMP fresh and reusable results have distinct columns. `>4 s batch` is a measured execution budget, not a per-operation timing.','']
    for family in list(dict.fromkeys(r['family']for r in rows)):
        text+=['## '+family,'','| Case | Bits | v1.5.1 AxlLib / iint | AldorStd | GMP fresh | GMP reusable / mpn | old / Std | Std / GMP fresh | Std / GMP reusable |','|---|---:|---:|---:|---:|---:|---:|---:|---:|']
        for name in names:
            present=[r for r in rows if r['name']==name]
            if present[0]['family']!=family:continue
            r=lambda provider:lookup.get((name,provider))
            old,std,fresh,reuse=r('historical'),r('standard'),r('gmp-fresh'),r('gmp-mpn')or r('gmp-reuse')
            text.append('| '+' | '.join([name,str(present[0]['bits']),fmt(old),fmt(std),fmt(fresh),fmt(reuse),ratio(old,std),ratio(std,fresh),ratio(std,reuse)])+' |')
            if r('aldorlib'):text.append('| '+name+' AldorLib supplementary nthRoot | '+str(present[0]['bits'])+' | '+fmt(r('aldorlib'))+' | — | — | — | '+ratio(r('aldorlib'),std)+' | — | — |')
        text+=['']
    (a.output/'curves.md').write_text('\n'.join(text).rstrip()+'\n')
    peers=sorted({r['provider']for r in rows if r['provider'].startswith('standard-')},key=lambda name:tuple(int(n)for n in re.findall(r'[0-9]+',name)))
    if peers:
        environment=a.root/'environment.json'
        primaryVersion='primary'
        if environment.exists():
            versionText=json.loads(environment.read_text())['installations']['standard']['version']
            match=re.search(r'Aldor version ([^\s]+)',versionText)
            if match:primaryVersion=match[1]
        compilerText=['# Interleaved compiler comparison','',
          'Same mathematical clients and operands; use environment.json for archive/native compiler identities. '+qualification['series']+'.',
          '', '| Case | Bits | Historical1.5.1 | AldorStd/'+primaryVersion+' | '+' | '.join('AldorStd/'+name.removeprefix('standard-')for name in peers)+' | GMP fresh/mpn/reuse | old/newest | newest/primary | newest/GMP |',
          '|---|---:|---:|---:|'+''.join('---:|'for _ in peers)+'---:|---:|---:|---:|']
        for name in names:
            get=lambda provider:lookup.get((name,provider))
            old,primary=get('historical'),get('standard')
            newest=get(peers[-1]);gmp=get('gmp-mpn')or get('gmp-fresh')or get('gmp-reuse')
            first=next(r for r in rows if r['name']==name)
            compilerText.append('| '+' | '.join([name,str(first['bits']),fmt(old),fmt(primary),*[fmt(get(peer))for peer in peers],fmt(gmp),ratio(old,newest),ratio(newest,primary),ratio(newest,gmp)])+' |')
        (a.output/'compiler-curves.md').write_text('\n'.join(compilerText)+'\n')

    print('Recorded',len(rows),'provider curves;',sum(r['complete']for r in rows),'complete;',sum(r['timeouts']for r in rows),'arithmetic-budget timeouts;',sum(r['setupTimeouts']for r in rows),'whole-process timeouts')
if __name__=='__main__':main()
