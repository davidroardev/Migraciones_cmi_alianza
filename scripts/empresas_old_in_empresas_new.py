from conexionDBs.db_cmi_old import get_connection_old_db
from conexionDBs.db_cmi_new import get_connection_new_db

def get_empresas_old(conn):
    try:
        cursor = conn.cursor(dictionary = True)

        query ="""SELECT * from empresa"""
        
        cursor.execute(query)

        return cursor.fetchall()
    except Exception as e:
        print(f"se presento un error al conseguir empresas old db:{e}")
        return []
    finally:
        cursor.close()


def insert_empresas_faltantes_new_db(conn,nit,nombre_empresa,estado):
    try:
        cursor = conn.cursor()
        
        query = """INSERT INTO empresa (nit,nombre_empresa,estado)
                    VALUES (%s,%s,%s)"""
        
        cursor.execute(query,(nit,nombre_empresa,estado))
        print("se ha insertado una nueva empresa")
    except Exception as e:
        print(f"ocurrio un error al insertar la empresa en nueva db: {e}")
    finally:
        cursor.close()


def consult_old_empresa_in_new_empresa(conn,data):
    try:
        estados_map ={
            "ACTIVO" : 1,
            "INACTIVO" : 0
        }
        
        cursor = conn.cursor()
        query_comparacion = """SELECT * FROM empresa where nit = %s and nombre_empresa = %s"""

        empresas_insertadas = 0

        empresas_insertadas_map = []
        
        for item in data:
            estado_data = item["Estado"]
            estado_id = estados_map.get(estado_data)
            cursor.execute(query_comparacion,(item["nit"], item["Nombre"]))
            resultado = cursor.fetchall()
            if not resultado:
                insert_empresas_faltantes_new_db(conn,item["nit"],item["Nombre"],estado_id)
                empresas_insertadas +=1
                empresas_insertadas_map.append({
                    "nit": item["nit"],
                    "nombre":item["Nombre"]
                })

        conn.commit()
        
        print(f"se insertaron {empresas_insertadas} empresas")
        return empresas_insertadas_map
    except Exception as e:
        print(f"no se pudo realizar el proceso de comparacion e insercion de empresas: {e}")
        conn.rollback()
    finally:
        cursor.close()

def main():
    old_conn = get_connection_old_db()
    new_conn = get_connection_new_db()

    empresas_old = get_empresas_old(old_conn)

    empresas_insert = consult_old_empresa_in_new_empresa(new_conn,empresas_old)

    print(f"se insertaron las siguientes empresas: {empresas_insert}")


main()