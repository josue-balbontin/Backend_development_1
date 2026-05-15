import os
import sqlite3
import psycopg
from psycopg.rows import dict_row
from dotenv import load_dotenv

def get_sqlite_count(cursor, table: str) -> int:
    cursor.execute(f"SELECT COUNT(*) FROM {table};")
    return cursor.fetchone()[0]

def get_pg_count(cursor, table: str) -> int:
    cursor.execute(f"SELECT COUNT(*) as count FROM content.{table};")
    return cursor.fetchone()['count']

def normalize_row(row: dict) -> dict:
    """Normalizes field names and datetime formats for easier comparison."""
    normalized = {}
    for key, value in row.items():
        new_key = key
        # Handle SQLite to PG field name mappings
        if key == 'created_at':
            new_key = 'created'
        elif key == 'updated_at':
            new_key = 'modified'
        elif key == 'file_path':
            continue # PostgreSQL schema doesn't have this field
            
        # Handle datetime representation (string vs datetime object)
        # We will convert both to strings up to milliseconds for comparison
        if hasattr(value, 'isoformat'):
            # Postgres timestamp
            normalized[new_key] = value.isoformat()
        elif isinstance(value, str) and len(value) > 10 and '-' in value and ':' in value:
            # SQLite string datetime
            # Just take the first 19 chars: 'YYYY-MM-DD HH:MM:SS'
            normalized[new_key] = value[:19]
        else:
            normalized[new_key] = str(value) if value is not None else None
            
    # For dates coming from PG, it might be in isoformat with timezone. Let's simplify.
    if 'created' in normalized and normalized['created']:
        normalized['created'] = str(normalized['created'])[:19].replace('T', ' ')
    if 'modified' in normalized and normalized['modified']:
        normalized['modified'] = str(normalized['modified'])[:19].replace('T', ' ')
    if 'creation_date' in normalized and normalized['creation_date']:
        normalized['creation_date'] = str(normalized['creation_date'])[:19].replace('T', ' ')
    
    # Handle id as string for comparison
    if 'id' in normalized and normalized['id']:
        normalized['id'] = str(normalized['id'])
        
    # Handle the ETL transformation for missing creation_date
    if 'creation_date' in normalized and normalized['creation_date'] is None:
        normalized['creation_date'] = normalized.get('created')
        
    return normalized

def test_data_consistency():
    load_dotenv(os.path.join(os.path.dirname(__file__), '..', 'sqlite_to_postgres', '.env'))
    
    pg_db = os.environ.get('POSTGRES_DB', 'movies_database')
    pg_user = os.environ.get('POSTGRES_USER', 'app')
    pg_password = os.environ.get('POSTGRES_PASSWORD', '123qwe')
    pg_host = os.environ.get('POSTGRES_HOST', '127.0.0.1')
    pg_port = os.environ.get('POSTGRES_PORT', '5433')

    dsl = {
        'dbname': pg_db,
        'user': pg_user,
        'password': pg_password,
        'host': pg_host,
        'port': pg_port
    }

    # SQLite Path
    sqlite_path = os.environ.get('SQLITE_PATH', os.path.join(os.path.dirname(__file__), '..', 'sqlite_to_postgres', 'db.sqlite'))

    tables = ['genre', 'film_work', 'person', 'genre_film_work', 'person_film_work']

    with sqlite3.connect(sqlite_path) as sqlite_conn, \
         psycopg.connect(**dsl, row_factory=dict_row) as pg_conn:
        
        sqlite_conn.row_factory = sqlite3.Row
        sqlite_cursor = sqlite_conn.cursor()
        pg_cursor = pg_conn.cursor()

        for table in tables:
            print(f"Testing table: {table}")
            
            # 1. Verification of data integrity (Count)
            sqlite_count = get_sqlite_count(sqlite_cursor, table)
            pg_count = get_pg_count(pg_cursor, table)
            
            assert sqlite_count == pg_count, f"Count mismatch for {table}: SQLite({sqlite_count}) != PG({pg_count})"
            print(f"  [OK] Counts match ({sqlite_count})")
            
            # 2. Verification of content
            sqlite_cursor.execute(f"SELECT * FROM {table} ORDER BY id;")
            pg_cursor.execute(f"SELECT * FROM content.{table} ORDER BY id;")
            
            while True:
                sqlite_rows = sqlite_cursor.fetchmany(100)
                pg_rows = pg_cursor.fetchmany(100)
                
                if not sqlite_rows and not pg_rows:
                    break
                    
                assert len(sqlite_rows) == len(pg_rows), "Batch length mismatch"
                
                for s_row, p_row in zip(sqlite_rows, pg_rows):
                    s_norm = normalize_row(dict(s_row))
                    p_norm = normalize_row(dict(p_row))
                    
                    # Ensure all fields in SQLite exist in Postgres and have identical values
                    for key, val in s_norm.items():
                        assert key in p_norm, f"Column '{key}' missing in PostgreSQL table {table}"
                        
                        s_val = s_norm[key]
                        p_val = p_norm[key]
                        
                        # Compare logic (ignoring timezone variations for simple check)
                        assert s_val == p_val, f"Data mismatch in table {table}, row id {s_norm['id']}, column {key}: SQLite({s_val}) != PG({p_val})"
            
            print(f"  [OK] Data content matches perfectly")

    print("All tests passed successfully!")

if __name__ == '__main__':
    test_data_consistency()
