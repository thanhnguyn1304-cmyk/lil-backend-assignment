import psycopg2
from psycopg2.extras import RealDictCursor
from app.config import Config

def get_db_connection():
    try:
        conn = psycopg2.connect(Config.DATABASE_URL)
        return conn
    except Exception as e:
        print(f"Error connecting to the database: {e}")
        raise e

def init_db():
    conn = get_db_connection()
    cur = conn.cursor()
    import os
    schema_path = os.path.join(os.path.dirname(__file__), 'schema.sql')
    with open(schema_path, 'r') as f:
        schema = f.read()
    cur.execute(schema)
    conn.commit()
    cur.close()
    conn.close()

def execute_query(query, params=None, fetch=True, commit=False):
    conn = get_db_connection()
    cur = conn.cursor(cursor_factory=RealDictCursor)
    try:
        cur.execute(query, params)
        if commit:
            conn.commit()
        result = None
        if fetch:
            try:
                result = cur.fetchall()
            except psycopg2.ProgrammingError:
                # No results to fetch
                result = None
        return result
    except psycopg2.Error as e:
        if commit:
            conn.rollback()
        raise e
    finally:
        cur.close()
        conn.close()
