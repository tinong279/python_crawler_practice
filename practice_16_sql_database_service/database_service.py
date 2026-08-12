import sqlite3
from pathlib import Path

from logger_config import logger
from type_aliases import SensoeData


class DatabaseService:
    def __init__(self, db_path: Path) -> None:
        self.db_path = db_path
        self.connection = sqlite3.connect(self.db_path)
        self.create_table()

    def create_table(self) -> None:
        self.db_path = self.db_path
        self.connection = sqlite3.connect(self.db_path)
        self.create_table()

    def create_table(self) -> None:
        cursor = self.connection.cursor()

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS sensor_records(
               id INTEGER PRIMARY KEY AUTOINCREMENT,
               sensor_name TEXT NOT NULL,
               temperature REAL NOT NULL,
               humidity REAL NOT NULL,
               created_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
            """)
        self.connection.commit()
        logger.info("sensor_records 資料表準備完成")

    def save(self, data: SensoeData) -> None:
        cursor = self.connection.cursor()

        cursor.execute("""
            CREAT TABLE IF NOT EXISTS sensor_records(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            sensor_name TEXT NOT NULL,
            temperature REAL NOT NULL,
            humidity REAL NOT NULL,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
""")

        self.connection.commit()
        logger.info("sensor_records 資料表準備完成")

    def save(self, data: SensoeData) -> None:
        cursor = self.connection.cursor()

        cursor.execute(
            """
          INSERT INTO sensor_records(sensor_name,temperature,humidity)
          VALUES(?,?,?)
""",
            (data["sensor_name"], data["temperature"], data["humidity"]),
        )

        self.connection.commit()
        logger.info("資料已存入SQLite 資料庫")

    def show_all(self) -> None:
        cursor = self.connection.cursor()

        cursor.execute("""
            SELECT id,sensor_name,temperature,humidity,created_at
            FROM sensor_records
""")
        records = cursor.fetchall()

        logger.info("目前資料庫全部內容:")

        for record in records:
            logger.info(record)

    def find_by_sensor_name(self, sensor_name: str) -> None:
        cursor = self.connection.cursor()

        cursor.execute(
            """
           SELECT id, sensor_name,temperature,humidity,created_at
           FROM sensor_records
           WHERE sensor_name = ?
""",
            (sensor_name,),
        )
        records = cursor.fetchall()

        logger.info(f"查詢感測器:{sensor_name}")

        for record in records:
            logger.info(record)

    def show_high_temperature_records(self, min_temperature: float) -> None:
        cursor = self.connection.cursor()

        cursor.execute(
            """
        SELECT id,sensor_name,temperature,humidity,created_at
        FROM sensor_records
        WHERE temperature >=?
        ORDER BY temperature DESC
""",
            (min_temperature,),
        )
        records = cursor.fetchall()

        logger.info(f"查詢溫度大於等於{min_temperature}的資料:")

        for record in records:
            logger.info(record)

    def show_latest_records(self, limit: int) -> None:
        cursor = self.connection.cursor()

        cursor.execute(
            """
            SELECT id,sensor_name,temperature,humidity,created_at
            FROM sensor_records
            ORDER BY id DESC
            LIMIT ?
""",
            (limit,),
        )

        records = cursor.fetchall()
        logger.info(f"查詢最新{limit}筆資料:")

        for record in records:
            logger.info(record)

    def close(self) -> None:
        self.connection.close()
        logger.info("資料庫連線已關閉")
