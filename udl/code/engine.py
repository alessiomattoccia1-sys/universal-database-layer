# Copyright 2026 Alessio Mattoccia
# SPDX-License-Identifier: Apache-2.0
"""UDL orchestration over conventional or authorized native navigation."""
from collections import Counter, defaultdict, deque
from contextlib import closing
from dataclasses import dataclass, field
import hashlib
import json
from pathlib import Path
import re
import sqlite3
import time
from types import SimpleNamespace

import duckdb
from udl_navigation import navigation_for


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, default=str).encode()).hexdigest()


def ident(name):
    if not re.fullmatch(r"[a-zA-Z_][a-zA-Z_0-9]*", name):
        raise ValueError("identifier outside catalog grammar")
    return '"'+name+'"'


def literal(s):
    return "'"+str(s).replace("'", "''")+"'"


@dataclass
class Policy:
    epoch: int = 0
    denied: set = field(default_factory=set)
    fields: set = field(default_factory=set)

    def verify(self, edge, tenant):
        if tenant not in {'lab','alternate'} or edge['id'] in self.denied:
            raise PermissionError(edge['id'])
        if (edge['id'], 'v') in self.fields:
            raise PermissionError(edge['id']+':v')


class Sources:
    def __init__(self, base, policy, pg=None, virtual=None):
        self.base, self.policy, self.pg, self.virtual = Path(base), policy, pg, virtual
        self.connections = {}
        self.counters = Counter()
        self.trace = []

    def close(self):
        for conn in self.connections.values():
            conn.close()

    def connect(self, edge):
        engine, filename = edge['engine'], edge['file']
        key=(engine,filename)
        if key in self.connections:
            return self.connections[key]
        path=self.base/filename
        if engine=='sqlite':
            con=sqlite3.connect(path.resolve().as_uri()+'?mode=ro', uri=True)
            con.execute('PRAGMA query_only=ON')
        elif engine=='postgres':
            import psycopg
            con=psycopg.connect(self.pg, autocommit=True, options='-c default_transaction_read_only=on')
        elif engine=='duckdb':
            con=duckdb.connect(str(path), read_only=True, config={'threads':1,'memory_limit':'320MB'})
        else:
            con=duckdb.connect(config={'threads':1,'memory_limit':'320MB'})
        self.connections[key]=con
        return con

    def table(self, edge):
        engine, path = edge['engine'], self.base/edge['file']
        if engine in ('parquet','json'):
            return ('read_parquet' if engine=='parquet' else 'read_json_auto')+'('+literal(path)+')'
        return ident(edge['table'])

    def describe(self, edge):
        if edge['engine']=='virtual':
            return self.virtual.describe(edge)
        # Direct metadata reads are recorded separately from data access.
        con=self.connect(edge)
        cursor=con.execute('SELECT * FROM '+self.table(edge)+' LIMIT 0')
        return [col[0] for col in cursor.description]

    def read(self, edge, keys, day, tenant):
        self.policy.verify(edge, tenant)
        start=time.perf_counter()
        if edge.get('fault')=='timeout':
            raise TimeoutError(edge['id'])
        if edge.get('fault')=='unavailable':
            raise OSError(edge['id'])
        if edge['engine']=='virtual':
            rows, cost=self.virtual.read(edge,keys,day,tenant)
        else:
            con=self.connect(edge)
            p='%s' if edge['engine']=='postgres' else '?'
            where=[f'tenant={p}',f't<={p}']
            args=[tenant,day]
            if keys is not None:
                if not keys:
                    return []
                where.append('k IN ('+','.join([p]*len(keys))+')')
                args.extend(keys)
            # The scan reads payload so metadata-only COUNT optimizations cannot stand in for the scan.
            query=('SELECT k,v,t FROM ' if keys is not None else 'SELECT count(*),sum(length(payload)) FROM ')
            if keys is not None:
                query=('SELECT k,v,t FROM (SELECT k,v,t,rank() OVER '
                       '(PARTITION BY k ORDER BY t DESC) AS priority FROM '
                       +self.table(edge)+' WHERE '+' AND '.join(where)+') latest WHERE priority=1')
            else:
                query+=self.table(edge)+' WHERE '+' AND '.join(where)
            steps=None
            if edge['engine']=='sqlite':
                steps=0
                def step():
                    nonlocal steps
                    steps+=100
                con.set_progress_handler(step,100)
            try:
                rows=con.execute(query,args).fetchall()
            finally:
                if edge['engine']=='sqlite':
                    con.set_progress_handler(None,0)
            cost={'sqlite_vm_steps_approx':steps} if steps is not None else {}
            if keys is None:
                cost['source_rows_counted']=rows[0][0]
                cost['source_payload_chars_aggregated']=rows[0][1]
        returned=len(rows)
        bytes_out=len(json.dumps(rows,default=str,separators=(',',':')).encode())
        self.counters.update({'source_calls':1,'rows_returned':returned,'result_bytes_local':bytes_out})
        if edge['engine']=='postgres':
            self.counters['result_bytes_unix_socket_logical']+=bytes_out
        self.trace.append({'edge':edge['id'],'backend':edge['engine'],'version':edge['version'],
                           'origin':edge['file_sha256'],'elapsed_s':time.perf_counter()-start,
                           'returned':returned,'result_bytes':bytes_out,**cost})
        return rows


