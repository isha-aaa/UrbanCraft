"""
Helper script to create the UrbanCart MySQL database in XAMPP if it does not exist.
Usage: python setup_mysql.py
"""
import os
import sys
from pathlib import Path
from dotenv import load_dotenv
import pymysql

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")

DB_NAME = os.getenv("DB_NAME", "urbancart_db")
DB_USER = os.getenv("DB_USER", "root")
DB_PASSWORD = os.getenv("DB_PASSWORD", "")
DB_HOST = os.getenv("DB_HOST", "127.0.0.1")
DB_PORT = int(os.getenv("DB_PORT", "3306"))


def main():
    try:
        conn = pymysql.connect(
            host=DB_HOST,
            port=DB_PORT,
            user=DB_USER,
            password=DB_PASSWORD,
            charset="utf8mb4",
            connect_timeout=5,
        )
    except Exception as exc:
        print(f"[ERROR] Could not connect to MySQL at {DB_HOST}:{DB_PORT}: {exc}")
        print("Make sure XAMPP Control Panel is open and MySQL is started.")
        sys.exit(1)

    try:
        with conn.cursor() as cursor:
            cursor.execute("SELECT VERSION()")
            version = cursor.fetchone()[0]
            print(f"[OK] Connected to MySQL/MariaDB server: {version}")
            cursor.execute(
                f"CREATE DATABASE IF NOT EXISTS `{DB_NAME}` "
                "CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci"
            )
            print(f"[OK] Database `{DB_NAME}` is ready.")
    finally:
        conn.close()


if __name__ == "__main__":
    main()
