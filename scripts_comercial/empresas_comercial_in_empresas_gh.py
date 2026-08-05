"""
Script que compara las empresas de la base de datos productiva actual del cmi alianza con la base de datos comercial antigua y muestra que 
empresas de comercial antiagua existen dentro de la base de datos productiva actual y cuales no.
"""
from conexionDBs.db_comercial_old import get_connection_comercial_db as get_connection_comercial_old
from conexionDBs.db_cmi_new import get_connection_new_db as get_connection_cmi_new

def get_empresas_comercial(conn):
    try:
        cursor = conn.cursor(dictionary = True)
        query = """SELECT * FROM general"""
        cursor.execute(query)
        return cursor.fetchall()
    except Exception as e:
        print(f"Ocurrio un error: {e}")
        return []
    finally:
        cursor.close()

def get_empresas_cmi(conn):
    try:
        cursor = conn.cursor(dictionary = True)
        query = """SELECT * FROM empresa"""
        cursor.execute(query)
        return cursor.fetchall()
    except Exception as e:
        print(f"Ocurrio un error: {e}")
        return []
    finally:
        cursor.close()


def _normalizar_nit(nit):
    """Normaliza el nit SOLO para comparar (quita espacios, guiones, puntos)."""
    if nit is None:
        return None
    nit_limpio = str(nit).strip().replace("-", "").replace(".", "").replace(" ", "")
    return nit_limpio or None


def compare_empresas(empresas_comercial, empresas_cmi):
    """
    Compara las empresas de la base comercial antigua (tabla `general`)
    contra las de cmi_new (tabla `empresas`) usando el NIT como llave.

    Retorna un diccionario con:
      - 'existentes': empresas de comercial que YA están en cmi_new
      - 'faltantes': empresas de comercial que NO están en cmi_new (hay que crearlas)
    """
    nits_cmi = {
        _normalizar_nit(empresa.get("nit"))
        for empresa in empresas_cmi
        if empresa.get("nit") is not None
    }

    existentes = []
    faltantes = []

    for empresa in empresas_comercial:
        nit_normalizado = _normalizar_nit(empresa.get("nit"))

        if not nit_normalizado:
            # Sin nit no podemos comparar de forma confiable, se marca como faltante
            faltantes.append(empresa)
            continue

        if nit_normalizado in nits_cmi:
            existentes.append(empresa)
        else:
            faltantes.append(empresa)

    print(f"Total empresas comercial (antigua): {len(empresas_comercial)}")
    print(f"Existentes en cmi_new: {len(existentes)}")
    print(f"Faltantes (para crear) en cmi_new: {len(faltantes)}")

    return {
        "existentes": existentes,
        "faltantes": faltantes,
    }


def mapear_empresa_faltante(empresa_general):
    """
    Convierte un registro de la tabla `general` (comercial antigua)
    al formato de columnas de la tabla `empresas` (cmi_new), listo
    para insertar.
    """
    estado_texto = (empresa_general.get("Estado") or "").strip().upper()
    estado_cmi = 1 if estado_texto == "ACTIVO" else 0

    telefono = empresa_general.get("telempresa") or empresa_general.get("telmovil") or ""

    # Se inserta el nit tal cual viene en `general` (con su formato original,
    # incluyendo el guion si lo tiene), solo se le quitan espacios sobrantes.
    nit_original = (empresa_general.get("nit") or "").strip()

    return {
        "nit": nit_original,
        "nombre_empresa": empresa_general.get("nombre"),
        "actividad": empresa_general.get("actividad"),
        "direccion": empresa_general.get("direccion"),
        "barrio": empresa_general.get("barrio"),
        "telefono": telefono,
        "ciudad": empresa_general.get("ciudad"),
        "estado": estado_cmi,
    }


def crear_empresas_faltantes(conn_cmi, empresas_faltantes):
    """
    Inserta en cmi_new (tabla `empresa`) las empresas que no existían.
    """
    cursor = conn_cmi.cursor()
    query = """
        INSERT INTO empresa
            (nit, nombre_empresa, actividad, direccion, barrio, telefono, ciudad, estado)
        VALUES
            (%(nit)s, %(nombre_empresa)s, %(actividad)s, %(direccion)s, %(barrio)s, %(telefono)s, %(ciudad)s, %(estado)s)
    """
    try:
        creadas = 0
        for empresa_general in empresas_faltantes:
            datos = mapear_empresa_faltante(empresa_general)
            if not datos["nit"]:
                # Evitamos crear empresas sin nit para no violar reglas de negocio
                print(f"Se omite empresa sin nit: {empresa_general.get('nombre')}")
                continue
            cursor.execute(query, datos)
            creadas += 1
        conn_cmi.commit()
        print(f"Empresas creadas: {creadas}")
    except Exception as e:
        conn_cmi.rollback()
        print(f"Ocurrio un error al crear empresas: {e}")
    finally:
        cursor.close()


if __name__ == "__main__":
    conn_comercial = get_connection_comercial_old()
    conn_cmi = get_connection_cmi_new()

    empresas_comercial = get_empresas_comercial(conn_comercial)
    empresas_cmi = get_empresas_cmi(conn_cmi)

    resultado = compare_empresas(empresas_comercial, empresas_cmi)

    print("\nEmpresas que faltan crear en cmi_new:")
    for e in resultado["faltantes"]:
        print(f"  NIT: {e.get('nit')} - {e.get('nombre')}")

    # Descomenta cuando quieras ejecutar la creación real:
    crear_empresas_faltantes(conn_cmi, resultado["faltantes"])

    conn_comercial.close()
    conn_cmi.close()