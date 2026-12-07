"""
practice_20_sql_project_integration

Week 13 目標：
- 設計 sensors、sensor_logs 資料表（沿用前面練習的結構，表名稱
  改成 sensor_logs，對齊進度表的命名）
- 整合前面學過的 JOIN、GROUP BY、HAVING、異常資料判斷
- 新增兩個技巧：子查詢（subquery）、CASE WHEN 條件判斷
- 完成 10 題整合查詢，作為監測系統的 SQL 查詢筆記

執行方式：
    python practice_20_sql_project_integration.py
"""

import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).parent / "practice20.db"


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
    建立 sensors 與 sensor_logs 兩張表（每次執行都會先清空重建）。

    注意：
        前面練習用的表名稱是 sensor_records，這裡改成 sensor_logs，
        對齊進度表 Week 13 的命名規劃。

    Args:
        conn: 資料庫連線。
    """
    cursor = conn.cursor()

    cursor.execute("DROP TABLE IF EXISTS sensor_logs")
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
        CREATE TABLE sensor_logs (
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
    灌入測試資料，內容與 practice_19 相同，只是表名稱換成 sensor_logs。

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

    logs = [
        (1, 28.5, 55.0, "2026-08-19 08:00:00"),
        (1, 31.2, 58.0, "2026-08-19 09:00:00"),
        (2, 27.0, 60.0, "2026-08-19 08:00:00"),
        (2, 33.5, 65.0, "2026-08-19 10:00:00"),
        (3, 29.8, 72.0, "2026-08-19 08:00:00"),
        (3, 30.5, 75.0, "2026-08-19 11:00:00"),
        (4, 32.1, None, "2026-08-19 09:00:00"),
        (5, None, 68.0, "2026-08-19 09:00:00"),
        (1, 45.0, 200.0, "2026-08-19 10:00:00"),
        (1, 36.0, 60.0, "2026-08-19 12:00:00"),
        (2, -3.0, 50.0, "2026-08-19 11:00:00"),
        (3, 29.8, 72.0, "2026-08-19 08:00:00"),
    ]

    cursor.executemany(
        """
        INSERT INTO sensor_logs (sensor_id, temperature, humidity, recorded_at)
        VALUES (?, ?, ?, ?)
        """,
        logs,
    )

    conn.commit()


# ---------------------------------------------------------------
# 10 題整合查詢
# ---------------------------------------------------------------


def query_1_latest_log_per_sensor(conn: sqlite3.Connection) -> None:
    """
    1. 查每台感測器「最新一筆」紀錄

    新技巧：子查詢（subquery）
        先用子查詢算出「每個 sensor_id 的最大 recorded_at」，
        再拿這個結果去跟 sensor_logs 對應，找出真正的最新那一筆。
        不能只用 GROUP BY + MAX(recorded_at)，因為那樣只能拿到時間，
        拿不到那個時間點對應的溫度、濕度。
    """
    sql = """
        SELECT sensors.sensor_name, sensor_logs.temperature,
               sensor_logs.humidity, sensor_logs.recorded_at
        FROM sensor_logs
        INNER JOIN sensors ON sensor_logs.sensor_id = sensors.id
        WHERE (sensor_logs.sensor_id, sensor_logs.recorded_at) IN (
            SELECT sensor_id, MAX(recorded_at)
            FROM sensor_logs
            GROUP BY sensor_id
        )
        ORDER BY sensors.sensor_name
    """
    print_result("1. 每台感測器最新一筆紀錄", conn, sql)


def query_2_active_sensor_count_per_location(conn: sqlite3.Connection) -> None:
    """2. 查每個地點目前啟用中的感測器有幾台"""
    sql = """
        SELECT location, COUNT(*) AS active_sensor_count
        FROM sensors
        WHERE is_active = 1
        GROUP BY location
    """
    print_result("2. 每個地點啟用中的感測器數量", conn, sql)


def query_3_avg_temp_humidity_per_location(conn: sqlite3.Connection) -> None:
    """3. 查每個地點的平均溫度與平均濕度（同一題一次列出兩個聚合欄位）"""
    sql = """
        SELECT sensors.location,
               AVG(sensor_logs.temperature) AS avg_temperature,
               AVG(sensor_logs.humidity) AS avg_humidity
        FROM sensor_logs
        INNER JOIN sensors ON sensor_logs.sensor_id = sensors.id
        GROUP BY sensors.location
    """
    print_result("3. 每個地點的平均溫度與濕度", conn, sql)


def query_4_missing_humidity_ratio(conn: sqlite3.Connection) -> None:
    """
    4. 查每台感測器的資料完整度：總筆數 vs 濕度缺漏筆數

    新技巧：CASE WHEN
        CASE WHEN humidity IS NULL THEN 1 ELSE 0 END 會針對每一列，
        濕度是 NULL 就算 1 分、不是就算 0 分，再用 SUM 把分數加總，
        等於是在數「濕度缺漏的筆數」。
    """
    sql = """
        SELECT sensors.sensor_name,
               COUNT(*) AS total_count,
               SUM(CASE WHEN sensor_logs.humidity IS NULL THEN 1 ELSE 0 END) AS missing_humidity_count
        FROM sensor_logs
        INNER JOIN sensors ON sensor_logs.sensor_id = sensors.id
        GROUP BY sensors.id
    """
    print_result("4. 每台感測器的濕度缺漏筆數", conn, sql)


def query_5_top_3_sensors_by_record_count(conn: sqlite3.Connection) -> None:
    """5. 查資料筆數最多的前 3 名感測器（GROUP BY + ORDER BY + LIMIT）"""
    sql = """
        SELECT sensors.sensor_name, COUNT(sensor_logs.id) AS record_count
        FROM sensor_logs
        INNER JOIN sensors ON sensor_logs.sensor_id = sensors.id
        GROUP BY sensors.id
        ORDER BY record_count DESC
        LIMIT 3
    """
    print_result("5. 資料筆數最多的前 3 名感測器", conn, sql)


def query_6_location_with_highest_avg_temp(conn: sqlite3.Connection) -> None:
    """6. 查平均溫度最高的地點是哪一個（GROUP BY + ORDER BY + LIMIT 1）"""
    sql = """
        SELECT sensors.location, AVG(sensor_logs.temperature) AS avg_temperature
        FROM sensor_logs
        INNER JOIN sensors ON sensor_logs.sensor_id = sensors.id
        GROUP BY sensors.location
        ORDER BY avg_temperature DESC
        LIMIT 1
    """
    print_result("6. 平均溫度最高的地點", conn, sql)


def query_7_anomaly_overview_with_location(conn: sqlite3.Connection) -> None:
    """7. 異常紀錄總覽，並多加地點欄位（延伸 practice_19 第 10 題）"""
    sql = """
        SELECT sensors.sensor_name, sensors.location,
               sensor_logs.temperature, sensor_logs.humidity, sensor_logs.recorded_at
        FROM sensor_logs
        INNER JOIN sensors ON sensor_logs.sensor_id = sensors.id
        WHERE sensor_logs.temperature IS NULL
           OR sensor_logs.humidity IS NULL
           OR sensor_logs.temperature < 0
           OR sensor_logs.temperature > 50
           OR sensor_logs.humidity < 0
           OR sensor_logs.humidity > 100
    """
    print_result("7. 異常紀錄總覽（含地點）", conn, sql)


def query_8_sensors_with_any_anomaly(conn: sqlite3.Connection) -> None:
    """
    8. 查有出現過異常紀錄的感測器清單（不重複列出）

    新技巧：DISTINCT
        同一台感測器可能有好幾筆異常紀錄（像 Sensor-A 就有兩筆），
        用 DISTINCT 確保每台感測器在結果裡只出現一次。
    """
    sql = """
        SELECT DISTINCT sensors.sensor_name
        FROM sensor_logs
        INNER JOIN sensors ON sensor_logs.sensor_id = sensors.id
        WHERE sensor_logs.temperature IS NULL
           OR sensor_logs.humidity IS NULL
           OR sensor_logs.temperature < 0
           OR sensor_logs.temperature > 50
           OR sensor_logs.humidity < 0
           OR sensor_logs.humidity > 100
    """
    print_result("8. 曾出現異常紀錄的感測器清單", conn, sql)


def query_9_sensor_type_active_inactive_count(conn: sqlite3.Connection) -> None:
    """9. 查每個 sensor_type 底下，啟用中與停用中的數量各多少（雙欄位分組）"""
    sql = """
        SELECT sensor_type, is_active, COUNT(*) AS sensor_count
        FROM sensors
        GROUP BY sensor_type, is_active
    """
    print_result("9. 各 sensor_type 的啟用/停用數量", conn, sql)


def query_10_sensor_health_report(conn: sqlite3.Connection) -> None:
    """
    10. 綜合健康檢查報表

    整合這份練習所有技巧：LEFT JOIN（保留沒紀錄的感測器）、
    GROUP BY（依感測器統計）、CASE WHEN（標記是否曾有異常）。

    這題刻意用 LEFT JOIN 而不是 INNER JOIN，這樣 Sensor-Spare
    這種完全沒紀錄的感測器也會出現在報表裡，紀錄筆數顯示為 0，
    平均溫度顯示為 NULL，才是一份完整的健康檢查報表。
    """
    sql = """
        SELECT sensors.sensor_name,
               sensors.location,
               sensors.is_active,
               COUNT(sensor_logs.id) AS record_count,
               AVG(sensor_logs.temperature) AS avg_temperature,
               SUM(
                   CASE
                       WHEN sensor_logs.temperature IS NULL THEN 0
                       WHEN sensor_logs.humidity IS NULL THEN 0
                       WHEN sensor_logs.temperature < 0 THEN 1
                       WHEN sensor_logs.temperature > 50 THEN 1
                       WHEN sensor_logs.humidity < 0 THEN 1
                       WHEN sensor_logs.humidity > 100 THEN 1
                       ELSE 0
                   END
               ) AS out_of_range_count
        FROM sensors
        LEFT JOIN sensor_logs ON sensors.id = sensor_logs.sensor_id
        GROUP BY sensors.id
        ORDER BY sensors.sensor_name
    """
    print_result("10. 感測器健康檢查報表", conn, sql)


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
    """執行建表、灌資料，並依序跑過 10 題整合查詢。"""
    conn = get_connection()
    create_tables(conn)
    insert_sample_data(conn)

    query_1_latest_log_per_sensor(conn)
    query_2_active_sensor_count_per_location(conn)
    query_3_avg_temp_humidity_per_location(conn)
    query_4_missing_humidity_ratio(conn)
    query_5_top_3_sensors_by_record_count(conn)
    query_6_location_with_highest_avg_temp(conn)
    query_7_anomaly_overview_with_location(conn)
    query_8_sensors_with_any_anomaly(conn)
    query_9_sensor_type_active_inactive_count(conn)
    query_10_sensor_health_report(conn)

    conn.close()


if __name__ == "__main__":
    main()
