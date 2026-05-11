from conexionDBs.db_cmi_old import get_connection_old_db
from conexionDBs.db_cmi_new import get_connection_new_db
from datetime import datetime
import re


def extraer_campo(nombre_campo, texto):
    """Extrae el valor de un campo específico del string SQL."""
    # Busca: campo='valor' — captura todo hasta la siguiente coma o comilla de cierre
    patron = rf"{nombre_campo}='([^']*)'"
    match = re.search(patron, texto)
    return match.group(1).strip() if match else None

def get_info_empresas_db_old(conn):
    try:
        cursor = conn.cursor(dictionary = True)
        query = """SELECT Nombre, nit, Fecha FROM wreg
            WHERE nombre LIKE '%Set actividad%'
            ORDER BY Fecha DESC"""
        
        cursor.execute(query)

        todos_wreg = cursor.fetchall()

        wreg_por_nit = {}

        for wreg in todos_wreg:
            nit_en_nombre = extraer_campo('nit', wreg['Nombre']) 
            fecha_ingreso = extraer_campo('fechaingreso', wreg['Nombre'])
            fecha_retiro = extraer_campo('fecharetiro', wreg['Nombre'])
            if nit_en_nombre and nit_en_nombre not in wreg_por_nit:
                wreg_por_nit[nit_en_nombre] = {
                    'nit': nit_en_nombre,
                    'fecha_ingreso': fecha_ingreso,
                    'fecha_retiro': fecha_retiro
                }

        return wreg_por_nit
    except Exception as e:
        print(f"se presento un error al obtener informacion de empressas en db antigua: {e}")
        return []
    finally:
        cursor.close()

def insert_info_adicional_new_db(conn, fecha_ingreso, fecha_retiro):
    try:
        cursor = conn.cursor()
        query = """INSERT INTO informacion_adicional_empresa (inicio_contrato, finalizacion_contrato)
                    VALUES (%s, %s)"""
        cursor.execute(query,(fecha_ingreso,fecha_retiro))
        print("se ha insertado la informacion adicional de la empresa")
        id_info_adicional = cursor.lastrowid
        
        return id_info_adicional
    except Exception as e:
        print(f"ocurrio un error al insertar la informacion adcional: {e}")
        conn.rollback()
    finally:
        cursor.close()

def insert_contrato_empresa_new_db(conn,id_empresa,id_info_adicional):
    try:
        cursor = conn.cursor()
        query = """INSERT INTO contrato_empresa (id_empresa, id_informacion_adicional_empresa, estado,created_at, updated_at)
                    VALUES (%s, %s, %s, %s, %s)"""
        
        cursor.execute(query,(id_empresa,id_info_adicional,1,datetime.now(),datetime.now()))
        print("se ha insertado el contrato de empresa")
        
    except Exception as e:
        print(f"se presento un error al insertar el contrato de empresa: {e}")
        
    finally:
        cursor.close()

def consult_nits_in_new_db(conn,data):
    try:
        cursor = conn.cursor(dictionary = True)

        query = """SELECT id_empresa FROM empresa WHERE nit = %s"""

        nits_no_existentes_new_db = []

        for item in data.values():
            cursor.execute(query, (item["nit"],))
            resultados = cursor.fetchall()
            
            if resultados:
                for resultado in resultados:
                    fecha_ingreso = item["fecha_ingreso"]
                    fecha_retiro = item["fecha_retiro"]

                    if fecha_retiro == "0000-00-000":
                        fecha_retiro = None

                    id_info_adicional = insert_info_adicional_new_db(conn,fecha_ingreso,fecha_retiro)
                    insert_contrato_empresa_new_db(conn, resultado["id_empresa"], id_info_adicional)

                    conn.commit()
            else:
                nits_no_existentes_new_db.append(item["nit"])
        
        print(f"Nits que no existen en nueva db:{len(nits_no_existentes_new_db)}")
        return nits_no_existentes_new_db
    except Exception as e:
        print(f"Se presento un error al consultar los nits en db nueva: {e}")
        conn.rollback()
    finally:
        cursor.close()

def main():
    old_conn = get_connection_old_db()
    new_conn = get_connection_new_db()

    info_empresas_old = get_info_empresas_db_old(old_conn)

    resultado_consulta_nits = consult_nits_in_new_db(new_conn, info_empresas_old)

    print(f"Nits que no se encontraron en nueva db: {resultado_consulta_nits}")


main()