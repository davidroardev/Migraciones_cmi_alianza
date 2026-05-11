from conexionDBs.db_cmi_old import get_connection_old_db
from conexionDBs.db_cmi_new import get_connection_new_db
from datetime import datetime

def get_empresas_old_db(conn):
    try:
        cursor = conn.cursor(dictionary = True)
        query = """SELECT nit from empresa"""
        cursor.execute(query)
        return cursor.fetchall()
    except Exception as e:
        print(f"Se presento un error al obtener las empresas de db antigua: {e}")
        return []
    finally:
        cursor.close()

def get_colaboradores_old_db(conn):
    try:
        cursor = conn.cursor(dictionary=True)
        query = """SELECT nit from ageneral"""
        cursor.execute(query,)
        return cursor.fetchall()
    except Exception as e:
        print(f"Se presento un error al consultar los nit de los colaboradores: {e}")
        return []
    finally:
        cursor.close()

def consult_empresas_aadicional(conn,data):
    try:
        total = 0
        cursor = conn.cursor(dictionary=True)
        query = """SELECT * FROM aadicional WHERE nit = %s """
        existing_data = []
        for item in data:
            nit_actual = item["nit"]
            cursor.execute(query,(nit_actual,))
            existe = cursor.fetchall()
            if existe:
                total += 1
                existing_data.append(existe)
            else:
                pass
        if total == 0:
            return "ningun nit de empresa esta dentro de aadcional"
        
        return f"Se obtuvieron {total} de empresas dentro de aadicional"
    except Exception as e:
        print(f"No se pudo validar los nit de las empresas: {e}")
        return []
    finally:
        cursor.close()

def get_colaborador_new_db(conn):
    try:
        cursor = conn.cursor(dictionary=True)
        query = """SELECT numero_identificacion FROM colaborador"""
        cursor.execute(query)
        return cursor.fetchall()
    except Exception as e:
        print(f"Se presento un error al obtener los colaboradores de la nueva db:{e}")
        return[]
    finally:
        cursor.close()

def consult_colaboradores_aadicional(conn,colaboradores):
    try:
        cursor = conn.cursor(dictionary=True)
        nits = [c ["numero_identificacion"] for c in colaboradores]

        if not nits:
            return []
        
        placeholders = ','.join(['%s'] * len(nits))

        query = f"""
                SELECT *
                FROM aadicional
                WHERE nit IN ({placeholders})
                """
        
        cursor.execute(query,tuple(nits))
        resultados = cursor.fetchall()
        return resultados
    except Exception as e:
        print(f"Surgio un error al consultar contratos en db vieja: {e}")
        return []
    finally:
        cursor.close()

def get_colaborador_id_and_number(conn):
    try:
        colaboradores = {}
        cursor = conn.cursor(dictionary=True)
        query = """SELECT id_colaborador, numero_identificacion 
                FROM colaborador"""
        cursor.execute(query)
        resultados = cursor.fetchall()

        for resultado in resultados:
            colaboradores[resultado["numero_identificacion"]] = resultado["id_colaborador"]

        return colaboradores
    except Exception as e:
        print("No se pudo crear el objeto de colaboradores:{e}")
        return []
    finally:
        cursor.close()

def get_empresa_id_and_name(conn):
    try:
        empresas = {}
        cursor = conn.cursor(dictionary=True)
        query = """SELECT id_empresa, nombre_empresa FROM
                empresa"""
        cursor.execute(query)
        resultados = cursor.fetchall()
        for resultado in resultados:
            empresas[resultado["nombre_empresa"].strip().upper()] = resultado["id_empresa"]
        return empresas
    except Exception as e:
        print(f"Ocurrio un error al crear el objeto de empresa:{e}")
        return []
    finally:
        cursor.close()

