from conexionDBs.db_cmi_old import get_connection_old_db
from conexionDBs.db_cmi_new import get_connection_new_db
from datetime import datetime
import random
import re

def get_contratos_data(conn):
    try:
        cursor = conn.cursor(dictionary=True)
        query = """SELECT ctr.id_contrato, c.numero_identificacion   from contratos as ctr 
                    inner join colaborador c on ctr.id_colaborador  = c.id_colaborador 
                    where ctr.id_contrato > 15"""
        cursor.execute(query)
        return cursor.fetchall()
    except Exception as e:
        print(f"Se presento un error al traer la informacion de contratos de db nueva: {e}")
        return []
    finally:
        cursor.close()

def create_contratos_list(data):
    try:
        contratos_list = {}
        for item in data:
            nit = item["numero_identificacion"]
            id_contrato = item["id_contrato"]

            if nit not in contratos_list:
                contratos_list[nit] = []
            
            contratos_list[nit].append(id_contrato)

        for nit in contratos_list:
            contratos_list[nit].sort()

        return contratos_list
    except Exception as e:
        print(f"Error al crear el mapa de contratos: {e}")
        return {}
    

def get_categorias_docs(conn):
    try:
        categorias = {}
        cursor = conn.cursor(dictionary = True)
        query = """SELECT id, nombre from categorias"""
        
        cursor.execute(query)
        resultados = cursor.fetchall()

        for resultado in resultados:
            categorias[resultado["nombre"]] = resultado["id"]
    
        return categorias
    except Exception as e:
        print(f"error al obtener las categorias de db:{e}")
        return []
    finally:
        cursor.close()


def get_anexos_old_db(conn,nits):
    try:
        cursor = conn.cursor(dictionary = True)
        
        if not nits:
            return []
        
        placeholders = ','.join(['%s']* len(nits))

        query = f"""SELECT * FROM anexos
                WHERE nit IN ({placeholders})"""
        cursor.execute(query,nits)
        return cursor.fetchall()
    except Exception as e:
        print(f"Se presento un error al obtener los anexos de db antigua: {e}")
        return []
    finally:
        cursor.close()

def extract_contract_number(texto):
    try:
        match = re.search(r'(\d+)', texto)
        if match:
            return int(match.group(1))
        return None
    except:
        return None
    

def get_nombre_original(ruta):
    try:
        return ruta.split("/")[-1]
    except Exception as e:
        print(f"Error al extraer el nombre del archivo en {ruta}: {e}")
        return None

def insert_data_anexos_new_db(conn, data_anexo, categorias_map, contratos_list):
    try:
        insertados = 0

        cursor = conn.cursor()

        query_insert_anexos = """INSERT INTO documentos (
                                nombre_original, 
                                nombre_archivo,  
                                ruta_completa,   
                                area_id,         
                                categoria_id,    
                                anio,            
                                extension,       
                                descripcion,     
                                usuario_carga_id,
                                estado,          
                                created_at,      
                                updated_at,      
                                owner_type,      
                                owner_id,         
                                url_base_id)     
                                VALUES 
                                (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)"""
        
        errores_nit_anexo_sin_contrato = 0

        error_no_numero_de_contrato = 0

        error_mas_anexos_que_contratos = 0

        for item in data_anexo:
            nit = item["nit"]
            contratos = contratos_list.get(nit)

            categoria_nombre = item["tipo"]
            categoria_id = categorias_map.get(categoria_nombre, 223)

            ruta_completa= item["ruta"]
            nombre_original = get_nombre_original(ruta_completa)

            if not nombre_original:
                nombre_original = item["ruta"]

            extension = nombre_original.rsplit('.', 1)[-1] if '.' in nombre_original else 'pdf'


            if not contratos:
                errores_nit_anexo_sin_contrato +=1
                continue

            numero_contrato = extract_contract_number(item["contrato"])

            if not numero_contrato:
                error_no_numero_de_contrato +=1
                continue

            indice = numero_contrato - 1

            if indice >= len(contratos):
                error_mas_anexos_que_contratos +=1
                continue

            id_contrato = contratos[indice]
            
            cursor.execute(query_insert_anexos,(
                nombre_original,
                nombre_original,
                item["ruta"],
                10,
                categoria_id,
                item["fecha"].year if item["fecha"] else datetime.now().year,
                extension,
                "migracion db anterior",
                13,
                1 if item ["Estado"] == "A" else 0,
                item["fecha"],
                datetime.now(),
                "contrato",
                id_contrato,
                2
            ))

            insertados +=1

        conn.commit()
        print(f"Se insertaron {insertados} anexos a la nueva db")
        
        print(f"""Se presentaron los sigientes errores: 
                Errores de nit de anexo sin contrato: {errores_nit_anexo_sin_contrato}
                Errores donde no se encontro el numero de contrato: {error_no_numero_de_contrato}
                Errores de cantidad de contratos anexo mayo a contratos existentes: {error_mas_anexos_que_contratos}""")
        
    except Exception as e:
        print(f"No se logro hacer la insercion de la data a nueva db:{e}")
        return []
    
    finally:
        cursor.close()


def main ():
    try:
        old_conn = get_connection_old_db()
        new_conn = get_connection_new_db()

        data = get_contratos_data(new_conn)
        objeto_contratos = create_contratos_list(data)

        nits = list(objeto_contratos.keys())

        anexos = get_anexos_old_db(old_conn, nits)

        categorias_map = get_categorias_docs(new_conn)
        
        insert_data_anexos_new_db(new_conn,anexos,categorias_map, objeto_contratos)

    except Exception as e:
        print(f"Error en la ejecución principal: {e}")

main()