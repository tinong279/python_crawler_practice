"""
practice_19_sql_anomaly_basic

Week 12 目標：
- HAVING 搭配門檻值找出異常感測器
- 異常資料查詢：NULL 值、數值超出合理範圍、邏輯矛盾、重複紀錄
- 完成 10 題異常資料查詢

沿用 practice_17 / practice_18 相同的 sensors / sensor_records 結構，
但額外加入 4 筆刻意設計的異常紀錄，讓查詢真的有東西可以抓。

執行方式：
    python practice_19_sql_anomaly_basic.py
"""

import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).parent / "practice19.db"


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

    在 practice_17 / 18 原本的 8 筆紀錄之外，額外加入 4 筆刻意設計的
    異常紀錄，讓這份練習的每一題都能真的查出東西：

        - Sensor-A 新增一筆濕度 200（超過 100% 的不合理值）
        - Sensor-A 新增一筆溫度 36（讓平均溫度被拉高，方便練 HAVING）
        - Sensor-B 新增一筆溫度 -3（負溫度，物理上不合理，此處假設監測
          環境不會有零下溫度）
        - Sensor-C 新增一筆與既有紀錄完全相同的重複資料
          （同一 sensor_id、同一 recorded_at）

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
        # 原本的正常資料
        (1, 28.5, 55.0, "2026-08-19 08:00:00"),
        (1, 31.2, 58.0, "2026-08-19 09:00:00"),
        (2, 27.0, 60.0, "2026-08-19 08:00:00"),
        (2, 33.5, 65.0, "2026-08-19 10:00:00"),
        (3, 29.8, 72.0, "2026-08-19 08:00:00"),
        (3, 30.5, 75.0, "2026-08-19 11:00:00"),
        (4, 32.1, None, "2026-08-19 09:00:00"),
        (5, None, 68.0, "2026-08-19 09:00:00"),
        # 新增的異常資料
        (1, 45.0, 200.0, "2026-08-19 10:00:00"),  # 濕度超標（>100）
        (1, 36.0, 60.0, "2026-08-19 12:00:00"),  # 用來拉高 Sensor-A 平均溫度
        (2, -3.0, 50.0, "2026-08-19 11:00:00"),  # 溫度為負值（不合理）
        (3, 29.8, 72.0, "2026-08-19 08:00:00"),  # 與第 5 筆完全重複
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
# 10 題異常資料查詢
# ---------------------------------------------------------------


def query_1_null_temperature(conn: sqlite3.Connection) -> None:
    """1. 查詢溫度是 NULL 的紀錄（WHERE temperature IS NULL）"""
    sql = """
        SELECT sensors.sensor_name, sensor_records.temperature, sensor_records.recorded_at
        FROM sensor_records
        INNER JOIN sensors ON sensor_records.sensor_id = sensors.id
        WHERE sensor_records.temperature IS NULL
    """
    print_result("1. 溫度為 NULL 的紀錄", conn, sql)


def query_2_null_humidity(conn: sqlite3.Connection) -> None:
    """2. 查詢濕度是 NULL 的紀錄（WHERE humidity IS NULL）"""
    sql = """
        SELECT sensors.sensor_name, sensor_records.humidity, sensor_records.recorded_at
        FROM sensor_records
        INNER JOIN sensors ON sensor_records.sensor_id = sensors.id
        WHERE sensor_records.humidity IS NULL
    """
    print_result("2. 濕度為 NULL 的紀錄", conn, sql)


def query_3_temperature_out_of_range(conn: sqlite3.Connection) -> None:
    """
    3. 查詢溫度超出合理範圍（假設合理範圍是 0 ~ 50 度）

    這裡的合理範圍是依情境假設出來的門檻，實際專案要用真實感測器
    規格書定義的量測範圍，不能憑感覺亂訂。
    """
    sql = """
        SELECT sensors.sensor_name, sensor_records.temperature, sensor_records.recorded_at
        FROM sensor_records
        INNER JOIN sensors ON sensor_records.sensor_id = sensors.id
        WHERE sensor_records.temperature < 0 OR sensor_records.temperature > 50
    """
    print_result("3. 溫度超出合理範圍 (0~50)", conn, sql)


def query_4_humidity_out_of_range(conn: sqlite3.Connection) -> None:
    """4. 查詢濕度超出合理範圍（相對濕度合理範圍是 0% ~ 100%）"""
    sql = """
        SELECT sensors.sensor_name, sensor_records.humidity, sensor_records.recorded_at
        FROM sensor_records
        INNER JOIN sensors ON sensor_records.sensor_id = sensors.id
        WHERE sensor_records.humidity < 0 OR sensor_records.humidity > 100
    """
    print_result("4. 濕度超出合理範圍 (0~100)", conn, sql)


