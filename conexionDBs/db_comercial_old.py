import os 
from dotenv import load_dotenv
import mysql.connector
from mysql.connector import Error
from pathlib import Path

#Cargue de variables de entorno
load_dotenv(dotenv_path = Path(__file__).resolve().parent.parent / '.env')

#Funcion para conectarse a db comercial:
def get_connection_comercial_db():
    try:
        connection = mysql.connector.connect(
            host = os.getenv('DB_COMERCIAL_HOST'),
            port = os.getenv('DB_COMERCIAL_PORT'),
            user = os.getenv('DB_COMERCIAL_USERNAME'),
            password = os.getenv('DB_COMERCIAL_PASSWORD'),
            database = os.getenv('DB_COMERCIAL_DATABASE')
        )

        if connection.is_connected():
            print("Conexion exitosa a la base de datos nueva")
            return connection
    except Error as e:
        print(f"Ocurrio un error al intentar conectarse a la base de datos nueva:{e}")
        return None
    

if __name__ == "__main__":
    get_connection_comercial_db()