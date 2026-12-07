"""
practice_18_sql_group_by_basic

Week 11 目標：
- GROUP BY 分組
- 聚合函式：COUNT / AVG / MAX / MIN / SUM
- HAVING 對分組後的結果做篩選（與 WHERE 篩原始資料列不同）
- 完成 10 題聚合查詢

沿用 practice_17 相同的 sensors / sensor_records 建表與測試資料，
方便直接比對 JOIN 練習與 GROUP BY 練習的資料是否一致。

執行方式：
    python practice_18_sql_group_by_basic.py
"""

import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).parent / "practice18.db"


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
    灌入測試資料，與 practice_17 完全相同，方便對照。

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
# 10 題 GROUP BY / 聚合查詢
# ---------------------------------------------------------------


def query_1_avg_temp_per_sensor(conn: sqlite3.Connection) -> None:
    """1. 查每個感測器的平均溫度（GROUP BY sensor_id + AVG）"""
    sql = """
        SELECT sensors.sensor_name, AVG(sensor_records.temperature) AS avg_temperature
        FROM sensor_records
        INNER JOIN sensors ON sensor_records.sensor_id = sensors.id
        GROUP BY sensors.id
    """
    print_result("1. 每個感測器的平均溫度", conn, sql)


def query_2_max_temp_per_sensor(conn: sqlite3.Connection) -> None:
    """2. 查每個感測器的最高溫度（GROUP BY sensor_id + MAX）"""
    sql = """
        SELECT sensors.sensor_name, MAX(sensor_records.temperature) AS max_temperature
        FROM sensor_records
        INNER JOIN sensors ON sensor_records.sensor_id = sensors.id
        GROUP BY sensors.id
    """
    print_result("2. 每個感測器的最高溫度", conn, sql)


def query_3_min_temp_per_sensor(conn: sqlite3.Connection) -> None:
    """3. 查每個感測器的最低溫度（GROUP BY sensor_id + MIN）"""
    sql = """
        SELECT sensors.sensor_name, MIN(sensor_records.temperature) AS min_temperature
        FROM sensor_records
        INNER JOIN sensors ON sensor_records.sensor_id = sensors.id
        GROUP BY sensors.id
    """
    print_result("3. 每個感測器的最低溫度", conn, sql)


def query_4_record_count_per_sensor(conn: sqlite3.Connection) -> None:
    """4. 查每個感測器的紀錄筆數（GROUP BY sensor_id + COUNT）"""
    sql = """
        SELECT sensors.sensor_name, COUNT(sensor_records.id) AS record_count
        FROM sensor_records
        INNER JOIN sensors ON sensor_records.sensor_id = sensors.id
        GROUP BY sensors.id
    """
    print_result("4. 每個感測器的紀錄筆數", conn, sql)


def query_5_avg_temp_per_location(conn: sqlite3.Connection) -> None:
    """5. 查每個地點的平均溫度（GROUP BY location）"""
    sql = """
        SELECT sensors.location, AVG(sensor_records.temperature) AS avg_temperature
        FROM sensor_records
        INNER JOIN sensors ON sensor_records.sensor_id = sensors.id
        GROUP BY sensors.location
    """
    print_result("5. 每個地點的平均溫度", conn, sql)


def query_6_avg_humidity_per_location(conn: sqlite3.Connection) -> None:
    """6. 查每個地點的平均濕度（GROUP BY location）"""
    sql = """
        SELECT sensors.location, AVG(sensor_records.humidity) AS avg_humidity
        FROM sensor_records
        INNER JOIN sensors ON sensor_records.sensor_id = sensors.id
        GROUP BY sensors.location
    """
    print_result("6. 每個地點的平均濕度", conn, sql)


def query_7_count_per_sensor_type(conn: sqlite3.Connection) -> None:
    """7. 查每個 sensor_type 的紀錄筆數（GROUP BY sensor_type）"""
    sql = """
        SELECT sensors.sensor_type, COUNT(sensor_records.id) AS record_count
        FROM sensor_records
        INNER JOIN sensors ON sensor_records.sensor_id = sensors.id
        GROUP BY sensors.sensor_type
    """
    print_result("7. 每個 sensor_type 的紀錄筆數", conn, sql)


def query_8_having_avg_temp_over_30(conn: sqlite3.Connection) -> None:
    """
    8. 用 HAVING 篩選平均溫度 >= 30 的感測器

    重點：
        WHERE 不能用在聚合函式上（不能寫 WHERE AVG(temperature) >= 30），
        要先 GROUP BY 分組、算出 AVG 之後，再用 HAVING 篩選分組結果。
    """
    sql = """
        SELECT sensors.sensor_name, AVG(sensor_records.temperature) AS avg_temperature
        FROM sensor_records
        INNER JOIN sensors ON sensor_records.sensor_id = sensors.id
        GROUP BY sensors.id
        HAVING AVG(sensor_records.temperature) >= 30
    """
    print_result("8. 平均溫度 >= 30 的感測器 (HAVING)", conn, sql)


def query_9_having_count_at_least_two(conn: sqlite3.Connection) -> None:
    """9. 用 HAVING 篩選紀錄筆數 >= 2 的感測器"""
    sql = """
        SELECT sensors.sensor_name, COUNT(sensor_records.id) AS record_count
        FROM sensor_records
        INNER JOIN sensors ON sensor_records.sensor_id = sensors.id
        GROUP BY sensors.id
        HAVING COUNT(sensor_records.id) >= 2
    """
    print_result("9. 紀錄筆數 >= 2 的感測器 (HAVING)", conn, sql)


def query_10_where_and_having_together(conn: sqlite3.Connection) -> None:
    """
    10. 綜合題：只看啟用中的感測器（WHERE），
        再篩出平均溫度 >= 29 的地點（HAVING）

    重點：
        WHERE 先篩掉 is_active = 0 的原始資料列（Sensor-E 會被排除），
        分組、算平均之後，再用 HAVING 篩分組結果，兩者可以同時出現，
        但作用時機不同：WHERE 在分組前，HAVING 在分組後。
    """
    sql = """
        SELECT sensors.location, AVG(sensor_records.temperature) AS avg_temperature
        FROM sensor_records
        INNER JOIN sensors ON sensor_records.sensor_id = sensors.id
        WHERE sensors.is_active = 1
        GROUP BY sensors.location
        HAVING AVG(sensor_records.temperature) >= 29
    """
    print_result("10. 啟用中且平均溫度 >= 29 的地點 (WHERE + HAVING)", conn, sql)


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
    """執行建表、灌資料，並依序跑過 10 題聚合查詢。"""
    conn = get_connection()
    create_tables(conn)
    insert_sample_data(conn)

    query_1_avg_temp_per_sensor(conn)
    query_2_max_temp_per_sensor(conn)
    query_3_min_temp_per_sensor(conn)
    query_4_record_count_per_sensor(conn)
    query_5_avg_temp_per_location(conn)
    query_6_avg_humidity_per_location(conn)
    query_7_count_per_sensor_type(conn)
    query_8_having_avg_temp_over_30(conn)
    query_9_having_count_at_least_two(conn)
    query_10_where_and_having_together(conn)

    conn.close()


if __name__ == "__main__":
    main()
