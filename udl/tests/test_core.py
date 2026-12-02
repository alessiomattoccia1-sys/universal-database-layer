# Copyright 2026 Alessio Mattoccia
# SPDX-License-Identifier: Apache-2.0
"""Installation smoke test against an isolated synthetic SQLite database."""

import argparse
from contextlib import closing
from pathlib import Path
import sqlite3

from engine import Layer, Policy, Sources


def verify(output, methods):
    output.mkdir(parents=True)
    database = output / 'fixture.sqlite'
    with closing(sqlite3.connect(database)) as conn, conn:
        conn.execute('CREATE TABLE facts(k,v,t,tenant,payload)')
        conn.executemany('INSERT INTO facts VALUES (?,?,?,?,?)',
                         [(1, 88, 10, 'lab', 'r'), (1, 600, 10, 'alternate', 'r')])
    edge = dict(id='a01', engine='sqlite', file=database.name, table='facts',
                version=1, file_sha256='audit-fixture', source_type='entry',
                target_type='target', state='declared')
    query = dict(op='point', start='entry', target='target', keys=[1], day=35)
    for method in methods:
        policy = Policy()
        with closing(Sources(output, policy)) as sources:
            layer = Layer([edge], sources, output / method, method, complete=True)
            actual = layer.query(query)
            assert actual['status'] == 'OK' and actual['value'] == [88]
            assert layer.query({**query, 'tenant': 'alternate'})['value'] == [600]
            policy.denied.add('a01')
            observed = layer.query(query)
            assert observed['status'] == 'DENIED' and observed['trace'] == []
            print(f'{method}: lookup, tenant isolation and revocation verified')
    print('CLEAN CORE PASS')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path)
    parser.add_argument('--native', action='store_true', help='also test authorized method C')
    arguments = parser.parse_args()
    verify(arguments.output, 'BCD' if arguments.native else 'BD')
