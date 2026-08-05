"""
Script que migra los registros de la tabla `anexos` (comercial antigua)
hacia la tabla `documentos` (cmi_new), creando los contratos de empresa
(`contrato_empresa` + `informacion_adicional_empresa`) que hagan falta.
"""
import os
import re

from conexionDBs.db_comercial_old import get_connection_comercial_db as get_connection_comercial_old
from conexionDBs.db_cmi_new import get_connection_new_db as get_connection_cmi_new

AREA_ID_FIJO = 10
USUARIO_CARGA_ID_FIJO = 13
URL_BASE_ID_FIJO = 2
OWNER_TYPE_FIJO = "contratoEmpresa"

# Cambia a False cuando quieras que el script SI escriba en la base de datos.
DRY_RUN = False


# ---------------------------------------------------------------------------
# Lecturas
# ---------------------------------------------------------------------------

def get_anexos(conn):
    try:
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT * FROM anexos ORDER BY anexo ASC")
        return cursor.fetchall()
    except Exception as e:
        print(f"Ocurrio un error obteniendo anexos: {e}")
        return []
    finally:
        cursor.close()


def get_empresas_cmi(conn):
    try:
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT id_empresa, nit FROM empresa")
        return cursor.fetchall()
    except Exception as e:
        print(f"Ocurrio un error obteniendo empresas: {e}")
        return []
    finally:
        cursor.close()


def get_categorias_cmi(conn):
    try:
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT id, nombre FROM categorias")
        return cursor.fetchall()
    except Exception as e:
        print(f"Ocurrio un error obteniendo categorias: {e}")
        return []
    finally:
        cursor.close()


def get_contratos_empresa_existentes(conn):
    """Contratos que YA existían antes de correr esta migración."""
    try:
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT id_contrato_empresa, id_empresa FROM contrato_empresa")
        return cursor.fetchall()
    except Exception as e:
        print(f"Ocurrio un error obteniendo contrato_empresa: {e}")
        return []
    finally:
        cursor.close()


# ---------------------------------------------------------------------------
# Helpers de transformación
# ---------------------------------------------------------------------------

def normalizar_nit(nit):
    if nit is None:
        return None
    limpio = str(nit).strip().replace("-", "").replace(".", "").replace(" ", "")
    return limpio or None


def extraer_nombre_archivo(ruta):
    if not ruta:
        return ""
    return os.path.basename(str(ruta).strip().replace("\\", "/"))


def extraer_extension(nombre_archivo):
    if not nombre_archivo:
        return ""
    _, ext = os.path.splitext(nombre_archivo)
    return ext.lstrip(".").lower()


def extraer_numero_contrato(texto_contrato):
    """
    Extrae el numero de contrato desde el texto de anexos.contrato,
    ej: 'Contrato Numero 2' -> 2. Si no encuentra numero, asume 1
    (la mayoria de registros son el primer contrato).
    """
    if not texto_contrato:
        return 1
    match = re.search(r"(\d+)", str(texto_contrato))
    if match:
        return int(match.group(1))
    return 1


def mapear_estado_anexo(estado_anexo):
    """A -> 1 (activo), I -> 0 (inactivo). Cualquier otro valor -> 0."""
    if not estado_anexo:
        return 0
    return 1 if str(estado_anexo).strip().upper() == "A" else 0


def transformar_ruta_completa(ruta_original):
    """
    Toma la ruta original de anexos (ej: 'Documentos/824/archivo.pdf')
    y le inserta 'Empresa' justo despues de 'Documentos', conservando
    el numero de carpeta y el nombre de archivo tal cual venian.
    Resultado: 'Documentos/Empresa/824/archivo.pdf'
    """
    if not ruta_original:
        return ""

    ruta_normalizada = str(ruta_original).strip().replace("\\", "/")

    if ruta_normalizada.lower().startswith("documentos/"):
        resto = ruta_normalizada[len("documentos/"):]
        return f"Documentos/Empresa/{resto}"

    # Si la ruta no viene con el prefijo esperado, se antepone igual
    return f"Documentos/Empresa/{ruta_normalizada}"


def buscar_categoria_id(tipo_anexo, categorias_cmi):
    if not tipo_anexo:
        return None
    tipo_normalizado = str(tipo_anexo).strip().lower()
    for categoria in categorias_cmi:
        nombre_categoria = str(categoria.get("nombre") or "").strip().lower()
        if nombre_categoria == tipo_normalizado:
            return categoria.get("id")
    return None


