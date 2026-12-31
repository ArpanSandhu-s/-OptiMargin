from .db import connect
from .model import ROOT

def main():
    with connect() as conn:
        with conn.cursor() as cur:
            cur.execute((ROOT/"database"/"schema.sql").read_text(encoding="utf-8"))
    print("PASS: PostgreSQL connection, tables, indexes and views initialized.")

if __name__=="__main__": main()
