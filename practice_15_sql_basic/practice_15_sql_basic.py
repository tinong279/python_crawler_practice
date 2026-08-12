import sqlite3
from pathlib import Path

DB_FILE_PATH = Path(__file__).resolve().parent / "sensor_data.db"


def create_connection(db_path: Path) -> sqlite3.Connection:
    connection = sqlite3.connect(db_path)
    return connection


def create_table(connection: sqlite3.Connection) -> None:
    cursor = connection.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS sensor_records(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        sensor_name TEXT NOT NULL,
        temperature REAL NOT NULL,
        humidity REAL NOT NULL,
        created_at TEXT DEFAULT CURRENT_TIMESTAMP
        ) 
        """)

    connection.commit()
    print("資料表建立完成")


def insert_sensor_record(
    connection: sqlite3.Connection,
    sensor_name: str,
    temperature: float,
    humidity: float,
) -> None:
    cursor = connection.cursor()

    cursor.execute(
        """
        INSERT INTO sensor_records(sensor_name,temperature,humidity)
        VALUES(?,?,?)
        """,
        (sensor_name, temperature, humidity),
    )
    connection.commit()
    print("感測器資料新增完成")


def show_all_records(connection: sqlite3.Connection) -> None:
    cursor = connection.cursor()

    cursor.execute("""
        SELECT id, sensor_name,temperature,humidity,created_at
        FROM sensor_records
""")
    records = cursor.fetchall()

    print("目前資料庫內容:")

    for record in records:
        print(record)


connection = create_connection(DB_FILE_PATH)

create_table(connection)

insert_sensor_record(connection, "倉庫溫溼度感測器", 28.3, 60)
insert_sensor_record(connection, "機房溫溼度感測器", 30.5, 55)
insert_sensor_record(connection, "戶外溫溼度感測器", 32.1, 70)

show_all_records(connection)

connection.close()
