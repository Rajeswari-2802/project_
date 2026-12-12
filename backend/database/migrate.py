"""
Small, safe column upgrades for databases created by older versions.

SQLAlchemy's create_all() creates missing TABLES but never adds missing
COLUMNS to an existing table. Each upgrade below checks first and only
adds what is missing, so running it many times is harmless.

(When the project moves to PostgreSQL we will switch to Alembic migrations.)
"""

from sqlalchemy import inspect, text


# (table, column, SQL type) — added only if the column does not exist yet.
COLUMN_UPGRADES = [
    ("machines", "company_id", "INTEGER REFERENCES companies(id)"),
]


def upgrade_existing_tables(engine) -> None:
    inspector = inspect(engine)
    existing_tables = set(inspector.get_table_names())

    with engine.begin() as conn:
        for table, column, sql_type in COLUMN_UPGRADES:
            if table not in existing_tables:
                continue
            columns = {c["name"] for c in inspector.get_columns(table)}
            if column not in columns:
                conn.execute(text(f"ALTER TABLE {table} ADD COLUMN {column} {sql_type}"))
                print(f"[migrate] added column {table}.{column}")
