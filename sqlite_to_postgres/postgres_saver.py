import psycopg
from typing import List, TypeVar, Any
from dataclasses import astuple, fields

from logger import get_logger

logger = get_logger(__name__)
T = TypeVar('T')

class PostgresSaver:
    def __init__(self, connection: psycopg.Connection):
        self.connection = connection

    def save_all_data(self, data: List[T], table_name: str) -> None:
        """Saves a batch of dataclass instances into PostgreSQL table with UPSERT."""
        if not data:
            return

        # Get column names from the first dataclass instance
        model_class = type(data[0])
        column_names = [f.name for f in fields(model_class)]
        
        # Prepare the column definitions for the query
        col_names_str = ', '.join(column_names)
        
        # Prepare the placeholders like %s, %s, %s
        placeholders = ', '.join(['%s'] * len(column_names))
        
        # Prepare EXCLUDED part for UPSERT DO UPDATE
        update_assignments = ', '.join([f"{col} = EXCLUDED.{col}" for col in column_names if col != 'id'])
        
        if update_assignments:
            query = f"""
                INSERT INTO content.{table_name} ({col_names_str})
                VALUES ({placeholders})
                ON CONFLICT (id) DO UPDATE SET
                {update_assignments};
            """
        else:
            query = f"""
                INSERT INTO content.{table_name} ({col_names_str})
                VALUES ({placeholders})
                ON CONFLICT (id) DO NOTHING;
            """
        
        # Convert dataclasses to tuples
        values = [astuple(item) for item in data]
        
        try:
            with self.connection.cursor() as cursor:
                cursor.executemany(query, values)
                self.connection.commit()
                
        except Exception as e:
            logger.error(f"PostgreSQL insertion error in table {table_name}: {e}")
            self.connection.rollback()
            raise

    def save_batch(self, data: List[T], table_name: str) -> None:
        """Saves a batch using psycopg3's efficient executemany."""
        if not data:
            return

        model_class = type(data[0])
        column_names = [f.name for f in fields(model_class)]
        
        col_names_str = ', '.join(column_names)
        placeholders = ', '.join(['%s'] * len(column_names))
        
        # Identify conflicts. For mapping tables it might be composite keys, but for ID it's id.
        if table_name == 'genre_film_work':
             conflict_clause = "ON CONFLICT (id) DO NOTHING"
        elif table_name == 'person_film_work':
             conflict_clause = "ON CONFLICT (id) DO NOTHING"
        else:
             update_assignments = ', '.join([f"{col} = EXCLUDED.{col}" for col in column_names if col != 'id'])
             conflict_clause = f"ON CONFLICT (id) DO UPDATE SET {update_assignments}"
             
        query = f"""
            INSERT INTO content.{table_name} ({col_names_str})
            VALUES ({placeholders})
            {conflict_clause};
        """
        
        values = [astuple(item) for item in data]
        
        try:
            with self.connection.cursor() as cursor:
                cursor.executemany(query, values)
                self.connection.commit()
                logger.info(f"Successfully inserted/updated {len(values)} records in {table_name}")
        except psycopg.Error as e:
            logger.error(f"PostgreSQL insertion error in table {table_name}: {e}")
            self.connection.rollback()
            raise
