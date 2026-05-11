from conexionDBs.db_cmi_old import get_connection_old_db
from conexionDBs.db_cmi_new import get_connection_new_db
from datetime import datetime

def get_colaboradores_old_db(conn):
    try:
        cursor = conn.cursor(dictionary= True)
        query = """ SELECT 
            tipodoc,
            nit,
            prinombre,
            segnombre,
            priapellido,
            segapellido,
            fechana,
            genero,
            empresa,
            direccion,
            ciudad,
            barrio,
            estadocivil,
            telres,
            telmovil,
            Estado,
            estudios
            FROM ageneral"""
        
        cursor.execute(query)
        return cursor.fetchall()
    
    except Exception as e:
        print(f"Error al obtener colaboradores: {e}")
        return []
    finally:
        cursor.close()


def transform_data(rows):
    tipo_doc_map ={
        "CEDULA DE CIUDADANIA":1,
        "TARJETA DE IDENTIDAD":2,
        "PASAPORTE":3,
        "CEDULA DE EXTRANJERIA":4,
        "REGISTRO CIVIL":5,
        "ADULTO SIN IDENTIFICACION":6,
        "MENOR SIN IDENTIFICACION":7,
        "NUMERO UNICO DE IDENTIFICACION":8,
        "NIT":9
    }

    estado_map = {
        'ACTIVO':1,
        'INACTIVO':0
    }

    data = []

    for row in rows:
        data.append((
            tipo_doc_map.get(row['tipodoc'],1),
            row['nit'],
            row['prinombre'],
            row['segnombre'],
            row['priapellido'],
            row['segapellido'],
            row['fechana'],
            row['genero'],
            row['empresa'],
            row['direccion'],
            row['ciudad'],
            row['barrio'],
            row['estadocivil'],
            row['telres'],
            row['telmovil'],
            row['estudios'],
            estado_map.get(row['Estado'],0),
            datetime.now(),
            datetime.now()
        ))
    return data


def insert_colaboradores_new_db(conn,data):
    try:
        cursor = conn.cursor()

        query = """ INSERT INTO colaborador (
            id_tipo_identificacion,
            numero_identificacion,
            primer_nombre,
            segundo_nombre,
            primer_apellido,
            segundo_apellido,
            fecha_nacimiento,
            genero,
            empresa,
            direccion,
            ciudad,
            barrio,
            estado_civil,
            telefono_residencial,
            telefono_celular,
            estudios,
            estado,
            created_at,
            updated_at
            )
            VALUES(%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
            """
        
        cursor.executemany(query,data)
        conn.commit()

        print(f"Se insertaron {cursor.rowcount} colaboradores en la db")
    except Exception as e:
        conn.rollback()        
        print(f"Se produjo un error al insertar los colaboradores en nueva db:{e}")


def migrate():
    old_conn = get_connection_old_db()
    new_conn = get_connection_new_db()

    if not old_conn or not new_conn:
        print("❌ Error en conexiones")
        return

    rows = get_colaboradores_old_db(old_conn)

    if not rows:
        print("⚠️ No hay datos")
        return

    data = transform_data(rows)

    insert_colaboradores_new_db(new_conn, data)

    old_conn.close()
    new_conn.close()


migrate()