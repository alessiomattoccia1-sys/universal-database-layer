# Copyright 2026 Alessio Mattoccia
# SPDX-License-Identifier: Apache-2.0
"""Deterministic independent local infrastructure and corpus materialization."""
from collections import Counter
import hashlib
import json
from pathlib import Path
import sqlite3

import duckdb


def write_json(path,val):
    Path(path).write_text(json.dumps(val,indent=2,sort_keys=True,default=str)+'\n')


def file_digest(path):
    with open(path,'rb') as f:
        return hashlib.file_digest(f,'sha256').hexdigest()


ROUTES=[
    ('crm','customer','order','sqlite'),
    ('erp','order','vehicle','duckdb'),
    ('mes','vehicle','component','sqlite'),
    ('wms','component','lot','parquet'),
    ('scm','lot','supplier','postgres'),
    ('qms','supplier','inspection','json'),
    ('dms','inspection','delivery','duckdb'),
    ('plm','lot','vehicle','sqlite'),
]


def obs(role,n,step,offset):
    return [(tenant,k,k+step+offset+(100000 if tenant=='alternate' else 0),day,'synthetic')
            for tenant in ('lab','alternate') for k in range(1,n+1) for day in (10,30)
            if day==10 or role in {'qms','mes'}]


def schema(table):
    return f'CREATE TABLE {table}(tenant TEXT,k BIGINT,v BIGINT,t INTEGER,payload TEXT)'


def materialize(root, world, pg):
    name=f'world{world}'
    root=Path(root)/name
    root.mkdir(exist_ok=True,parents=True)
    records=[]
    offsets=[world%5+1,world%3+2,world%7+1,world%2+1,world%4+3,world%5+4,world%4+2,world%3+1]
    for i,(tag,src,dst,engine) in enumerate(ROUTES):
        suffix={'sqlite':'sqlite','duckdb':'duckdb','parquet':'parquet','json':'json','postgres':'local'}[engine]
        table=f'{name}_{tag}'
        filename=f'{tag}.{suffix}' if engine!='postgres' else name+'.local'
        path=root/filename
        rows=obs(tag,120,i+1,offsets[i])
        if tag in {'qms','mes'}:
            rows=[(tenant,k,v+(7 if day==30 else 0),day,payload) for tenant,k,v,day,payload in rows]
            # Connector contract uses effective date at query time and canonical projected rows.
            rows=[r for r in rows if r[3]==10 or r[1]%2==0]
        if engine=='postgres':
            with pg.cursor() as c:
                c.execute(schema(table))
                c.executemany(f'INSERT INTO {table} VALUES (%s,%s,%s,%s,%s)',rows)
                c.execute(f'CREATE INDEX ON {table} (tenant,k)')
            sha=hashlib.sha256(json.dumps(rows).encode()).hexdigest()
        elif engine=='sqlite':
            with sqlite3.connect(path) as con:
                con.execute(schema(table))
                con.executemany(f'INSERT INTO {table} VALUES (?,?,?,?,?)',rows)
                con.execute(f'CREATE INDEX ix ON {table} (tenant,k)')
                con.execute('PRAGMA optimize')
            sha=file_digest(path)
        elif engine in {'duckdb','parquet'}:
            with duckdb.connect(str(path) if engine=='duckdb' else ':memory:',config={'threads':1}) as con:
                con.execute(schema(table))
                con.executemany(f'INSERT INTO {table} VALUES (?,?,?,?,?)',rows)
                if engine=='parquet':
                    con.execute(f"COPY {table} TO '"+str(path).replace("'","''")+"' (FORMAT PARQUET)")
            sha=file_digest(path)
        else:
            columns=('tenant','k','v','t','payload')
            write_json(path,[dict(zip(columns,row)) for row in rows])
            sha=file_digest(path)
        records.append(dict(id=tag,source_type=src,target_type=dst,engine=engine,file=filename,
                            table=table,version=1,file_sha256=sha,state='declared',records=len(rows)))
    write_json(root/'catalog.json',records)
    return records


COUNTS=(32,100,350,500,1000)
VOLUMES=(55_000,220_000,550_000,5_500_000)


def bulk(root):
    root=Path(root)
    root.mkdir(exist_ok=True,parents=True)
    for count in VOLUMES:
        f=root/f'bulk-{count}.sqlite'
        if f.exists():
            continue
        with sqlite3.connect(f) as con:
            con.execute('PRAGMA journal_mode=OFF')
            con.execute(schema('facts'))
            con.execute('CREATE UNIQUE INDEX ix ON facts(tenant,k)')
            for low in range(1,count+1,50000):
                stop=min(low+49999,count)
                con.execute("""WITH RECURSIVE n(i) AS (SELECT ? UNION ALL SELECT i+1 FROM n WHERE i<?)
                               INSERT INTO facts SELECT 'lab',i,i+7,10,hex(randomblob(900)) FROM n""",
                            (low,stop))
                con.commit()
        print(f.name,f.stat().st_size,flush=True)
    for i in range(1000):
        name=root/f'node-{i:04}.sqlite'
        if name.exists():
            continue
        with sqlite3.connect(name) as con:
            con.execute(schema('facts'))
            con.execute('CREATE INDEX ix ON facts(tenant,k)')
            con.executemany('INSERT INTO facts VALUES (?,?,?,?,?)',
                            [('lab',j,j+i%8+1,10,'wide-density-control') for j in range(1,129)])
    print('physical catalog count',len(list(root.glob('node-*.sqlite'))),flush=True)


if __name__=='__main__':
    import sys
    bulk(sys.argv[1])

