# Copyright 2026 Alessio Mattoccia
# SPDX-License-Identifier: Apache-2.0
"""Create a new synthetic demo world in a dedicated, empty PostgreSQL database."""

import argparse
from pathlib import Path

import psycopg
from fixture import materialize


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--banks", type=Path, required=True)
    parser.add_argument("--postgres", required=True, help="DSN of an empty demo database")
    parser.add_argument("--world", type=int, default=101)
    options = parser.parse_args()
    if options.world < 0:
        parser.error("--world must be nonnegative")
    if (options.banks / f"world{options.world}").exists():
        parser.error("Choose a new world directory")
    with psycopg.connect(options.postgres) as database:
        existing_relation = database.execute(
            "SELECT 1 FROM pg_catalog.pg_class AS c "
            "JOIN pg_catalog.pg_namespace AS n ON n.oid = c.relnamespace "
            "WHERE n.nspname = current_schema() AND c.relkind IN ('r','p','v','m','f') "
            "LIMIT 1"
        ).fetchone()
        if existing_relation:
            parser.error("Use a dedicated empty PostgreSQL database")
        catalog = materialize(options.banks, options.world, database)
    print(f"Created {len(catalog)} declared sources for world {options.world}")


if __name__ == "__main__":
    main()