# ---------------------------------------------------------------------------
# Creación de contratos (respeta DRY_RUN)
# ---------------------------------------------------------------------------

def crear_informacion_adicional_empresa(conn, fecha_inicio, contador_simulado):
    if DRY_RUN:
        contador_simulado["info_adicional"] += 1
        id_simulado = f"SIMULADO_INFO_{contador_simulado['info_adicional']}"
        print(f"  [DRY_RUN] Crearia informacion_adicional_empresa "
              f"(inicio_contrato={fecha_inicio}) -> id={id_simulado}")
        return id_simulado

    cursor = conn.cursor()
    query = """
        INSERT INTO informacion_adicional_empresa (inicio_contrato, finalizacion_contrato)
        VALUES (%s, NULL)
    """
    try:
        cursor.execute(query, (fecha_inicio,))
        conn.commit()
        return cursor.lastrowid
    finally:
        cursor.close()


def crear_contrato_empresa(conn, id_empresa, id_informacion_adicional_empresa, contador_simulado):
    if DRY_RUN:
        contador_simulado["contrato"] += 1
        id_simulado = f"SIMULADO_CONTRATO_{contador_simulado['contrato']}"
        print(f"  [DRY_RUN] Crearia contrato_empresa "
              f"(id_empresa={id_empresa}, id_informacion_adicional_empresa={id_informacion_adicional_empresa}, estado=1) "
              f"-> id={id_simulado}")
        return id_simulado

    cursor = conn.cursor()
    query = """
        INSERT INTO contrato_empresa (id_empresa, id_informacion_adicional_empresa, estado)
        VALUES (%s, %s, 1)
    """
    try:
        cursor.execute(query, (id_empresa, id_informacion_adicional_empresa))
        conn.commit()
        return cursor.lastrowid
    finally:
        cursor.close()


def obtener_o_crear_contrato(
    conn_cmi,
    id_empresa,
    nit_normalizado,
    numero_contrato,
    fecha_inicio,
    contratos_creados_en_este_run,      # dict {(nit, numero): id_contrato_empresa}
    contratos_existentes_por_empresa,   # dict {id_empresa: [id_contrato_empresa, ...]}
    contador_simulado,
):
    clave = (nit_normalizado, numero_contrato)

    # 1. Si ya se creó/usó un contrato para este nit + numero en esta corrida, se reutiliza
    if clave in contratos_creados_en_este_run:
        return contratos_creados_en_este_run[clave]

    # 2. Solo para el "contrato numero 1" se valida contra contratos YA existentes en cmi
    if numero_contrato == 1:
        contratos_previos = contratos_existentes_por_empresa.get(id_empresa, [])
        if contratos_previos:
            id_contrato = contratos_previos[0]
            contratos_creados_en_este_run[clave] = id_contrato
            return id_contrato

    # 3. No existe -> se crea informacion_adicional_empresa + contrato_empresa
    id_info_adicional = crear_informacion_adicional_empresa(conn_cmi, fecha_inicio, contador_simulado)
    id_contrato_nuevo = crear_contrato_empresa(conn_cmi, id_empresa, id_info_adicional, contador_simulado)

    contratos_creados_en_este_run[clave] = id_contrato_nuevo
    return id_contrato_nuevo


# ---------------------------------------------------------------------------
# Creación del documento (respeta DRY_RUN)
# ---------------------------------------------------------------------------

def construir_documento(anexo, owner_id, categoria_id):
    nombre_archivo = extraer_nombre_archivo(anexo.get("ruta"))
    extension = extraer_extension(nombre_archivo)
    anio = anexo.get("fecha").year if anexo.get("fecha") else None

    return {
        "nombre_original": nombre_archivo,
        "nombre_archivo": nombre_archivo,
        "ruta_completa": transformar_ruta_completa(anexo.get("ruta")),
        "area_id": AREA_ID_FIJO,
        "categoria_id": categoria_id,
        "anio": anio,
        "extension": extension,
        "tamanio": None,
        "descripcion": None,
        "usuario_carga_id": USUARIO_CARGA_ID_FIJO,
        "estado": mapear_estado_anexo(anexo.get("Estado")),
        "owner_type": OWNER_TYPE_FIJO,
        "owner_id": owner_id,
        "url_base_id": URL_BASE_ID_FIJO,
    }


