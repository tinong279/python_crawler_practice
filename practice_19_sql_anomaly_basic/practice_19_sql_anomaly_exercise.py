"""
practice_19_sql_anomaly_basic（練習版，不含答案）

Week 12 目標：
- HAVING 搭配門檻值找出異常感測器
- 異常資料查詢：NULL 值、數值超出合理範圍、邏輯矛盾、重複紀錄
- 完成以下 10 題異常資料查詢

資料表結構與測試資料（含刻意設計的異常資料）跟含答案版完全相同，
寫完之後可以直接跟答案版對照執行結果是否一致。

使用方式：
    1. 直接執行看看目前狀態：
       python practice_19_sql_anomaly_basic_exercise.py
       （建表與灌資料已經完成，10 題查詢目前都還是空的，
        跑起來只會印出「(尚未撰寫 SQL)」）
    2. 依序把每個 query_N 函式裡的 sql = \"\"\" \"\"\" 補上自己的 SQL
    3. 每寫完一題就重新執行一次，確認輸出結果符合題目要求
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
    灌入測試資料，與含答案版完全相同，方便寫完後對照結果。

    在原本 8 筆正常資料之外，額外加入 4 筆刻意設計的異常紀錄：
        - Sensor-A 新增一筆濕度 200（超過 100% 的不合理值）
        - Sensor-A 新增一筆溫度 36（讓平均溫度被拉高，方便練 HAVING）
        - Sensor-B 新增一筆溫度 -3（負溫度，物理上不合理）
        - Sensor-C 新增一筆與既有紀錄完全相同的重複資料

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
# 以下 10 題請自行補上 SQL，sql 變數目前都是空字串
# ---------------------------------------------------------------


def query_1_null_temperature(conn: sqlite3.Connection) -> None:
    """1. 查詢溫度是 NULL 的紀錄（提示：WHERE temperature IS NULL）"""
    sql = """
    SELECT sensors.sensor_name,sensor_records.temperature, sensor_records.recorded_at
    FROM sensor_records
    INNER JOIN sensors ON sensor_records.sensor_id = sensors.id
    WHERE sensor_records.temperature IS NULL
"""
    print_result("1. 溫度為 NULL 的紀錄", conn, sql)


def query_2_null_humidity(conn: sqlite3.Connection) -> None:
    """2. 查詢濕度是 NULL 的紀錄（提示：WHERE humidity IS NULL）"""
    sql = """
    SELECT sensors.sensor_name,sensor_records.humidity,sensor_records.recorded_at
    FROM sensor_records
    INNER JOIN sensors ON sensor_records.sensor_id = sensors.id
    WHERE sensor_records.humidity IS NULL
    """
    print_result("2. 濕度為 NULL 的紀錄", conn, sql)


def query_3_temperature_out_of_range(conn: sqlite3.Connection) -> None:
    """
    3. 查詢溫度超出合理範圍（假設合理範圍是 0 ~ 50 度）
    提示：WHERE temperature < 下限 OR temperature > 上限
    """
    sql = """
    SELECT sensors.sensor_name,sensor_records.temperature,sensor_records.recorded_at
    FROM sensor_records
    INNER JOIN sensors ON sensor_records.sensor_id = sensors.id
    WHERE sensor_records.temperature < 0 OR sensor_records.temperature > 50
"""
    print_result("3. 溫度超出合理範圍 (0~50)", conn, sql)


def query_4_humidity_out_of_range(conn: sqlite3.Connection) -> None:
    """4. 查詢濕度超出合理範圍（相對濕度合理範圍是 0% ~ 100%）"""
    sql = """
    SELECT sensors.sensor_name,sensor_records.humidity,sensor_records.recorded_at
    FROM sensor_records
    INNER JOIN sensors ON sensor_records.sensor_id = sensors.id
    WHERE sensor_records.humidity < 0 OR sensor_records.humidity >100
"""
    print_result("4. 濕度超出合理範圍 (0~100)", conn, sql)


def query_5_duplicate_records(conn: sqlite3.Connection) -> None:
    """
    5. 查詢重複紀錄：同一 sensor_id 在同一個 recorded_at 出現超過一次
    提示：GROUP BY sensor_id, recorded_at，搭配 HAVING COUNT(*) > 1
    """
    sql = """
    SELECT sensors.sensor_name, sensor_records.recorded_at, COUNT(*)AS duplicate_count
    FROM sensor_records
    -- 針對找出的那一堆顯示出名子，時間，堆數 COUNT(*)的名稱改成duplicate_count
    INNER JOIN sensors ON sensor_records.sensor_id = sensors.id
    -- 先把兩張表合再一起
    GROUP BY sensor_records.sensor_id, sensor_records.recorded_at
    -- 把id跟時間組再一起，像是組成一組鑰匙，鑰匙完全相同會在同一堆
    HAVING COUNT(*)>1
    -- 把大於1堆的留下來，
