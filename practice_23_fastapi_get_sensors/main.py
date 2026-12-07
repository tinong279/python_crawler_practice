"""
Week 17：FastAPI 查詢 sensors（練習版，不含答案）
驗收成果：可以呼叫 GET /sensors
"""

import sqlite3
from datetime import datetime, timezone
from pathlib import Path

from fastapi import FastAPI

# 資料庫檔案路徑（由 init_db.py 產生）
DB_PATH = Path(__file__).parent / "sensor_monitor.db"

app = FastAPI(title="Sensor Monitor API", version="0.2.0")


# TODO 1：實作 get_all_sensors() 函式（這是「資料庫層」，不是路由）
# 需求：
#   - 回傳型別：list[dict]，每個 dict 代表一台感測器
#   - 每個 dict 要有五個欄位：id、sensor_name、location、sensor_type、is_active
#   - 依 id 由小到大排序
# 提示：
#   - 連線：sqlite3.connect(DB_PATH)
#   - 讓查詢結果可以轉成 dict：conn.row_factory = sqlite3.Row
#   - 把每一列轉成 dict：dict(row)
#   - 查完一定要關閉連線，用 try ... finally 確保即使出錯也會關閉
def get_all_sensors() -> list[dict]:
    """查詢全部感測器，依 id 由小到大排序。"""
    # 步驟 1：建立連線
    conn = sqlite3.connect(DB_PATH)

    # 步驟 2：讓每一列可用欄位名稱取值
    conn.row_factory = sqlite3.Row

    try:
        # 步驟 4：執行查詢（SQL 自己寫）
        cursor = conn.execute("""
            SELECT id, sensor_name, location, sensor_type, is_active
            FROM sensors
            ORDER BY id
            """)
        # 步驟 5：把每一列轉成 dict，組成 list 回傳
        return [dict(row) for row in cursor.fetchall()]
    finally:
        # 步驟 3：不論成功或失敗都關閉連線
        conn.close()


@app.get("/health")
def health_check() -> dict:
    """服務存活檢查（Week 16 已完成，這裡直接提供）。"""
    return {
        "status": "ok",
        "service": "sensor-monitor",
        "time": datetime.now(timezone.utc).isoformat(),
    }


# TODO 2：實作 GET /sensors 路由
# 需求：呼叫 get_all_sensors()，把結果回傳
# 提示：
#   - 用裝飾器 @app.get("路徑") 綁定方法與路徑，路徑要和 Week 14 規格表一致
#   - 路由函式只負責「接請求、回傳結果」，查資料庫的細節交給 TODO 1 的函式
#   - 補上回傳型別標註
@app.get("/sensors")
def list_sensors() -> list[dict]:
    """查詢全部感測器(對應 Week 14 規格表的 GET /sensors)。"""
    return get_all_sensors()
