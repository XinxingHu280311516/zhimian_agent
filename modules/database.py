import pymysql
import pymysql.cursors
from modules.config import (MYSQL_DB,MYSQL_HOST,MYSQL_PORT,MYSQL_PASSWORD,MYSQL_USER)
from contextlib import contextmanager

@contextmanager
def get_conn():
    conn = pymysql.connect(
        host=MYSQL_HOST,
        port=MYSQL_PORT,
        user=MYSQL_USER,
        password=MYSQL_PASSWORD,
        database=MYSQL_DB,
        charset='utf8mb4',
        cursorclass=pymysql.cursors.DictCursor
    )
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def query(sql,params=None,one=False):
    with get_conn() as conn:
        with conn.cursor() as cursor:
            cursor.execute(sql,params or ())
            rows = cursor.fetchall()

    return (rows[0] if rows else None) if one else rows


def execute(sql,params=None):
    with get_conn() as conn:
        with conn.cursor() as cursor:
            cursor.execute(sql,params or ())
            if sql.strip().upper().startswith('INSERT'):
                return cursor.lastrowid
            return cursor.rowcount