"""
    print_result("5. 同一時間點的重複紀錄", conn, sql)


def query_6_having_record_count_threshold(conn: sqlite3.Connection) -> None:
    """
    6. 用 HAVING 找出資料筆數超過門檻（>= 3 筆）的感測器
    提示：GROUP BY sensors.id，搭配 HAVING COUNT(...) >= 3
    """
    sql = """
    SELECT sensors.sensor_name,COUNT(sensor_records.id) AS record_count
    -- 5 顯示 感測器名字 ,紀錄筆數並叫做 record_count
    FROM sensor_records
    -- 1 決定資料的主要來源是 sensor_records
    INNER JOIN sensors ON sensor_records.sensor_id = sensors.id
    -- 2 透過 sensor_id = sensors.id 這個對應關係，接上感測器的基本資料
    GROUP BY sensors.id
    -- 3 依照 sensors.id（也就是感測器的編號）分堆
    HAVING COUNT(sensor_records.id)>=3
    -- 4 對「每一堆」分別去計算 COUNT(sensor_records.id),只留下數量 >= 3 的堆
    """
    print_result("6. 資料筆數 >= 3 的感測器 (HAVING)", conn, sql)


def query_7_inactive_but_has_records(conn: sqlite3.Connection) -> None:
    """
    7. 找出邏輯矛盾：感測器已停用（is_active = 0），卻還有紀錄
    提示：WHERE sensors.is_active = 0
    """
    sql = """
    SELECT sensors.sensor_name,sensors.is_active,sensor_records.recorded_at
    -- 顯示哪三個欄位：感測器名字、是否啟用的狀態值（0 或 1）、紀錄的時間。
    FROM sensor_records
    -- 查詢的資料來源是 sensor_records
    INNER JOIN sensors ON sensor_records.sensor_id = sensors.id
    -- 把 sensors 表接進來，規則sensor_id = sensors 表裡的 id
    WHERE sensors.is_active = 0
    -- 篩選條件:留下那台感測器 is_active 欄位等於 0 的紀錄
"""
    print_result("7. 已停用但仍有紀錄的感測器", conn, sql)


def query_8_active_but_never_reported(conn: sqlite3.Connection) -> None:
    """
    8. 找出啟用中、但從未回報過任何資料的感測器
    提示：FROM sensors LEFT JOIN sensor_records ...
          WHERE is_active = 1 AND sensor_records.id IS NULL
    """
    sql = """
    SELECT sensors.sensor_name,sensors.is_active
    -- 顯示篩選結果的名字跟地點
    FROM sensors 
    -- 這次要找感測器，主表設定sensors並用LEFT JOIN才會把所有主表感測器留下來
    LEFT JOIN sensor_records ON sensors.id = sensor_records.sensor_id 
    -- 這次不用INNER JOIN是因為合起來後，只會保留兩張表都有對應資料的列
    -- 這次用LEFT JOIN，才會把主表留下來，右表沒有的部分會補NULL上去
    WHERE sensors.is_active = 1 AND sensor_records.sensor_id IS NULL
    -- 篩選符合條件的感測器
"""
    print_result("8. 啟用中但從未回報資料的感測器", conn, sql)


def query_9_having_avg_temp_abnormally_high(conn: sqlite3.Connection) -> None:
    """
    9. 用 HAVING 找出平均溫度異常偏高（>= 35 度）的感測器
    提示：GROUP BY sensors.id，搭配 HAVING AVG(temperature) >= 35
    """
    sql = """
    SELECT sensors.sensor_name,AVG(sensor_records.temperature) AS avg_temperature
    FROM sensor_records
    INNER JOIN sensors ON sensor_records.sensor_id = sensors.id
    GROUP BY sensors.id 
    -- 依感測器分堆
    HAVING AVG(sensor_records.temperature) >=35
    -- 對每一堆分別計算平均溫度，只留下平均值 >= 35 的堆
"""
    print_result("9. 平均溫度異常偏高 (>= 35) 的感測器", conn, sql)


def query_10_anomaly_overview(conn: sqlite3.Connection) -> None:
    """
    10. 綜合題：列出所有異常紀錄總覽
    提示：把前面幾種條件（溫度 NULL、濕度 NULL、溫度超出範圍、
          濕度超出範圍）用 OR 串在同一個 WHERE 子句裡
    """
    sql = """
    SELECT sensors.sensor_name,sensor_records.temperature,
           sensor_records.humidity,sensor_records.recorded_at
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
    執行 SQL 並印出結果；若 sql 是空字串，代表這題還沒寫，直接提示尚未撰寫。

    Args:
        title: 顯示用的題目標題。
        conn: 資料庫連線。
        sql: 要執行的 SQL 字串，空字串代表尚未作答。
    """
    print(f"\n=== {title} ===")

    if not sql.strip():
        print("(尚未撰寫 SQL)")
        return

    cursor = conn.cursor()
    cursor.execute(sql)
    rows = cursor.fetchall()

    if not rows:
        print("(沒有符合的資料)")
        return

    for row in rows:
        print(dict(row))


def main() -> None:
    """執行建表、灌資料，並依序跑過 10 題查詢。"""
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
