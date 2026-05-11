from conexionDBs.db_cmi_new import get_connection_new_db
from conexionDBs.db_cmi_old import get_connection_old_db
from datetime import datetime


def get_categorias_old_db(conn):
    try:
        cursor = conn.cursor(dictionary = True)
        query = """ SELECT Nombre FROM tipodoc"""
        cursor.execute(query)
        return cursor.fetchall()    
    except Exception as e:
        print (f"Se presento un error al obtener las categorias de db antigua: {e}")
        return []
    
    finally:
        cursor.close()


def insert_categorias_new_db(conn,categorias):
    try:
        cursor = conn.cursor()

        query = """INSERT INTO categorias (nombre, estado) VALUES (%s,1)"""

        values = [(categoria['Nombre'],) for categoria in categorias]

        cursor.executemany(query,values)
        conn.commit()
        print (f"Se insertaron {cursor.rowcount} categorias dentro de la db nueva")
    except Exception as e:
        print (f"Se presento un error al insertar las categorias en la db nueva: {e}")
        conn.rollback()
    finally:
        cursor.close()

def migracion():
    conn_old = get_connection_old_db()
    conn_new = get_connection_new_db()

    categorias = get_categorias_old_db(conn_old)

    if not categorias:
        print("No se encontraron categorias en la db old")
        return None
    
    insert_categorias_new_db(conn_new, categorias)

    conn_old.close()
    conn_new.close()


migracion()