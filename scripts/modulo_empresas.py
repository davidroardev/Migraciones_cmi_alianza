from conexionDBs.db_cmi_old import get_connection_old_db
from conexionDBs.db_cmi_new import get_connection_new_db
from datetime import datetime
import re


def get_empresas_old_db(conn):
    try:
        cursor = conn.cursor(dictionary = True)

        query = """SELECT nit, Nombre FROM empresa2021"""

        cursor.execute(query)

        return cursor.fetchall()
    
    except Exception as e:
        print (f"Error al obtener empresas de la db antigua:{e}")
        return []
    finally:
        cursor.close()


def extraer_campo(nombre_campo, texto):
    """Extrae el valor de un campo específico del string SQL."""
    # Busca: campo='valor' — captura todo hasta la siguiente coma o comilla de cierre
    patron = rf"{nombre_campo}='([^']*)'"
    match = re.search(patron, texto)
    return match.group(1).strip() if match else None

def transform_data(rows, conn):
    try:
        data = []
        cursor = conn.cursor(dictionary=True, buffered=True)

        print("Cargando registros de wreg... (esto puede tomar unos segundos)")

        # ✅ Una sola query a wreg — aunque sean muchos registros,
        # es infinitamente mejor que 312 queries con full table scan
        query = """
            SELECT Nombre, nit, Fecha FROM wreg
            WHERE nombre LIKE '%Set actividad%'
            ORDER BY Fecha DESC
        """
        cursor.execute(query)
        todos_wreg = cursor.fetchall()

        print(f"Registros cargados: {len(todos_wreg)}")

        # ✅ Indexar en memoria por nit para búsqueda O(1)
        # Como viene ORDER BY Fecha DESC, el primero que encontremos por nit es el más reciente
        wreg_por_nit = {}
        for r in todos_wreg:
            nit_en_nombre = extraer_campo('nit', r['Nombre']) 
            if nit_en_nombre and nit_en_nombre not in wreg_por_nit:
                wreg_por_nit[nit_en_nombre] = r

        print(f"NITs únicos en wreg: {len(wreg_por_nit)}")

        # ✅ Ahora el loop no toca la base de datos, todo es en memoria
        for row in rows:
            nit_empresa = str(row['nit'])
            result = wreg_por_nit.get(nit_empresa)

            if not result:
                print(f"Sin info adicional para nit: {nit_empresa}")
                data.append((
                    row['nit'],
                    row['Nombre'],
                    None, None, None, None,
                    1,
                    datetime.now(),
                    datetime.now(),
                    None
                ))
            else:
                nombre_raw = result['Nombre']
                actividad  = extraer_campo('actividad',  nombre_raw)
                ciudad     = extraer_campo('ciudad',     nombre_raw)
                direccion  = extraer_campo('direccion',  nombre_raw)
                barrio     = extraer_campo('barrio',     nombre_raw)
                telempresa = extraer_campo('telempresa', nombre_raw)
                telmovil   = extraer_campo('telmovil',   nombre_raw)

                data.append((
                    row['nit'],
                    row['Nombre'],
                    actividad,
                    direccion,
                    barrio,
                    telempresa if telempresa else telmovil,
                    1,
                    datetime.now(),
                    datetime.now(),
                    ciudad
                ))

        return data

    except Exception as e:
        print(f"Error al transformar los datos de las empresas: {e}")
        return []
    finally:
        cursor.close()


def insert_empresas_new_db(conn,data):
    try:
        cursor = conn.cursor()
        query = """INSERT INTO empresa(
            nit,
            nombre_empresa,
            actividad,
            direccion,
            barrio,
            telefono,
            estado,
            created_at,
            updated_at,
            ciudad)
            VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
            """
        cursor.executemany(query,data)
        conn.commit()
        print(f"se insertaron {cursor.rowcount} empresas en db nueva")

    except Exception as e:
        print (f"Error al insertar las empresas en la db nueva: {e}")
        cursor.rollback()
    finally:
        cursor.close()


def migrate ():
    conn_old = get_connection_old_db()
    conn_new = get_connection_new_db()

    empresas_old = get_empresas_old_db(conn_old)

    if not empresas_old:
        print("No se encontraron empresas en db antigua")
        return None
    
    data = transform_data(empresas_old, conn_old)

    insert_empresas_new_db(conn_new, data)



migrate()