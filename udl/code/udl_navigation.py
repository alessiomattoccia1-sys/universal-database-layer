# Copyright 2026 Alessio Mattoccia
# SPDX-License-Identifier: Apache-2.0
"""Conventional routing and plan storage for the public Research Edition."""

from collections import defaultdict, deque
from contextlib import closing
from importlib import import_module
import json
import sqlite3


def navigation_for(method):
    if method != 'C':
        return ConventionalNavigation
    try:
        return import_module('e08_navigation').Navigation
    except ModuleNotFoundError as error:
        if error.name != 'e08_navigation':
            raise
        raise RuntimeError(
            'Method C requires an authorized E09-R3 adapter and Dioscuroi components.'
        ) from error


class ConventionalNavigation:
    """Enumerate simple semantic routes and persist uniquely resolved plans."""

    def __init__(self, path, catalog, _method, stats):
        self.path = path
        self.stats = stats
        self.versions = {edge['id']: edge['version'] for edge in catalog['sources']}
        outgoing = defaultdict(list)
        for edge in sorted(catalog['sources'], key=lambda item: item['id']):
            outgoing[edge['source_type']].append(edge)
        self.outgoing = dict(outgoing)

        with closing(sqlite3.connect(path)) as connection, connection:
            connection.execute(
                'CREATE TABLE IF NOT EXISTS routes ('
                'selector TEXT PRIMARY KEY, epoch INTEGER, '
                'edges TEXT NOT NULL, versions TEXT NOT NULL)'
            )
            for selector, epoch, versions in connection.execute(
                'SELECT selector, epoch, versions FROM routes'
            ).fetchall():
                if epoch == catalog['policy_epoch'] and self._current(versions):
                    stats['retained'] += 1
                else:
                    connection.execute('DELETE FROM routes WHERE selector = ?', (selector,))
                    stats['evicted'] += 1

    def _current(self, versions):
        return all(self.versions.get(edge_id) == version
                   for edge_id, version in json.loads(versions).items())

    @staticmethod
    def _selector(intention):
        return json.dumps([intention.entry, intention.target, intention.role, intention.day])

    def cached(self, intention, epoch):
        with closing(sqlite3.connect(self.path)) as connection:
            row = connection.execute(
                'SELECT edges, versions FROM routes WHERE selector = ? AND epoch = ?',
                (self._selector(intention), epoch),
            ).fetchone()
        if row is None or not self._current(row[1]):
            return None
        self.stats['hits'] += 1
        return tuple(json.loads(row[0]))

    def checkpoint(self, intention, epoch, route):
        versions = {edge_id: self.versions[edge_id] for edge_id in route}
        with closing(sqlite3.connect(self.path)) as connection, connection:
            connection.execute(
                'INSERT OR REPLACE INTO routes VALUES (?, ?, ?, ?)',
                (self._selector(intention), epoch, json.dumps(route), json.dumps(versions)),
            )

    def discover(self, intention):
        return self.enumerate(intention, lambda node: self.outgoing.get(node, ()), None)

    def enumerate(self, intention, neighbors, _workspace):
        self.stats['searches'] += 1
        queue = deque([(intention.entry, (), frozenset((intention.entry,)))])
        routes = []
        expanded = 0
        while queue:
            node, route, visited = queue.popleft()
            if node == intention.target:
                routes.append(route)
                continue
            if len(route) == 7:
                continue
            if expanded >= 128:
                raise TimeoutError('navigation budget')
            expanded += 1
            self.stats['expanded'] += 1
            for edge in sorted(neighbors(node), key=lambda item: item['id']):
                target = edge['target_type']
                if target not in visited:
                    queue.append((target, (*route, edge['id']), visited | {target}))
        return routes, []

    @staticmethod
    def certify(_route):
        return None
