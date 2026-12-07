"""
practice_20_sql_project_integration（練習版，不含答案）

Week 13 目標：
- 設計 sensors、sensor_logs 資料表
- 整合前面學過的 JOIN、GROUP BY、HAVING、異常資料判斷
- 新增兩個技巧：子查詢（subquery）、CASE WHEN 條件判斷
- 完成以下 10 題整合查詢

資料表結構與測試資料跟含答案版完全相同，寫完之後可以直接跟答案版
對照執行結果是否一致。

使用方式：
    1. 直接執行看看目前狀態：
       python practice_20_sql_project_integration_exercise.py
       （建表與灌資料已經完成，10 題查詢目前都還是空的，
        跑起來只會印出「(尚未撰寫 SQL)」）
    2. 依序把每個 query_N 函式裡的 sql = \"\"\" \"\"\" 補上自己的 SQL
    3. 每寫完一題就重新執行一次，確認輸出結果符合題目要求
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
    灌入測試資料，與含答案版完全相同，方便寫完後對照結果。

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
# 以下 10 題請自行補上 SQL，sql 變數目前都是空字串
# ---------------------------------------------------------------


def query_1_latest_log_per_sensor(conn: sqlite3.Connection) -> None:
    """
    1. 查每台感測器「最新一筆」紀錄
    提示：先寫一個子查詢，算出每個 sensor_id 對應的
          MAX(recorded_at)，再用 WHERE (sensor_id, recorded_at) IN (子查詢)
          去外層的 sensor_logs 比對，抓出對應那一整筆資料
    """
    sql = """
    SELECT sensors.sensor_name,sensor_logs.recorded_at
    --最終要輸出的欄位：感測器名稱、以及那筆紀錄的時間。
    FROM sensor_logs
    --資料的主要來源表是 sensor_logs
    INNER JOIN sensors ON sensor_logs.sensor_id = sensors.id
    --把兩張表用 sensor_id = sensors.id 這個關聯條件「接起來」
    WHERE (sensor_logs.sensor_id,sensor_logs.recorded_at) IN(
    -- 子查詢:對sensor_logs 依 sensor_id 分組，
    -- MAX(recorded_at)：算出每組(每台感測器)recorded_at的最大值(最新時間)
    SELECT sensor_id,MAX(recorded_at)
    FROM sensor_logs
    GROUP BY sensor_id
    ) 
    """
    print_result("1. 每台感測器最新一筆紀錄", conn, sql)


def query_2_active_sensor_count_per_location(conn: sqlite3.Connection) -> None:
    """2. 查每個地點目前啟用中的感測器有幾台（提示：WHERE is_active = 1，GROUP BY location）"""
    sql = """
    SELECT location, COUNT(*) AS active_sensor_count
    --顯示地點，COUNT(*)：它會去算這堆裡有幾列，剛好等於每堆有幾台
    FROM sensors
    --這張表就有全部資訊，不需要接其他資料表
    WHERE is_active = 1
    --篩出正再啟用中的
    GROUP BY location
    --依照地點排一組
"""
    print_result("2. 每個地點啟用中的感測器數量", conn, sql)


def query_3_avg_temp_humidity_per_location(conn: sqlite3.Connection) -> None:
    """3. 查每個地點的平均溫度與平均濕度（提示：同一個 SELECT 裡放兩個 AVG(...)）"""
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
    提示：COUNT(*) 算總筆數；用
          SUM(CASE WHEN humidity IS NULL THEN 1 ELSE 0 END)
          算濕度是 NULL 的筆數
    """
    sql = """
    SELECT sensors.sensor_name,COUNT(*) AS total_count,
    SUM(CASE WHEN sensor_logs.humidity IS NULL THEN 1 ELSE 0 END) AS missing_humidity_count
    FROM sensor_logs
    INNER JOIN sensors ON sensor_logs.sensor_id = sensors.id
    GROUP BY sensors.id
    
    """
    print_result("4. 每台感測器的濕度缺漏筆數", conn, sql)


