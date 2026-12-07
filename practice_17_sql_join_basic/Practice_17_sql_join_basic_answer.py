"""
practice_17_sql_join_basic（含答案版）

Week 10 目標：
- sensors 表 + sensor_records 表
- sensor_records.sensor_id 對應 sensors.id
- INNER JOIN / LEFT JOIN / WHERE / ORDER BY / LIMIT
- 10 題 JOIN 查詢，全部附完整解答

用途：
    建議先用練習版（無答案）自己寫過一輪，卡住的題目再回來對照這份，
    避免一開始就直接抄，會少掉練習 JOIN 語法的效果。

執行方式：
    python practice_17_sql_join_basic_answer.py
"""

import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).parent / "practice17_answer.db"


def get_connection() -> sqlite3.Connection:
    """
    建立資料庫連線，並設定 row_factory 讓查詢結果可以用欄位名稱取值。

    Returns:
        sqlite3.Connection: 已開啟的資料庫連線。
    """
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def create_tables(conn: sqlite3.Connection) -> None:
    """
    建立 sensors 與 sensor_records 兩張表（每次執行都會先清空重建）。

    Args:
        conn: 資料庫連線。
    """
    cursor = conn.cursor()

    cursor.execute("DROP TABLE IF EXISTS sensor_records")
    cursor.execute("DROP TABLE IF EXISTS sensors")

    cursor.execute("""
        CREATE TABLE sensors (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            sensor_name TEXT NOT NULL,
            location TEXT NOT NULL,
            sensor_type TEXT NOT NULL,
            is_active INTEGER NOT NULL DEFAULT 1
        )
        """)

    cursor.execute("""
        CREATE TABLE sensor_records (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            sensor_id INTEGER NOT NULL,
            temperature REAL,
            humidity REAL,
            recorded_at TEXT NOT NULL,
            FOREIGN KEY (sensor_id) REFERENCES sensors(id)
        )
        """)

    conn.commit()


def insert_sample_data(conn: sqlite3.Connection) -> None:
    """
    灌入測試資料。

    注意：
        Sensor-Spare 這台故意不給任何 sensor_records 紀錄，
        是為了讓第 10 題的 LEFT JOIN 有實際意義可以練。
        Sensor-D 只有溫度沒有濕度、Sensor-E 只有濕度沒有溫度，
        方便理解 NULL 值在排序與比較時的行為。

    Args:
        conn: 資料庫連線。
    """
    cursor = conn.cursor()

    sensors = [
        ("Sensor-A", "機房", "溫溼度", 1),
        ("Sensor-B", "機房", "溫溼度", 1),
        ("Sensor-C", "倉庫", "溫溼度", 1),
        ("Sensor-D", "倉庫", "溫度", 1),
        ("Sensor-E", "機房", "濕度", 0),
        ("Sensor-Spare", "倉庫", "溫溼度", 1),
    ]

    cursor.executemany(
        """
        INSERT INTO sensors (sensor_name, location, sensor_type, is_active)
        VALUES (?, ?, ?, ?)
        """,
        sensors,
    )

    # sensor_id 對應 sensors 的自動編號 1~5（Sensor-Spare 是 6，故意不給紀錄）
    records = [
        (1, 28.5, 55.0, "2026-08-19 08:00:00"),
        (1, 31.2, 58.0, "2026-08-19 09:00:00"),
        (2, 27.0, 60.0, "2026-08-19 08:00:00"),
        (2, 33.5, 65.0, "2026-08-19 10:00:00"),
        (3, 29.8, 72.0, "2026-08-19 08:00:00"),
        (3, 30.5, 75.0, "2026-08-19 11:00:00"),
        (4, 32.1, None, "2026-08-19 09:00:00"),
        (5, None, 68.0, "2026-08-19 09:00:00"),
    ]

    cursor.executemany(
        """
        INSERT INTO sensor_records (sensor_id, temperature, humidity, recorded_at)
        VALUES (?, ?, ?, ?)
        """,
        records,
    )

    conn.commit()


# ---------------------------------------------------------------
# 10 題完整解答
# ---------------------------------------------------------------


def query_1_all_records(conn: sqlite3.Connection) -> None:
    """1. 查全部感測器紀錄（INNER JOIN，無 WHERE 條件）"""
    sql = """
        SELECT sensors.sensor_name, sensors.location,
               sensor_records.temperature, sensor_records.humidity,
               sensor_records.recorded_at
        FROM sensor_records
        INNER JOIN sensors ON sensor_records.sensor_id = sensors.id
        ORDER BY sensor_records.recorded_at
    """
    print_result("1. 全部感測器紀錄", conn, sql)


def query_2_location_server_room(conn: sqlite3.Connection) -> None:
    """2. 只查機房（WHERE sensors.location = '機房'）"""
    sql = """
        SELECT sensors.sensor_name, sensor_records.temperature, sensor_records.humidity
        FROM sensor_records
        INNER JOIN sensors ON sensor_records.sensor_id = sensors.id
        WHERE sensors.location = '機房'
    """
    print_result("2. 只查機房", conn, sql)


