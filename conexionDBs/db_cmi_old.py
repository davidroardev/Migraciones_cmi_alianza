import os 
from dotenv import load_dotenv
import mysql.connector
from mysql.connector import Error
from pathlib import Path

#cargue de variables de entorno

load_dotenv(dotenv_path = Path(__file__).resolve().parent.parent / '.env')

#funcion para conectarse a db antigua:
def get_connection_old_db():
    try:
        connection = mysql.connector.connect(
            host= os.getenv('DB_OLD_HOST'),
            port = os.getenv('DB_OLD_PORT'),
            user = os.getenv('DB_OLD_USERNAME'),
            password = os.getenv('DB_OLD_PASSWORD'),
            database = os.getenv('DB_OLD_DATABASE')
        )
        if connection.is_connected():
            print("Conexión exitosa a la base de datos vieja")
            return connection
    except Error as e:
        print(f"Ocurrio un error al intentar conectarse a la base de datos vieja:{e}")
        return None 

if __name__ == "__main__":
    get_connection_old_db()
