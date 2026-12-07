import sqlite3
from pathlib import Path

# 資料庫檔案放在與本檔案同一個資料夾
DB_PATH = Path(__file__).parent / "sensor_monitor.db"


def init_db() -> None:
    """建立 sensors、sensor_logs 兩張表並寫入測試資料（每次執行都會重建）。"""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    # 先刪除舊表，確保每次執行結果一致（要先刪有外鍵的 sensor_logs）
    cursor.execute("DROP TABLE IF EXISTS sensor_logs")
    cursor.execute("DROP TABLE IF EXISTS sensors")

    # 感測器基本資料表
    cursor.execute("""
        CREATE TABLE sensors (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            sensor_name TEXT NOT NULL,
            location TEXT NOT NULL,
            sensor_type TEXT NOT NULL,
            is_active INTEGER NOT NULL DEFAULT 1
        )
        """)

    # 感測器讀值紀錄表，sensor_id 對應 sensors.id
    cursor.execute("""
        CREATE TABLE sensor_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            sensor_id INTEGER NOT NULL,
            temperature REAL,
            humidity REAL,
            recorded_at TEXT NOT NULL,
            FOREIGN KEY (sensor_id) REFERENCES sensors(id)
        )
        """)

    # 寫入 6 台感測器（Sensor-Spare 故意沒有任何紀錄）
    cursor.executemany(
        "INSERT INTO sensors (sensor_name, location, sensor_type, is_active) VALUES (?, ?, ?, ?)",
        [
            ("Sensor-A", "機房", "溫溼度", 1),
            ("Sensor-B", "機房", "溫溼度", 1),
            ("Sensor-C", "倉庫", "溫溼度", 1),
            ("Sensor-D", "倉庫", "溫度", 1),
            ("Sensor-E", "機房", "濕度", 0),
            ("Sensor-Spare", "倉庫", "溫溼度", 1),
        ],
    )

    # 寫入 4 筆讀值紀錄
    cursor.executemany(
        "INSERT INTO sensor_logs (sensor_id, temperature, humidity, recorded_at) VALUES (?, ?, ?, ?)",
        [
            (1, 28.5, 55.0, "2026-08-19 08:00:00"),
            (1, 31.2, 58.0, "2026-08-19 09:00:00"),
            (2, 27.0, 60.0, "2026-08-19 08:00:00"),
            (3, 29.8, 72.0, "2026-08-19 08:00:00"),
        ],
    )

    conn.commit()
    conn.close()
    print(f"資料庫已建立：{DB_PATH}")


if __name__ == "__main__":
    init_db()