def query_3_location_warehouse(conn: sqlite3.Connection) -> None:
    """3. 只查倉庫（WHERE sensors.location = '倉庫'）"""
    sql = """
        SELECT sensors.sensor_name, sensor_records.temperature, sensor_records.humidity
        FROM sensor_records
        INNER JOIN sensors ON sensor_records.sensor_id = sensors.id
        WHERE sensors.location = '倉庫'
    """
    print_result("3. 只查倉庫", conn, sql)


def query_4_high_temperature(conn: sqlite3.Connection) -> None:
    """4. 查溫度 >= 30（WHERE sensor_records.temperature >= 30）"""
    sql = """
        SELECT sensors.sensor_name, sensor_records.temperature, sensor_records.recorded_at
        FROM sensor_records
        INNER JOIN sensors ON sensor_records.sensor_id = sensors.id
        WHERE sensor_records.temperature >= 30
    """
    print_result("4. 溫度 >= 30", conn, sql)


def query_5_high_humidity(conn: sqlite3.Connection) -> None:
    """5. 查濕度 >= 70（WHERE sensor_records.humidity >= 70）"""
    sql = """
        SELECT sensors.sensor_name, sensor_records.humidity, sensor_records.recorded_at
        FROM sensor_records
        INNER JOIN sensors ON sensor_records.sensor_id = sensors.id
        WHERE sensor_records.humidity >= 70
    """
    print_result("5. 濕度 >= 70", conn, sql)


def query_6_latest_three(conn: sqlite3.Connection) -> None:
    """6. 查最新 3 筆（ORDER BY recorded_at DESC LIMIT 3）"""
    sql = """
        SELECT sensors.sensor_name, sensor_records.recorded_at
        FROM sensor_records
        INNER JOIN sensors ON sensor_records.sensor_id = sensors.id
        ORDER BY sensor_records.recorded_at DESC
        LIMIT 3
    """
    print_result("6. 最新 3 筆", conn, sql)


def query_7_sensor_type(conn: sqlite3.Connection) -> None:
    """7. 查 sensor_type = 溫溼度（WHERE sensors.sensor_type = '溫溼度'）"""
    sql = """
        SELECT sensors.sensor_name, sensors.sensor_type, sensor_records.recorded_at
        FROM sensor_records
        INNER JOIN sensors ON sensor_records.sensor_id = sensors.id
        WHERE sensors.sensor_type = '溫溼度'
    """
    print_result("7. sensor_type = 溫溼度", conn, sql)


def query_8_active_only(conn: sqlite3.Connection) -> None:
    """8. 查 is_active = 1（WHERE sensors.is_active = 1）"""
    sql = """
        SELECT sensors.sensor_name, sensors.is_active, sensor_records.recorded_at
        FROM sensor_records
        INNER JOIN sensors ON sensor_records.sensor_id = sensors.id
        WHERE sensors.is_active = 1
    """
    print_result("8. is_active = 1", conn, sql)


def query_9_temperature_desc(conn: sqlite3.Connection) -> None:
    """
    9. 溫度由高到低排序（ORDER BY temperature DESC）

    這裡先用 WHERE temperature IS NOT NULL 濾掉沒有溫度值的紀錄
    （Sensor-E 那筆），否則 NULL 在排序時的位置容易造成誤解。
    """
    sql = """
        SELECT sensors.sensor_name, sensor_records.temperature
        FROM sensor_records
        INNER JOIN sensors ON sensor_records.sensor_id = sensors.id
        WHERE sensor_records.temperature IS NOT NULL
        ORDER BY sensor_records.temperature DESC
    """
    print_result("9. 溫度由高到低", conn, sql)


def query_10_left_join_no_records(conn: sqlite3.Connection) -> None:
    """
    10. 用 LEFT JOIN 查出沒有紀錄的備用感測器

    重點：
        主表要放 sensors，才能保留「沒有對應紀錄」的那一行；
        用 WHERE sensor_records.id IS NULL 篩出真正沒有紀錄的感測器。
    """
    sql = """
        SELECT sensors.sensor_name, sensors.location, sensor_records.id AS record_id
        FROM sensors
        LEFT JOIN sensor_records ON sensors.id = sensor_records.sensor_id
        WHERE sensor_records.id IS NULL
    """
    print_result("10. 沒有紀錄的感測器 (LEFT JOIN)", conn, sql)


def print_result(title: str, conn: sqlite3.Connection, sql: str) -> None:
    """
    執行 SQL 並印出結果。

    Args:
        title: 顯示用的題目標題。
        conn: 資料庫連線。
        sql: 要執行的 SQL 字串。
    """
    cursor = conn.cursor()
    cursor.execute(sql)
    rows = cursor.fetchall()

    print(f"\n=== {title} ===")
    if not rows:
        print("(沒有符合的資料)")
        return

    for row in rows:
        print(dict(row))


def main() -> None:
    """執行建表、灌資料，並依序跑過 10 題查詢的完整解答。"""
    conn = get_connection()
    create_tables(conn)
    insert_sample_data(conn)

    query_1_all_records(conn)
    query_2_location_server_room(conn)
    query_3_location_warehouse(conn)
    query_4_high_temperature(conn)
    query_5_high_humidity(conn)
    query_6_latest_three(conn)
    query_7_sensor_type(conn)
    query_8_active_only(conn)
    query_9_temperature_desc(conn)
    query_10_left_join_no_records(conn)

    conn.close()


if __name__ == "__main__":
    main()
