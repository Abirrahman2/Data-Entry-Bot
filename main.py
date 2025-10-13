import os
import json
from dotenv import load_dotenv
import psycopg2
from google import genai
def connect_db():
    load_dotenv()
    DB_NAME=os.getenv('DB_NAME')
    DB_USER=os.getenv('DB_USER')
    DB_PASSWORD=os.getenv('DB_PASSWORD')
    DB_HOST=os.getenv('DB_HOST')
    DB_PORT=os.getenv('DB_PORT')

    try:
        conn=psycopg2.connect(
            dbname=DB_NAME,
            user=DB_USER,
            password=DB_PASSWORD,
            host=DB_HOST,
            port=DB_PORT
        )
        print(f"connection done")
        return conn
    except Exception as e:
        print(f"connection failed:{e}")
        return None


def insert_invoice_data(db_conn, data, status):


    with db_conn.cursor() as cur:
        try:

            sql = """
            INSERT INTO invoices (invoice_number, client_name, total_amount, status)
            VALUES (%s, %s, %s, %s)
            ON CONFLICT (invoice_number) DO UPDATE
            SET client_name = EXCLUDED.client_name,
                total_amount = EXCLUDED.total_amount,
                status = EXCLUDED.status,
                date_processed = CURRENT_TIMESTAMP;
            """


            values = (
                data['invoice_number'],
                data['client_name'],
                data['total_amount'],
                status
            )


            cur.execute(sql, values)


            db_conn.commit()

            print(f"data inseted")
            return True

        except Exception as e:

            db_conn.rollback()
            print(f"data insertion failed:  {e}")
            return False
def extract_data_with_ai(file_content, client):
    pass

def process_data(db_conn, data_json, file_name):
    pass

def main():
    print("hello")
if __name__ == "__main__":
    main()