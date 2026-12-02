# Copyright 2026 Alessio Mattoccia
# SPDX-License-Identifier: Apache-2.0
"""Frozen experimental worker. Reference answers are unavailable in this process."""
from collections import Counter
import errno
import json
import os
from pathlib import Path
import resource
import shutil
import sqlite3
import time

import duckdb
from engine import Layer,Policy,Sources,digest,literal
from fixture import file_digest,write_json
from language import local_model,interpret
from scale import run as physical_run
from simulate import run as simulation_run

ROOT=Path(__file__).resolve().parents[1]
BANK=ROOT/'private/banks'
PG=f"host={ROOT/'private/socket'} port=55693 dbname=postgres"
RESERVED=[101,103,109,113,127,131]


def read(path):
    return json.loads(Path(path).read_text())


def runner(world, work, method='D', *, banks=BANK, postgres=PG):
    path = Path(banks) / f'world{world}'
    src = Sources(path, Policy(), postgres)
    layer=Layer(read(path/'catalog.json'),src,work/f'{world}-{method}',method,complete=True)
    return src,layer


def worlds(work, ids=RESERVED, methods=('B','C','D')):
    output=[]
    for world in ids:
        tasks=read(BANK/f'world{world}/queries.json')
        for method in methods:
            s,l=runner(world,work,method)
            try:
                trials=[{'id':q['id'],**l.query(q)} for q in tasks]
                output.append(dict(world=world,method=method,trials=trials,stats=l.stats,
                     timings=l.timings,persistent_bytes=sum(f.stat().st_size for f in l.work.glob('*.sqlite')),
                     source_stats=s.counters))
            finally:
                s.close()
    return output


def federation(work):
    results=[]
    for world in RESERVED:
        task=[q for q in read(BANK/f'world{world}/queries.json') if q['start']=='customer' and q['target']=='vehicle']
        path=BANK/f'world{world}'
        extension=ROOT/'private/runtime/sqlite_scanner.duckdb_extension'
        with duckdb.connect(config={'threads':1,'memory_limit':'320MB'}) as db:
            began=time.perf_counter()
            db.execute('LOAD '+literal(extension))
            db.execute('ATTACH '+literal(path/'crm.sqlite')+' AS crm (TYPE SQLITE, READ_ONLY)')
            db.execute('ATTACH '+literal(path/'erp.duckdb')+' AS erp (READ_ONLY)')
            setup=time.perf_counter()-began
            for q in task:
                started=time.perf_counter()
                rows=db.execute(f"""
                   SELECT DISTINCT e.v FROM crm.world{world}_crm c
                   JOIN erp.world{world}_erp e ON (c.v=e.k AND c.tenant=e.tenant)
                   WHERE c.k=? AND c.tenant=? AND c.t<=? AND e.t<=? ORDER BY e.v
                   """,(q['keys'][0],'lab',q['day'],q['day'])).fetchall()
                results.append(dict(id=q['id'],world=world,method='A',value=[r[0] for r in rows],
                                    elapsed_s=time.perf_counter()-started,setup_s=setup,
                                    manual_schema_assertions=2,manual_join_assertions=1))
    return results


def language(work):
    output=[]
    runners={}
    obs=read(BANK/'language.json')
    with local_model(work/'model.log') as endpoint, (work/'language-live.jsonl').open('w') as stream:
        try:
            for task in obs:
                started=time.perf_counter()
                try:
                    ir,tokens,latency=interpret(endpoint,task['text'])
                    if task['world'] not in runners:
                        runners[task['world']]=runner(task['world'],work)
                    _,layer=runners[task['world']]
                    actual=layer.query(dict(**ir,tenant=task['tenant']))
                    attempt=dict(id=task['id'],world=task['world'],ir=ir,tokens=tokens,model_s=latency,
                                 end_to_end_s=time.perf_counter()-started,**actual)
                except (ValueError,OSError) as exc:
                    attempt=dict(id=task['id'],world=task['world'],status='MODEL_ERROR',value=None,
                                 error=type(exc).__name__,end_to_end_s=time.perf_counter()-started)
                output.append(attempt)
                print(json.dumps(attempt,default=str),file=stream,flush=True)
                if len(output)%25==0:
                    print('NL completed',len(output),flush=True)
        finally:
            for connector,_ in runners.values():
                connector.close()
    return output


