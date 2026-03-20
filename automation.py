import pandas as pd
import pyodbc
from sqlalchemy import create_engine, inspect
from sqlalchemy.engine import URL


SERVER = r"BOEINGAH64\SQLEXPRESS"
DB_NAME = "power_plant"

table = {
    "sheet_id": "15Cun4F64v57IGlPdMQKuc_0xMi93xyGn9PZ_6gSuWPU",
    "gid": "703347672",
    "table_name": "employee_attendance"
}

conn_str_master = f"DRIVER={{ODBC Driver 17 for SQL Server}};SERVER={SERVER};DATABASE=master;Trusted_Connection=yes;"

with pyodbc.connect(conn_str_master, autocommit=True) as conn:
    cursor = conn.cursor()
    cursor.execute(f"""
        IF NOT EXISTS (SELECT 1 FROM sys.databases WHERE name = '{DB_NAME}')
        BEGIN
            CREATE DATABASE [{DB_NAME}]
        END
    """)
    print(f"Database '{DB_NAME}' ensured.")

    connection_string = (
        f"DRIVER={{ODBC Driver 17 for SQL Server}};"
        f"SERVER={SERVER};"
        f"DATABASE={DB_NAME};"
        "Trusted_Connection=yes;"
        "TrustServerCertificate=yes;"
    )

connection_url = URL.create(
    "mssql+pyodbc",
    query={"odbc_connect": connection_string}
)

engine = create_engine(connection_url)
inspector = inspect(engine)

for item in tables:
    print(f"\nProcessing table: {item['table_name']}")

    # Read Google Sheet as CSV
    url = f"https://docs.google.com/spreadsheets/d/{item['sheet_id']}/export?format=csv&gid={item['gid']}"
    try:
        df = pd.read_csv(url)
    except Exception as e:
        print(f"Failed to read sheet {item['table_name']}: {e}")
        continue

    # Clean columns & missing values
    df = df.loc[:, ~df.columns.str.contains('^Unnamed')]
    df = df.replace("", None)
    df = df.where(pd.notnull(df), None)

    # Check if table exists
    if item["table_name"] not in inspector.get_table_names():
        print(f"Creating table '{item['table_name']}'...")
        # Create empty table based on dataframe columns
        df.head(0).to_sql(
            item["table_name"],
            con=engine,
            if_exists="replace",
            index=False
        )

    df.to_sql(
        item["table_name"],
        con=engine,
        if_exists="replace",
        index=False,
        method="multi",
        chunksize=1000
    )
    print(f"Table '{item['table_name']}' uploaded successfully!")

print("\nAll tables processed successfully!")