def query_5_duplicate_records(conn: sqlite3.Connection) -> None:
    """
    5. 查詢重複紀錄：同一 sensor_id 在同一個 recorded_at 出現超過一次

    做法：以 sensor_id + recorded_at 分組，用 HAVING COUNT(*) > 1
    抓出分組後筆數大於 1 的組合，代表同一時間點被重複記錄了。
    """
    sql = """
        SELECT sensors.sensor_name, sensor_records.recorded_at, COUNT(*) AS duplicate_count
        FROM sensor_records
        INNER JOIN sensors ON sensor_records.sensor_id = sensors.id
        GROUP BY sensor_records.sensor_id, sensor_records.recorded_at
        HAVING COUNT(*) > 1
    """
    print_result("5. 同一時間點的重複紀錄", conn, sql)


def query_6_having_record_count_threshold(conn: sqlite3.Connection) -> None:
    """
    6. 用 HAVING 找出資料筆數超過門檻（>= 3 筆）的感測器

    這是 Week 12 驗收成果直接對應的題目：能找出資料筆數超過門檻的 sensor。
    """
    sql = """
        SELECT sensors.sensor_name, COUNT(sensor_records.id) AS record_count
        FROM sensor_records
        INNER JOIN sensors ON sensor_records.sensor_id = sensors.id
        GROUP BY sensors.id
        HAVING COUNT(sensor_records.id) >= 3
    """
    print_result("6. 資料筆數 >= 3 的感測器 (HAVING)", conn, sql)


def query_7_inactive_but_has_records(conn: sqlite3.Connection) -> None:
    """
    7. 找出邏輯矛盾：感測器已停用（is_active = 0），卻還有紀錄

    這種情況實務上代表感測器已經下線登記，但硬體還在傳資料，
    可能是登記流程漏做，或是硬體該關沒關，都算資料異常。
    """
    sql = """
        SELECT sensors.sensor_name, sensors.is_active, sensor_records.recorded_at
        FROM sensor_records
        INNER JOIN sensors ON sensor_records.sensor_id = sensors.id
        WHERE sensors.is_active = 0
    """
    print_result("7. 已停用但仍有紀錄的感測器", conn, sql)


def query_8_active_but_never_reported(conn: sqlite3.Connection) -> None:
    """
    8. 找出啟用中、但從未回報過任何資料的感測器

    做法：LEFT JOIN 保留全部 sensors，篩出 is_active = 1
    且 sensor_records.id IS NULL 的感測器，代表設備已啟用卻沒資料，
    可能是硬體故障或還沒接上線。
    """
    sql = """
        SELECT sensors.sensor_name, sensors.location
        FROM sensors
        LEFT JOIN sensor_records ON sensors.id = sensor_records.sensor_id
        WHERE sensors.is_active = 1 AND sensor_records.id IS NULL
    """
    print_result("8. 啟用中但從未回報資料的感測器", conn, sql)


def query_9_having_avg_temp_abnormally_high(conn: sqlite3.Connection) -> None:
    """
    9. 用 HAVING 找出平均溫度異常偏高（>= 35 度）的感測器

    跟 practice_18 第 8 題（>= 30）類似，這裡刻意把門檻拉高到 35，
    只有真正被異常值拉高平均的感測器才會被抓出來。
    """
    sql = """
        SELECT sensors.sensor_name, AVG(sensor_records.temperature) AS avg_temperature
        FROM sensor_records
        INNER JOIN sensors ON sensor_records.sensor_id = sensors.id
        GROUP BY sensors.id
        HAVING AVG(sensor_records.temperature) >= 35
    """
    print_result("9. 平均溫度異常偏高 (>= 35) 的感測器", conn, sql)


def query_10_anomaly_overview(conn: sqlite3.Connection) -> None:
    """
    10. 綜合題：列出所有異常紀錄總覽

    條件（符合任一項就算異常）：
        - 溫度為 NULL
        - 濕度為 NULL
        - 溫度超出 0~50 合理範圍
        - 濕度超出 0~100 合理範圍
    """
    sql = """
        SELECT sensors.sensor_name, sensor_records.temperature,
               sensor_records.humidity, sensor_records.recorded_at
        FROM sensor_records
        INNER JOIN sensors ON sensor_records.sensor_id = sensors.id
        WHERE sensor_records.temperature IS NULL
           OR sensor_records.humidity IS NULL
           OR sensor_records.temperature < 0
           OR sensor_records.temperature > 50
           OR sensor_records.humidity < 0
           OR sensor_records.humidity > 100
    """
    print_result("10. 異常紀錄總覽", conn, sql)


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
    """執行建表、灌資料，並依序跑過 10 題異常資料查詢。"""
    conn = get_connection()
    create_tables(conn)
    insert_sample_data(conn)

    query_1_null_temperature(conn)
    query_2_null_humidity(conn)
    query_3_temperature_out_of_range(conn)
    query_4_humidity_out_of_range(conn)
    query_5_duplicate_records(conn)
    query_6_having_record_count_threshold(conn)
    query_7_inactive_but_has_records(conn)
    query_8_active_but_never_reported(conn)
    query_9_having_avg_temp_abnormally_high(conn)
    query_10_anomaly_overview(conn)

    conn.close()


if __name__ == "__main__":
    main()
