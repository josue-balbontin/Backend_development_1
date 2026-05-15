import os
import sqlite3
import psycopg
from psycopg.rows import dict_row
from dotenv import load_dotenv

from logger import get_logger
from sqlite_extractor import SQLiteExtractor
from postgres_saver import PostgresSaver
from models import FilmWork, Genre, Person, GenreFilmWork, PersonFilmWork

logger = get_logger(__name__)

def load_from_sqlite(connection: sqlite3.Connection, pg_conn: psycopg.Connection):
    """Main method to load data from SQLite to Postgres"""
    postgres_saver = PostgresSaver(pg_conn)
    sqlite_extractor = SQLiteExtractor(connection)

    # Define tables and their corresponding dataclasses
    tables_to_migrate = [
        ('film_work', FilmWork),
        ('genre', Genre),
        ('person', Person),
        ('genre_film_work', GenreFilmWork),
        ('person_film_work', PersonFilmWork),
    ]

    for table_name, model_class in tables_to_migrate:
        logger.info(f"--- Starting migration for {table_name} ---")
        try:
            for batch in sqlite_extractor.extract_table(table_name, model_class, batch_size=100):
                postgres_saver.save_batch(batch, table_name)
            logger.info(f"--- Completed migration for {table_name} ---")
        except Exception as e:
            logger.error(f"Migration failed for {table_name}: {e}")
            raise


if __name__ == '__main__':
    load_dotenv()
    
    # Environment variables for Postgres
    pg_db = os.environ.get('POSTGRES_DB', 'movies_database')
    pg_user = os.environ.get('POSTGRES_USER', 'app')
    pg_password = os.environ.get('POSTGRES_PASSWORD', 'secret')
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
    sqlite_path = os.environ.get('SQLITE_PATH', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'db.sqlite'))

    logger.info("Connecting to databases...")
    
    try:
        # Context managers for connections
        with sqlite3.connect(sqlite_path) as sqlite_conn, \
             psycopg.connect(**dsl, row_factory=dict_row) as pg_conn:
            
            logger.info("Successfully connected to SQLite and PostgreSQL.")
            load_from_sqlite(sqlite_conn, pg_conn)
            logger.info("Data loading completed successfully!")
            
    except sqlite3.Error as e:
        logger.error(f"SQLite Connection error: {e}")
    except psycopg.Error as e:
        logger.error(f"PostgreSQL Connection error: {e}")
    except Exception as e:
        logger.error(f"Unexpected error: {e}")
