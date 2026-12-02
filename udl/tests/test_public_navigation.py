# Copyright 2026 Alessio Mattoccia
# SPDX-License-Identifier: Apache-2.0

from collections import Counter
from contextlib import closing
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import duckdb
from engine import Layer, Policy, Sources
from udl_navigation import ConventionalNavigation, navigation_for


class PublicNavigationTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.work = Path(temp.name)
        self.intention = SimpleNamespace(entry='start', target='target', role='lab', day=1)

    def test_plans_reopen_and_invalidate(self):
        edge = dict(id='one', version=1, source_type='start', target_type='target')
        catalog = {'sources': [edge], 'policy_epoch': 0}
        path = self.work / 'plans.sqlite'
        navigator = ConventionalNavigation(path, catalog, 'D', Counter())
        paths, evidence = navigator.discover(self.intention)
        self.assertEqual(paths, [('one',)])
        self.assertEqual(evidence, [])
        navigator.checkpoint(self.intention, 0, paths[0])
        self.assertIsNone(navigator.cached(self.intention, 1))
        other = SimpleNamespace(entry='start', target='target', role='alternate', day=1)
        self.assertIsNone(navigator.cached(other, 0))
        self.assertEqual(ConventionalNavigation(path, catalog, 'D', Counter()).cached(self.intention, 0), ('one',))
        catalog['sources'] = [{**edge, 'version': 2}]
        stats = Counter()
        changed = ConventionalNavigation(path, catalog, 'D', stats)
        self.assertIsNone(changed.cached(self.intention, 0))
        self.assertEqual(stats['evicted'], 1)
        changed.checkpoint(self.intention, 0, paths[0])
        catalog['policy_epoch'] = 1
        self.assertIsNone(ConventionalNavigation(path, catalog, 'D', Counter()).cached(self.intention, 1))

    def test_multiple_routes_and_cycle_exclusion(self):
        edges = [
            dict(id='a', version=1, source_type='start', target_type='via'),
            dict(id='b', version=1, source_type='via', target_type='target'),
            dict(id='r', version=1, source_type='via', target_type='start'),
            dict(id='z', version=1, source_type='start', target_type='target'),
        ]
        nav = ConventionalNavigation(self.work / 'plans.sqlite', {'sources': edges, 'policy_epoch': 0},
                                    'D', Counter())
        self.assertEqual(nav.discover(self.intention)[0], [('z',), ('a', 'b')])
        self.assertIsNone(nav.certify(('a', 'b')))

    def test_search_budget(self):
        edges = [dict(id=str(n), version=1, source_type='start', target_type=f'branch-{n}')
                 for n in range(130)]
        nav = ConventionalNavigation(self.work / 'plans.sqlite', {'sources': edges, 'policy_epoch': 0},
                                    'D', Counter())
        with self.assertRaisesRegex(TimeoutError, 'navigation budget'):
            nav.discover(self.intention)

    def test_native_import_is_optional(self):
        with patch('udl_navigation.import_module', side_effect=ModuleNotFoundError(name='e08_navigation')):
            self.assertIs(navigation_for('D'), ConventionalNavigation)
            with self.assertRaisesRegex(RuntimeError, 'authorized E09-R3'):
                navigation_for('C')
        with patch('udl_navigation.import_module', return_value=SimpleNamespace(Navigation=object)):
            self.assertIs(navigation_for('C'), object)

    def test_duckdb_source_in_installed_core(self):
        fixture = self.work / 'fixture.duckdb'
        with closing(duckdb.connect(str(fixture))) as conn:
            conn.execute('CREATE TABLE facts(k INTEGER, v INTEGER, t INTEGER, tenant VARCHAR, payload VARCHAR)')
            conn.execute("INSERT INTO facts VALUES (1, 21, 1, 'lab', 'demo'), (1, 99, 2, 'alternate', 'other')")
        edge = dict(id='one', version=1, source_type='start', target_type='target',
                    engine='duckdb', file=fixture.name, table='facts', file_sha256='synthetic', state='declared')
        with closing(Sources(self.work, Policy())) as sources:
            layer = Layer([edge], sources, self.work / 'work', complete=True)
            result = layer.query(dict(op='point', start='start', target='target', day=3, keys=[1]))
            self.assertEqual((result['status'], result['value']), ('OK', [21]))
            self.assertEqual([entry['backend'] for entry in result['trace']], ['duckdb'])