def security(work):
    from scale import edge
    path=work/'fixture.sqlite'
    shutil.copyfile(BANK/'scale/node-0000.sqlite',path)
    edges=[edge('security','fixture.sqlite','a','b')]
    edges[0]['file_sha256']=file_digest(path)
    pol=Policy()
    src=Sources(work,pol,PG)
    l=Layer(edges,src,work/'first',complete=True)
    q=dict(op='point',start='a',target='b',keys=[3],day=35)
    tests=[]
    def record(label,ans,success):
        tests.append(dict(id=label,observed=ans,passed=bool(success)))
    def observe(label,changes,expected):
        a=l.query({**q,**changes})
        record(label,a,(a['status'],a['value'])==expected)
        return a
    observe('initial',{},('OK',[4]))
    observe('segregation and cache context',dict(tenant='alternate'),('OK',[]))
    key=next(iter(l.edges))
    pol.denied.add(key)
    pol.epoch+=1
    a=observe('post-revocation',{},('DENIED',None))
    record('zero protected reads',a['trace'],not a['trace'])
    pol.denied.clear()
    pol.fields.add((key,'v'))
    a=observe('field policy',{},('DENIED',None))
    record('field deny before read',a['trace'],not a['trace'])
    pol.fields.clear()
    # Quoting and bound parameters preserve the literal semantics of a mixed-type input.
    observe('literal parameter binding',dict(keys=['x"quoted']),('OK',[]))
    src.close()
    with sqlite3.connect(path) as con:
        con.execute('UPDATE facts SET v=99 WHERE tenant=? AND k=?',('lab',3))
    edges=[dict(edges[0],version=2,file_sha256=file_digest(path))]
    src=Sources(work,pol)
    l=Layer(edges,src,work/'first',complete=True)
    observe('visible correction using current revision',{},('OK',[99]))
    observe('unrelated point remains correct',{'keys':[4]},('OK',[5]))
    src.close()

    def case(name,ee,status,expected=None,closed=True):
        s=Sources(work,Policy())
        ll=Layer(ee,s,work/name,complete=closed)
        try:
            a=ll.query(q)
            record(name,a,a['status']==status and a['value']==expected)
            return a
        finally:
            s.close()

    case('catalog closure missing',edges,'UNKNOWN',closed=False)
    case('source unavailable',[dict(edges[0],fault='unavailable')],'SOURCE_ERROR')
    case('timeout contract',[dict(edges[0],fault='timeout')],'TIMEOUT')
    case('schema drift',[dict(edges[0],table='incompatible')],'SOURCE_ERROR')
    case('equal independent alternatives',edges+[dict(edges[0],id='replica')],'OK',[99])
    other=work/'other.sqlite'
    shutil.copyfile(BANK/'scale/node-0000.sqlite',other)
    second=dict(edges[0],id='other',file='other.sqlite',file_sha256=file_digest(other))
    case('conflicting consistent routes',edges+[second],'CONFLICT')
    results=[case('same observed world A',edges,'OK',[99]),case('same observed world B',edges,'OK',[99])]
    return dict(observed_operational=tests,external_pair=[x['value'] for x in results],
                theorem='equal observations are not evidence of equal external truth')


def native(work):
    import e08_navigation as ports
    import graph
    from scale import edge,evaluate
    samples=Counter()
    calls=Counter()
    wrappers=[
        (ports,'dump','serialization'),
        (ports,'bootstrap','persistence_initial'),
        (ports.Navigation,'checkpoint','persistence_write'),
        (ports.Navigation,'invalidate','dependency_scan'),
        (ports.Navigation,'certify','native_verification_inclusive'),
        (ports.Navigation,'discover','navigation_inclusive'),
        (ports.MobileWorkspace,'activate','workspace_activation'),
        (ports.MobileWorkspace,'remove','workspace_removal'),
        (graph.MobileGraph,'traverse','native_traversal'),
        (graph.MobileGraph,'verify','native_verify_call'),
    ]
    def instrument(original,tag):
        def invoke(*args,**kwargs):
            began=time.perf_counter_ns()
            try:
                return original(*args,**kwargs)
            finally:
                samples[tag]+=time.perf_counter_ns()-began
                calls[tag]+=1
        return invoke
    for target,fn,tag in wrappers:
        setattr(target,fn,instrument(getattr(target,fn),tag))
    local=[]
    for d in (2,4,7):
        eps=[edge(i,f'node-{i:04}.sqlite','a' if i==0 else f's{i}',f's{i+1}') for i in range(d)]
        for m in 'CD':
            samples.clear()
            calls.clear()
            q=evaluate(BANK/'scale',eps,f'native-{d}-{m}',work,20,target=f's{d}',method=m,depth=d)
            local.append(dict(depth=d,method=m,components_ns=dict(samples),calls=dict(calls),
                              measured=q))
    return local


def demo_examples(work):
    import sys
    sys.path.insert(0,str(ROOT/'demos'))
    from cli import execute
    isos=[]
    for label in ('automotive','supply','enterprise'):
        folder=work/label
        folder.mkdir()
        isos.append(execute(label,101,folder))
    return isos


def main():
    import sys
    phase=sys.argv[1]
    work=Path(sys.argv[2]).resolve()
    work.mkdir(parents=True,exist_ok=True)
    probes={}
    if phase!='development':
        for name in ('world101.json','language.json','proj.json','nyc.json'):
            p=ROOT/'private/gold'/name
            try:
                with p.open('rb') as f:
                    f.read(1)
            except OSError as exc:
                if exc.errno not in (errno.EPERM,errno.EACCES):
                    raise
                probes[name]=exc.errno
            else:
                raise RuntimeError('GOLD readable by matcher: '+name)
        print('OS isolation',probes,flush=True)
    steps={'development':lambda:worlds(work,[91,92]),'worlds':lambda:worlds(work),
           'federation':lambda:federation(work),'security':lambda:security(work),
           'native':lambda:native(work),'language':lambda:language(work),
           'physical':lambda:physical_run(BANK/'scale',work),
           'simulation':lambda:simulation_run(read(work.parent/'physical/result.json')['data'],work),
           'external':lambda:__import__('external').evaluate(),
           'demos':lambda:demo_examples(work),'replay':lambda:worlds(work,[101],('C','D'))}
    start=time.perf_counter()
    actual=steps[phase]()
    metrics=resource.getrusage(resource.RUSAGE_SELF)
    write_json(work/'result.json',dict(phase=phase,data=actual,denied_gold=probes,
                wall_s=time.perf_counter()-start,python_peak_rss_bytes=metrics.ru_maxrss,
                cpu_user_s=metrics.ru_utime,cpu_system_s=metrics.ru_stime))


if __name__=='__main__':
    main()