def insert_contrato_data(conn, data,colaboradores_map, empresas_map):
    try:
        cursor = conn.cursor()
        insert_infoAdicional_query = """INSERT INTO informacion_adicional_colaborador 
                                    (cargo,
                                    eps,
                                    fondo,
                                    caja_compensacion,
                                    salario_basico,
                                    sub_transporte,
                                    bono_servicio,
                                    factor_prestacional,
                                    bono_salud_y_vivienda,
                                    medios_transporte,
                                    prima_riesgo,
                                    auxilio_formacion,
                                    comision_fija,
                                    productividad_fija,
                                    tiempo_extra_fijo,
                                    bono_mercado,
                                    auxilio_equipo,
                                    recargo_nocturno,
                                    trans_adicional,
                                    cajaUbica,
                                    carpetaIn,
                                    carpetaFin,
                                    fecha_inicial,
                                    fecha_terminacion)
                                    VALUES 
                                    (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,
                                        %s,%s,%s,%s,%s,%s,%s,%s,%s,%s)"""
        
        insert_contrato_query = """ INSERT INTO contratos
                                    (id_empresa,
                                    id_colaborador,
                                    id_informacion_adicional,
                                    inicio_contrato,
                                    finalizacion_contrato,
                                    estado,
                                    motivo_inactivacion,
                                    created_at,
                                    updated_at)
                                    VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)"""
        
        insert_new_empresa_query = """INSERT INTO empresa (nit, nombre_empresa,created_at, updated_at)
                                    VALUES (%s,%s,%s,%s)"""
        
        estados_map = {
            'INACTIVO':0,
            'ACTIVO':1
        }

        colaborador_not_found = 0

        for item in data:
            print(item)
            nit = item["nit"]
            id_colaborador = colaboradores_map.get(nit)

            if not id_colaborador:
                colaborador_not_found +=1
                continue

            nombre_empresa = item["empresa"].strip().upper()
            id_empresa = empresas_map.get(nombre_empresa)
            
            if not id_empresa:
                cursor.execute(insert_new_empresa_query,(
                    0,
                    nombre_empresa,
                    datetime.now(),
                    datetime.now()
                ))
                
                id_empresa = cursor.lastrowid
                empresas_map[nombre_empresa] = id_empresa

            
            
            estado = item["Estado"]
            numero_estado = estados_map.get(estado)

            cursor.execute(insert_infoAdicional_query,(
                item["cargo"],
                item["eps"],
                item["fondo"],
                item["caja"],
                item["campo1"],         #salariobasico
                item["campo2"],         #sub_transporte
                item["campo3"],         #bono_servicio
                item["campo4"],         #factor_presatacional
                item["campo5"],         #bono_salud_y_vivienda
                item["campo6"],         #medios_transporte
                item["campo7"],         #prima_riesgo
                item["campo8"],         #auxilio_formacion
                item["campo9"],         #comision_fija
                item["campo10"],        #productividad_fija
                item["campo11"],        #tiempo_extra_fijo
                item["campo12"],        #bono_mercado
                item["campo13"],        #auxilio_equipo
                item["campo14"],        #recargo_nocturno
                item["campo15"],         #trans_adicional
                item["cajaubica"],
                item["CarpetaIn"],
                item["CarpetaFin"],
                item["fechainicia"],
                item["fechatermina"]
            ))

            id_info_adcional = cursor.lastrowid

            motivo_inactivacion = "Inactivo desde db anterior" if numero_estado == 0 else None

            cursor.execute(insert_contrato_query,(
                id_empresa,
                id_colaborador,
                id_info_adcional,
                item["fechainicia"],
                item["fechatermina"],
                numero_estado,
                motivo_inactivacion,
                datetime.now(),
                datetime.now()
            ))
        conn.commit()
        print(f"SE migraron todos los registros de Aadicional , no se hallaron {colaborador_not_found} colaboradores")
    except Exception as e:
        print(f"se presento un error en el proceso de insercion: {e}")
        conn.rollback()
    finally:
        cursor.close()

def main():
    new_conn = get_connection_new_db()
    old_conn = get_connection_old_db()

    colaboradores = get_colaborador_new_db(new_conn)

    resultados = consult_colaboradores_aadicional(old_conn, colaboradores)

    colaboradores_map= get_colaborador_id_and_number(new_conn)
    empresas_map= get_empresa_id_and_name(new_conn)

    insert_contrato_data(new_conn,resultados,colaboradores_map,empresas_map)
    
    print("Migracion de modulo completada")

main()