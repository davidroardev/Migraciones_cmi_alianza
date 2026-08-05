from conexionDBs.db_comercial_old import get_connection_comercial_db as get_connection_comercial_old
# TODO: reemplaza este import por el módulo/función real de conexión a ServiFile
from conexionDBs.db_cmi_new import get_connection_new_db as get_connection_servifile


def get_categorias_comercial(conn):
    """
    Obtiene todos los registros de la tabla `tipodoc` en gh_comercial_old.
    Columnas: Numero (PK, int), Nombre (varchar 255).
    """
    try:
        cursor = conn.cursor(dictionary=True)
        query = """SELECT Numero, Nombre FROM tipodoc"""
        cursor.execute(query)
        return cursor.fetchall()
    except Exception as e:
        print(f"Ocurrio un error al leer tipodoc: {e}")
        return []
    finally:
        cursor.close()


def get_categorias_servifile(conn):
    """
    Obtiene los `id` y `nombre` ya existentes en la tabla `categorias` de ServiFile,
    para poder detectar duplicados antes de insertar.
    """
    try:
        cursor = conn.cursor(dictionary=True)
        query = """SELECT id, nombre FROM categorias"""
        cursor.execute(query)
        return cursor.fetchall()
    except Exception as e:
        print(f"Ocurrio un error al leer categorias: {e}")
        return []
    finally:
        cursor.close()


def filtrar_tipodocs_nuevos(tipodocs, categorias_existentes):
    """
    Descarta los tipodoc que ya existan en categorias, comparando por id (Numero)
    y por nombre (por el índice UNIQUE en categorias.nombre).
    Devuelve la lista lista para insertar, con las columnas ya mapeadas.
    """
    ids_existentes = {c["id"] for c in categorias_existentes}
    nombres_existentes = {
        (c["nombre"] or "").strip().lower() for c in categorias_existentes
    }

    nuevos = []
    omitidos = 0

    for t in tipodocs:
        numero = t["Numero"]
        nombre = (t["Nombre"] or "").strip()

        ya_existe_por_id = numero in ids_existentes
        ya_existe_por_nombre = nombre.lower() in nombres_existentes

        if ya_existe_por_id or ya_existe_por_nombre:
            omitidos += 1
            continue

        nuevos.append({
            "id": numero,
            "nombre": nombre[:100],  # categorias.nombre es varchar(100)
            "estado": 1,
        })

        # evita duplicados dentro del mismo lote si tipodoc tuviera repetidos
        ids_existentes.add(numero)
        nombres_existentes.add(nombre.lower())

    print(f"Tipodocs leidos: {len(tipodocs)} | nuevos a insertar: {len(nuevos)} | omitidos (ya existian): {omitidos}")
    return nuevos


def insert_categorias_servifile(conn, categorias):
    """
    Inserta en ServiFile (tabla `categorias`) los registros nuevos.
    """
    if not categorias:
        print("No hay categorias nuevas para insertar.")
        return

    cursor = conn.cursor()
    query = """
        INSERT INTO categorias
            (id, nombre, estado)
        VALUES
            (%(id)s, %(nombre)s, %(estado)s)
    """
    try:
        cursor.executemany(query, categorias)
        conn.commit()
        print(f"Se insertaron {cursor.rowcount} categorias en ServiFile.")
    except Exception as e:
        print(f"Ocurrio un error al insertar categorias: {e}")
        conn.rollback()
    finally:
        cursor.close()


def main():
    conn_origen = get_connection_comercial_old()
    conn_destino = get_connection_servifile()

    try:
        tipodocs = get_categorias_comercial(conn_origen)
        categorias_existentes = get_categorias_servifile(conn_destino)

        nuevos = filtrar_tipodocs_nuevos(tipodocs, categorias_existentes)
        insert_categorias_servifile(conn_destino, nuevos)
    finally:
        conn_origen.close()
        conn_destino.close()


if __name__ == "__main__":
    main()