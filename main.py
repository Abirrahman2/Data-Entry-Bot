import os
import json
from dotenv import load_dotenv
import psycopg2
from google import genai
from google.genai import types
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


    response_schema = types.Schema(
        type=types.Type.OBJECT,
        properties={
            'invoice_number': types.Schema(type=types.Type.STRING,
                                           description="The unique invoice or document identifier."),
            'client_name': types.Schema(type=types.Type.STRING, description="The name of the client or company."),
            'total_amount': types.Schema(type=types.Type.STRING,
                                         description="The total monetary amount, including currency symbol if present.")
        },
        required=['invoice_number', 'client_name', 'total_amount']
    )

    system_instruction = (
        "You are an expert data extraction bot designed to parse financial documents. "
        "Your only job is to extract the 'invoice_number', 'client_name', and 'total_amount' "
        "from the provided text and return the result strictly as a single JSON object."
    )

    try:
        response = client.models.generate_content(
            model='gemini-2.5-flash',
            contents=[file_content],
            config=types.GenerateContentConfig(
                system_instruction=system_instruction,
                response_mime_type="application/json",
                response_schema=response_schema
            )
        )

        extracted_data = json.loads(response.text)
        return extracted_data

    except Exception as e:
        print(f"Extraction Error: {e}")
        return None

def process_data(db_conn, data_json, file_name):
    pass


def is_valid_data(data):

    required_keys = ['invoice_number', 'client_name', 'total_amount']

    if not all(key in data for key in required_keys):
        return False, "Missing required fields."

    try:

        amount_str = str(data['total_amount']).replace('$', '').replace('tk', '').replace(',', '').strip()
        data['total_amount'] = float(amount_str)
        return True, ""
    except ValueError:
        return False, f"Total amount '{data['total_amount']}' is not a valid number."


def main():

    load_dotenv()

    GEMINI_API_KEY = os.getenv('GEMINI_API_KEY')
    if not GEMINI_API_KEY:
        print("GEMINI_API_KEY is not working")
        return

    client = genai.Client(api_key=GEMINI_API_KEY)

    db_conn = connect_db()
    if not db_conn:
        return

    INPUT_DIR = './data_files'


    print("AI ANALYSIS..")
    log_entries = []


    for filename in os.listdir(INPUT_DIR):
        if not filename.endswith(('.txt', '.csv', '.doc')):
            continue

        filepath = os.path.join(INPUT_DIR, filename)

        try:

            with open(filepath, 'r', encoding='utf-8') as f:
                file_content = f.read()

            print(f"\nProcessing File: {filename}")


            extracted_data = extract_data_with_ai(file_content, client)

            if extracted_data:

                is_valid, validation_msg = is_valid_data(extracted_data)

                if is_valid:

                    insert_invoice_data(db_conn, extracted_data, status='Validated')
                    log_entries.append(f"INVID:{extracted_data['invoice_number']}")
                else:

                    print(f"Validation failed: {validation_msg}")

                    log_entries.append(f"error: {validation_msg}")
            else:
                log_entries.append(f"AI Extraction Failed.")

        except Exception as e:
            print(f"error message: {e}")
            log_entries.append(f"error: {e}")


    db_conn.close()


    with open('log.txt', 'w') as log_file:
        for entry in log_entries:
            log_file.write(entry + '\n')

    print(f"Log written to log.txt. Total files processed: {len(log_entries)}")
if __name__ == "__main__":
    main()