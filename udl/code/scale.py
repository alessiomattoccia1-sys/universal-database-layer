# Copyright 2026 Alessio Mattoccia
# SPDX-License-Identifier: Apache-2.0
"""Physical catalog and allocation sweeps."""
import json
from pathlib import Path
import statistics
import time
from engine import Layer, Sources, Policy, digest
from fixture import COUNTS,VOLUMES,write_json


def sample(values):
    seq=sorted(values)
    def p(x):
        return seq[round((len(seq)-1)*x)] if seq else None
    return dict(n=len(seq),p50=p(.5),p95=p(.95),p99=p(.99))


def edge(i,file,src,dst,accepted=True):
    return dict(id=str(i),source_type=src,target_type=dst,engine='sqlite',file=file,
                table='facts',version=1,file_sha256=digest(['me01-scale',file]),
                state='declared' if accepted else 'candidate')


def evaluate(root, edges, label, work, reps, scan=False, target='b',method='D',depth=1):
    sources=Sources(root,Policy())
    layer=Layer(edges,sources,work/label,method,complete=True)
    records=[]
    try:
        for i in range(reps):
            a=dict(op='point',start='a',target=target,day=10,keys=[i+2])
            observed=layer.query(a)
            known=i+2+sum(int(x['file'][5:9])%8+1 if x['file'].startswith('node-') else 7
                          for x in edges[:depth])
            observed['oracle_correct']=observed['status']=='OK' and observed['value']==[known]
            records.append(observed)
        spread=[]
        if scan:
            for _ in range(3):
                result=layer.query(dict(op='scan',start='a',target='b',day=10,keys=None))
                n=int(edges[0]['file'][5:].split('.')[0])
                result['oracle_correct']=result['status']=='OK' and list(result['value'])==[n,n*1800]
                spread.append(result)
    finally:
        sources.close()
    s_time=lambda q:sum(t['elapsed_s'] for t in q['trace'])
    return dict(catalog_entries=len(edges),declared=len(layer.edges),runs=records,scans=spread,
                measured_s=layer.timings,source_stats=sources.counters,native_counters=layer.stats,
                point_end_to_end=sample([q['elapsed_s'] for q in records]),
                point_layer=sample([max(0,q['elapsed_s']-s_time(q)) for q in records]),
                point_sources=sample([s_time(q) for q in records]),
                scan_sources=sample([s_time(q) for q in spread]),
                persistent_bytes=sum(x.stat().st_size for x in (work/label).glob('*.sqlite')))


def run(root, work):
    root,work=Path(root),Path(work)
    banks={}
    for count in COUNTS:
        eps=[edge(0,'node-0000.sqlite','a','b')]
        eps.extend(edge(i,f'node-{i:04}.sqlite','a','alternate_'+str(i%16),False) for i in range(1,count))
        banks[f'catalog-{count}']=dict(physical_bytes=sum((root/e['file']).stat().st_size for e in eps),
            physical_databases=count,axis='source count',**evaluate(root,eps,f'catalog-{count}',work,36))
        print('physical catalog',count,flush=True)
    for count in VOLUMES:
        f=f'bulk-{count}.sqlite'
        eps=[edge(0,f,'a','b')]
        banks[f'volume-{count}']=dict(physical_bytes=(root/f).stat().st_size,physical_databases=1,axis='volume',
            records=count,**evaluate(root,eps,f'volume-{count}',work,72,scan=True))
        print('physical volume',count,flush=True)
    for depth in (2,4,7):
        eps=[edge(i,f'node-{i:04}.sqlite','a' if i==0 else f's{i}',f's{i+1}') for i in range(depth)]
        for engine in ('C','D'):
            label=f'depth-{depth}-{engine}'
            banks[label]=dict(physical_databases=depth,axis='depth',depth=depth,
                 **evaluate(root,eps,label,work,24,target=f's{depth}',method=engine,depth=depth))
    return banks