def insertar_documento(conn, datos):
    if DRY_RUN:
        print(f"  [DRY_RUN] Crearia documento -> owner_id={datos['owner_id']} "
              f"nombre_archivo='{datos['nombre_archivo']}' categoria_id={datos['categoria_id']} "
              f"ruta_completa='{datos['ruta_completa']}' estado={datos['estado']}")
        return

    cursor = conn.cursor()
    query = """
        INSERT INTO documentos
            (nombre_original, nombre_archivo, ruta_completa, area_id, categoria_id,
             anio, extension, tamanio, descripcion, usuario_carga_id, estado,
             owner_type, owner_id, url_base_id)
        VALUES
            (%(nombre_original)s, %(nombre_archivo)s, %(ruta_completa)s, %(area_id)s, %(categoria_id)s,
             %(anio)s, %(extension)s, %(tamanio)s, %(descripcion)s, %(usuario_carga_id)s, %(estado)s,
             %(owner_type)s, %(owner_id)s, %(url_base_id)s)
    """
    try:
        cursor.execute(query, datos)
        conn.commit()
    finally:
        cursor.close()


# ---------------------------------------------------------------------------
# Orquestador
# ---------------------------------------------------------------------------

def main():
    if DRY_RUN:
        print("=" * 70)
        print("MODO DRY_RUN ACTIVADO: no se escribira nada en la base de datos")
        print("=" * 70)

    conn_comercial = get_connection_comercial_old()
    conn_cmi = get_connection_cmi_new()

    anexos = get_anexos(conn_comercial)
    empresas_cmi = get_empresas_cmi(conn_cmi)
    categorias_cmi = get_categorias_cmi(conn_cmi)
    contratos_existentes = get_contratos_empresa_existentes(conn_cmi)

    # nit normalizado -> id_empresa
    empresa_por_nit = {
        normalizar_nit(e.get("nit")): e.get("id_empresa")
        for e in empresas_cmi
        if e.get("nit") is not None
    }

    # id_empresa -> [ids de contrato_empresa preexistentes]
    contratos_existentes_por_empresa = {}
    for c in contratos_existentes:
        contratos_existentes_por_empresa.setdefault(c["id_empresa"], []).append(c["id_contrato_empresa"])

    contratos_creados_en_este_run = {}
    contador_simulado = {"info_adicional": 0, "contrato": 0}

    creados = 0
    omitidos_sin_empresa = []
    omitidos_sin_categoria = []

    for anexo in anexos:
        nit_normalizado = normalizar_nit(anexo.get("nit"))
        id_empresa = empresa_por_nit.get(nit_normalizado)

        if id_empresa is None:
            omitidos_sin_empresa.append(anexo)
            continue

        categoria_id = buscar_categoria_id(anexo.get("tipo"), categorias_cmi)
        if categoria_id is None:
            omitidos_sin_categoria.append(anexo)
            continue

        numero_contrato = extraer_numero_contrato(anexo.get("contrato"))

        if DRY_RUN:
            print(f"\nAnexo id={anexo.get('anexo')} nit={anexo.get('nit')} "
                  f"contrato='{anexo.get('contrato')}' (numero={numero_contrato})")

        owner_id = obtener_o_crear_contrato(
            conn_cmi,
            id_empresa,
            nit_normalizado,
            numero_contrato,
            anexo.get("fecha"),
            contratos_creados_en_este_run,
            contratos_existentes_por_empresa,
            contador_simulado,
        )

        datos_documento = construir_documento(anexo, owner_id, categoria_id)
        insertar_documento(conn_cmi, datos_documento)
        creados += 1

    print("\n" + "=" * 70)
    print(f"Documentos {'que se crearian' if DRY_RUN else 'creados'}: {creados}")
    if DRY_RUN:
        print(f"Contratos nuevos que se crearian: {contador_simulado['contrato']}")

    print(f"\nOmitidos por empresa no encontrada (nit no existe en cmi): {len(omitidos_sin_empresa)}")
    for a in omitidos_sin_empresa:
        print(f"  anexo id={a.get('anexo')} nit={a.get('nit')}")

    print(f"\nOmitidos por categoria no encontrada (tipo sin match): {len(omitidos_sin_categoria)}")
    for a in omitidos_sin_categoria:
        print(f"  anexo id={a.get('anexo')} tipo='{a.get('tipo')}'")

    conn_comercial.close()
    conn_cmi.close()


if __name__ == "__main__":
    main()