def query_5_top_3_sensors_by_record_count(conn: sqlite3.Connection) -> None:
    """5. 查資料筆數最多的前 3 名感測器（提示：GROUP BY + ORDER BY ... DESC + LIMIT 3）"""
    sql = """
    --執行順序FROM → GROUP BY → ORDER BY → LIMIT → SELECT
    SELECT sensors.sensor_name,COUNT(sensor_logs.sensor_id)AS record_count
    --顯示感測器名字，以及這堆裡有幾筆紀錄（用 COUNT(sensor_logs.sensor_id) 算出來，取別名 record_count）
    FROM sensor_logs
    --查詢的原始資料來源是 sensor_logs
    INNER JOIN sensors ON sensor_logs.sensor_id=sensors.id
    --把每一筆紀錄，透過 sensor_id = sensors.id 這個對應關係，接上感測器的基本資料
    GROUP BY sensors.id 
    --把接好的 12 筆資料，依照 sensors.id（感測器編號）分堆
    ORDER BY record_count DESC 
    --依照 record_count（也就是每堆的紀錄筆數）由大到小排序。DESC 是 descending（遞減）
    LIMIT 3
    --只取最前面 3 筆
    """
    print_result("5. 資料筆數最多的前 3 名感測器", conn, sql)


def query_6_location_with_highest_avg_temp(conn: sqlite3.Connection) -> None:
    """6. 查平均溫度最高的地點是哪一個（提示：GROUP BY location + ORDER BY AVG(...) DESC + LIMIT 1）"""
    sql = """
    --SQL 實際執行順序 FROM → GROUP BY → ORDER BY → LIMIT → SELECT
    SELECT sensors.location,AVG(sensor_logs.temperature) AS avg_temperature
    --SELECT = 決定最終要顯示哪些欄位,地點名稱,平均值的結果avg_temperature
    FROM sensor_logs
    --資料來源是 sensor_logs
    INNER JOIN sensors ON sensor_logs.sensor_id = sensors.id
    --把12 筆資料接好
    GROUP BY sensors.location
    --用地點分推
    ORDER BY avg_temperature DESC
    --把「機房」「倉庫」這兩筆結果，依照剛剛算出來的 avg_temperature 由大到小排序。
    LIMIT 1
    --取最大的1個
"""
    print_result("6. 平均溫度最高的地點", conn, sql)


def query_7_anomaly_overview_with_location(conn: sqlite3.Connection) -> None:
    """
    7. 異常紀錄總覽，並多加地點欄位
    提示：跟 practice_19 第 10 題的 WHERE 條件相同，
          SELECT 裡多加一個 sensors.location
    """
    sql = """
    SELECT sensors.location,sensors.sensor_name,sensor_logs.temperature,sensor_logs.humidity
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
    提示：跟第 7 題條件相同，但 SELECT 只列 sensor_name，
          前面加上 DISTINCT 去掉重複的感測器名稱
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
    """9. 查每個 sensor_type 底下，啟用中與停用中的數量各多少（提示：GROUP BY 同時放兩個欄位）"""
    sql = """
    SELECT sensor_type, is_active, COUNT(*) AS sensor_count
    --顯示種類，啟用狀態，數量總合
    FROM sensors
    --從sensors來查詢
    GROUP BY sensor_type, is_active
    --把 sensor_type與is_active都相同的為一組
    
    """
    print_result("9. 各 sensor_type 的啟用/停用數量", conn, sql)


def query_10_sensor_health_report(conn: sqlite3.Connection) -> None:
    """
    10. 綜合健康檢查報表
    提示：FROM sensors LEFT JOIN sensor_logs ...（保留沒紀錄的感測器）
          GROUP BY sensors.id
          SELECT 裡放：sensor_name、location、is_active、
          COUNT(sensor_logs.id)、AVG(temperature)、
          以及一個用 CASE WHEN 判斷是否異常、再用 SUM 加總的欄位
    """
    sql = """
    SELECT sensors.sensor_name,sensors.location,
    sensors.is_active,
    COUNT(sensor_logs.id),
    AVG(sensor_logs.temperature),
    SUM(CASE WHEN sensor_logs.humidity IS NULL THEN 1 ELSE 0 END)AS missing_humidity_count,
    SUM(CASE WHEN sensor_logs.temperature IS NULL THEN 1 ELSE 0 END)AS missing_temperature_count
    FROM sensors 
    LEFT JOIN sensor_logs ON sensors.id = sensor_logs.sensor_id
    --LEFT JOIN是以左邊的表為主(sensors)，要跟上一行一起看(FROM sensors)，
    --sensors整個表都會留著跟sensor_logs合再一起，如果sensor_logs沒有資料就補null填上去
    GROUP BY sensors.id
    
    """
    print_result("10. 感測器健康檢查報表", conn, sql)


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