class Layer:
    def __init__(self, catalog, sources, work, method='D', complete=False):
        self.catalog, self.sources, self.method=catalog,sources,method
        self.stats=dict(native=Counter(),evicted=0,retained=0,expanded=0,searches=0,hits=0)
        self.timings=Counter()
        self.work=Path(work)
        self.work.mkdir(parents=True,exist_ok=True)
        started=time.perf_counter()
        # Metadata validation is restricted to assertions in the inventory.
        self.edges={}
        for edge in catalog:
            if edge.get('state')!='declared':
                continue
            self.edges[edge['id']]=edge
        self.schema_checked=set()
        self.timings['discovery_s']=time.perf_counter()-started
        self.nav=None
        if method in ('B','C','D'):
            begin=time.perf_counter()
            fingerprint=digest([(x['id'],x['source_type'],x['target_type']) for x in self.edges.values()])
            navigation = navigation_for(method)
            suffix = '.sqlite' if method == 'C' else '.conventional.sqlite'
            self.nav = navigation(
                self.work / (fingerprint + suffix),
                {'sources': list(self.edges.values()), 'policy_epoch': sources.policy.epoch},
                'C' if method == 'C' else 'D',
                self.stats,
            )
            self.timings['persistence_and_index_s']=time.perf_counter()-begin
        self.complete=complete

    def paths(self,start,target,tenant,day):
        begin=time.perf_counter()
        ir=SimpleNamespace(entry=start,target=target,day=day,role=tenant)
        cached=self.nav.cached(ir,self.sources.policy.epoch) if self.complete else None
        if cached is not None:
            routes=[cached]
        elif self.method!='B':
            routes,_=self.nav.discover(ir)
        else:
            # B deliberately uses a scan over asserted edges per expansion, with the same executor.
            routes,_=self.nav.enumerate(ir,lambda node:[x for x in self.edges.values()
                                if x['source_type']==node],None)
        self.timings['planning_s']+=time.perf_counter()-begin
        return routes,ir

    def validate_route(self, route, tenant):
        for edge_id in route:
            edge=self.edges[edge_id]
            self.sources.policy.verify(edge,tenant)
            stamp=(edge_id,edge['version'])
            if stamp not in self.schema_checked:
                if not {'k','v','t','tenant','payload'}.issubset(self.sources.describe(edge)):
                    raise ValueError('schema divergence')
                self.schema_checked.add(stamp)

    def query(self, task):
        before=len(self.sources.trace)
        start=time.perf_counter()
        value=None
        paths=[]
        proof=[]
        inv=None
        try:
            op=task['op']
            if op in ('missing','ambiguous'):
                return {'status':op.upper(),'value':None,'trace':[],'elapsed_s':time.perf_counter()-start}
            tenant=task.get('tenant','lab')
            day=task.get('day',100)
            paths,ir=self.paths(task['start'],task['target'],tenant,day)
            if not paths or not self.complete:
                return {'status':'UNKNOWN','value':None,'trace':[],'paths':paths,'elapsed_s':time.perf_counter()-start}
            for route in paths:
                self.validate_route(route,tenant)
            version=self.sources.policy.epoch
            if len(paths)==1 and self.nav.cached(ir,version)!=paths[0]:
                begin=time.perf_counter()
                self.nav.checkpoint(ir,version,paths[0])
                self.timings['checkpoint_s']+=time.perf_counter()-begin
            alternatives=[]
            for route in paths:
                vals=task.get('keys')
                if op=='scan' and len(route)!=1:
                    raise ValueError('scan requires a single source edge')
                for edge_id in route:
                    begin=time.perf_counter()
                    observed=self.sources.read(self.edges[edge_id],vals,day,tenant)
                    self.timings['source_s']+=time.perf_counter()-begin
                    vals=sorted({x[1] for x in observed}) if op!='scan' else vals
                alternatives.append(observed[0] if op=='scan' else len(vals) if op=='count' else vals)
                begin=time.perf_counter()
                native=self.nav.certify(route)
                self.timings['verification_s']+=time.perf_counter()-begin
                proof.append({'edge_route':list(route),'versions':[self.edges[e]['version'] for e in route],
                              'native':native})
            if len({digest(s) for s in alternatives})==1:
                value=alternatives[0]
                status='OK'
                inv={'closure':'finite asserted catalog revision','hypotheses':len(paths),
                     'coherent':True,'scope':'authorized snapshot observations'}
            else:
                status='CONFLICT'
        except PermissionError:
            status='DENIED'
        except TimeoutError:
            status='TIMEOUT'
        except (OSError,ValueError,sqlite3.Error,duckdb.Error) as err:
            status='SOURCE_ERROR'
            inv={'error':type(err).__name__}
        trace=self.sources.trace[before:]
        return {'status':status,'value':value,'proof':proof,'invariance':inv,'paths':paths,
                'trace':trace,'elapsed_s':time.perf_counter()-start}

