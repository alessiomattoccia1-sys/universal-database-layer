# Copyright 2026 Alessio Mattoccia
# SPDX-License-Identifier: Apache-2.0
"""Independent public assets and explicitly bounded relation recovery."""
from collections import defaultdict
import csv
from pathlib import Path
import sqlite3

import duckdb
from engine import ident, literal, Sources, Policy
from fixture import file_digest,write_json

ROOT=Path(__file__).resolve().parents[1]
INPUT=ROOT/'private/inputs'
PUBLIC=ROOT/'private/banks/external'
GOLD=ROOT/'private/gold'


def preparation():
    PUBLIC.mkdir(parents=True,exist_ok=True)
    raw=INPUT/'share/proj/proj.db'
    with sqlite3.connect(raw.as_uri()+'?mode=ro',uri=True) as db, sqlite3.connect(PUBLIC/'proj-no-fk.sqlite') as copy:
        tables=[v[0] for v in db.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name")]
        for table in tables:
            cols=db.execute(f'PRAGMA table_info({ident(table)})').fetchall()
            keys=[v[1] for v in sorted((c for c in cols if c[5]),key=lambda c:c[5])]
            decl=[ident(c[1])+' '+c[2] for c in cols]
            if keys:
                decl.append('PRIMARY KEY('+','.join(map(ident,keys))+')')
            copy.execute(f'CREATE TABLE {ident(table)}('+','.join(decl)+')')
            copy.executemany(f'INSERT INTO {ident(table)} VALUES ('+','.join(['?']*len(cols))+')',
                           db.execute(f'SELECT * FROM {ident(table)}'))
        copy.commit()
        catalog=dict()
        queries=[]
        oracle=[]
        for table in tables:
            left=db.execute(f'SELECT count(*) FROM {ident(table)}').fetchone()[0]
            right=copy.execute(f'SELECT count(*) FROM {ident(table)}').fetchone()[0]
            assert left==right
            assert copy.execute(f'PRAGMA foreign_key_list({ident(table)})').fetchall()==[]
            source_rows=db.execute(f'SELECT * FROM {ident(table)} ORDER BY '+','.join(str(i+1) for i in range(len(db.execute(f'PRAGMA table_info({ident(table)})').fetchall())))).fetchall()
            copied_rows=copy.execute(f'SELECT * FROM {ident(table)} ORDER BY '+','.join(str(i+1) for i in range(len(db.execute(f'PRAGMA table_info({ident(table)})').fetchall())))).fetchall()
            assert source_rows==copied_rows,table
            catalog[table]=left
            by=defaultdict(list)
            for x in db.execute(f'PRAGMA foreign_key_list({ident(table)})'):
                by[x[0]].append(x)
            for i,parts in sorted(by.items()):
                parts.sort(key=lambda r:r[1])
                parent=parts[0][2]
                child_cols=[v[3] for v in parts]
                if not all(v[4] for v in parts):
                    continue
                target_cols=[v[4] for v in parts]
                target_pk=[r[1] for r in sorted(filter(lambda u:u[5],db.execute(f'PRAGMA table_info({ident(parent)})')),
                                            key=lambda r:r[5])]
                if target_cols!=target_pk:
                    continue
                ctext=','.join(map(ident,child_cols))
                q=f'SELECT DISTINCT {ctext} FROM {ident(table)} WHERE '+' AND '.join(c+' IS NOT NULL' for c in map(ident,child_cols))+f' ORDER BY {ctext} LIMIT 12'
                keys=db.execute(q).fetchall()
                if len(keys)<3:
                    continue
                marker=f'{table}:{i}'
                queries.append(dict(id=marker,child=table,arity=len(child_cols),values=keys))
                oracle.append(dict(id=marker,target=parent,columns=target_cols))
        info=db.execute('SELECT key,value FROM metadata ORDER BY key').fetchall()
        write_json(PUBLIC/'proj-queries.json',queries)
        write_json(GOLD/'proj.json',oracle)
        write_json(PUBLIC/'proj-provenance.json',{'tables':catalog,'metadata':info,
                    'original_sha256':file_digest(raw),'snapshot_sha256':file_digest(PUBLIC/'proj-no-fk.sqlite')})
    zone_file=INPUT/'nyc-zones.csv'
    with zone_file.open() as f, sqlite3.connect(PUBLIC/'nyc-zones.sqlite') as zones:
        rows=[(int(x['LocationID']),x['Zone'],x['Borough']) for x in csv.DictReader(f)]
        zones.execute('CREATE TABLE zone(id INTEGER PRIMARY KEY, zone TEXT, borough TEXT)')
        zones.executemany('INSERT INTO zone VALUES (?,?,?)',rows)
        assert zones.execute('SELECT count(*) FROM zone').fetchone()[0]==len(rows)
    parquet=INPUT/'nyc-yellow-2024-01.parquet'
    with duckdb.connect(config={'threads':1,'memory_limit':'320MB'}) as db:
        db.read_csv(str(zone_file)).create_view('zones')
        db.read_parquet(str(parquet)).create_view('trips')
        expected=db.execute("""
           SELECT LocationID,Zone,Borough,count(PULocationID)
             FROM zones LEFT JOIN trips ON LocationID=PULocationID
            WHERE LocationID BETWEEN 1 AND 20
            GROUP BY ALL ORDER BY LocationID
        """).fetchall()
        bounds=db.execute('SELECT count(*),count(DISTINCT PULocationID) FROM trips').fetchone()
    write_json(GOLD/'nyc.json',expected)
    write_json(PUBLIC/'nyc-tasks.json',{'keys':list(range(1,21)), 'source_stats':bounds,
                'trip_sha256':file_digest(parquet),'zones_sha256':file_digest(zone_file)})
    print('NYC records, distinct pickup IDs',bounds,'PROJ FK tasks',len(oracle),flush=True)


def evaluate():
    import json
    from time import perf_counter
    started=perf_counter()
    tasks=json.loads((PUBLIC/'proj-queries.json').read_text())
    scope=dict(id='proj',engine='sqlite',file='proj-no-fk.sqlite',table='metadata',version=1)
    holder=Sources(PUBLIC,Policy())
    candidate=holder.connect(scope)
    tables=[p[0] for p in candidate.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name")]
    pks={}
    for table in tables:
        elements=[x for x in candidate.execute(f'PRAGMA table_info({ident(table)})') if x[5]]
        if elements:
            pks[table]=[x[1] for x in sorted(elements,key=lambda x:x[5])]
        assert not candidate.execute(f'PRAGMA foreign_key_list({ident(table)})').fetchall()
    predictions=[]
    for task in tasks:
        matches=[]
        calls=0
        for table,cols in pks.items():
            if len(cols)!=task['arity']:
                continue
            where=' AND '.join(ident(c)+'=?' for c in cols)
            hits=sum(candidate.execute(f'SELECT EXISTS(SELECT 1 FROM {ident(table)} WHERE {where})',key).fetchone()[0]
                     for key in task['values'])
            calls+=len(task['values'])
            if hits==len(task['values']):
                matches.append(table)
        predictions.append(dict(id=task['id'],candidates=matches,sql_calls=calls,
                                selected=matches[0] if len(matches)==1 else None))
    holder.close()
    holder=Sources(PUBLIC,Policy())
    db=holder.connect(dict(id='nyc-zone',engine='sqlite',file='nyc-zones.sqlite'))
    trip=INPUT/'nyc-yellow-2024-01.parquet'
    with duckdb.connect(config={'threads':1,'memory_limit':'320MB'}) as parquet:
        results=[]
        for k in range(1,21):
            zone=db.execute('SELECT zone,borough FROM zone WHERE id=?',(k,)).fetchone()
            rows=parquet.execute('SELECT count(*) FROM read_parquet(?) WHERE PULocationID=?',(str(trip),k)).fetchone()
            results.append([k,*zone,rows[0]])
    holder.close()
    return dict(proj=predictions,nyc=results,elapsed_s=perf_counter()-started,
                prod_dates='original snapshots and copied lookup, local files',
                nyc_sources=['TLC Parquet through DuckDB','official zone lookup in SQLite'],nyc_sql_calls=40)


if __name__=='__main__':
    preparation()

