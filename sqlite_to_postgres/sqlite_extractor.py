import sqlite3
import dataclasses
from typing import Generator, List, TypeVar, Type

from models import FilmWork, Genre, Person, GenreFilmWork, PersonFilmWork
from logger import get_logger

T = TypeVar('T')
logger = get_logger(__name__)

class SQLiteExtractor:
    def __init__(self, connection: sqlite3.Connection):
        self.connection = connection
        self.connection.row_factory = sqlite3.Row

    def extract_table(self, table_name: str, model_class: Type[T], batch_size: int = 100) -> Generator[List[T], None, None]:
        """Extracts data from a SQLite table in batches and maps to a dataclass."""
        logger.info(f"Starting extraction for table: {table_name}")
        cursor = self.connection.cursor()
        
        try:
            cursor.execute(f"SELECT * FROM {table_name};")
            
            while True:
                rows = cursor.fetchmany(batch_size)
                if not rows:
                    break
                
                batch = []
                for row in rows:
                    row_dict = dict(row)
                    
                    # Convert created_at/updated_at to match model fields if needed
                    # Django typically uses created_at and updated_at in SQLite but we define created/modified in PG
                    if 'created_at' in row_dict and 'created' not in row_dict:
                        row_dict['created'] = row_dict.pop('created_at')
                    if 'updated_at' in row_dict and 'modified' not in row_dict:
                        row_dict['modified'] = row_dict.pop('updated_at')
                        
                    # Handle creation_date NOT NULL constraint in PostgreSQL
                    if 'creation_date' in row_dict and not row_dict['creation_date']:
                        row_dict['creation_date'] = row_dict.get('created')
                        
                    # Filter row_dict to only contain keys present in the model_class
                    valid_keys = {f.name for f in dataclasses.fields(model_class)}
                    filtered_dict = {k: v for k, v in row_dict.items() if k in valid_keys}
                        
                    try:
                        batch.append(model_class(**filtered_dict))
                    except TypeError as e:
                        logger.error(f"Error mapping row to model {model_class.__name__}: {e}")
                        
                logger.info(f"Extracted batch of {len(batch)} records from {table_name}")
                yield batch
                
        except sqlite3.Error as e:
            logger.error(f"SQLite reading error in table {table_name}: {e}")
            raise
        finally:
            cursor.close()
