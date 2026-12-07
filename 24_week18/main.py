"""
Week 18：FastAPI 新增感測器紀錄（練習版，不含答案）

Week 18 目標：
- 完成 POST /sensors/{sensor_id}/logs
- 驗收成果：可以新增一筆紀錄，並在資料庫看到

新觀念：
    1. Request Body：前端送來的 JSON，用 Pydantic 模型接收並驗證
    2. 寫入資料庫後一定要 commit()
    3. 感測器不存在 -> 404；欄位格式錯誤 -> 422（FastAPI 自動處理）
    4. 新增成功 -> 201

啟動方式（Windows cmd，在專案資料夾內）：
    .venv\\Scripts\\activate
    pip install -r requirements.txt
    python init_db.py
    uvicorn main:app --reload

驗證方式：
    瀏覽器開啟 http://127.0.0.1:8000/docs
    找到 POST /sensors/{sensor_id}/logs，按 Try it out 測試
    （POST 不能直接用網址列測試，請用 /docs）
"""

import sqlite3
from datetime import datetime, timezone
from pathlib import Path

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

# 資料庫檔案路徑（由 init_db.py 產生）
DB_PATH = Path(__file__).parent / "sensor_monitor.db"

app = FastAPI(title="Sensor Monitor API", version="0.3.0")


def get_connection() -> sqlite3.Connection:
    """建立連線，並讓查詢結果可用欄位名稱取值（這裡直接提供）。"""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


# TODO 1：定義 Request Body 的 Pydantic 模型 SensorLogCreate
# 需求：
#   - 繼承 BaseModel
#   - temperature：float 或 None，預設 None
#   - humidity：float 或 None，預設 None，且只能在 0~100 之間
#   - recorded_at：str 或 None，預設 None（沒給就由伺服器補現在時間）
# 提示：
#   - 「可以是 float 也可以是 None」寫成：float | None = None
#   - 範圍限制用 Field(default=None, ge=0, le=100)
#     （ge = 大於等於，le = 小於等於）
class SensorLogCreate(BaseModel):  # <- 這行還缺少繼承，請自行修改
    """新增感測器紀錄時，前端送來的 JSON 格式。"""

    # 可以是小數，也可以不給（預設 None）
    temperature: float | None = None
    # 濕度只能在 0~100 之間，超出範圍 FastAPI 會自動回 422
    humidity: float | None = Field(default=None, ge=0, le=100)
    # 沒給時間的話，之後在 TODO 3 補上現在時間
    recorded_at: str | None = None


# ---------------------------------------------------------------
# 前面週次已完成的函式與路由，這裡直接提供
# ---------------------------------------------------------------
def get_all_sensors() -> list[dict]:
    """查詢全部感測器，依 id 由小到大排序。"""
    conn = get_connection()
    try:
        cursor = conn.execute(
            "SELECT id, sensor_name, location, sensor_type, is_active "
            "FROM sensors ORDER BY id"
        )
        return [dict(row) for row in cursor.fetchall()]
    finally:
        conn.close()


@app.get("/health")
def health_check() -> dict:
    """服務存活檢查。"""
    return {
        "status": "ok",
        "service": "sensor-monitor",
        "time": datetime.now(timezone.utc).isoformat(),
    }


@app.get("/sensors")
def list_sensors() -> list[dict]:
    """查詢全部感測器。"""
    return get_all_sensors()


# TODO 2：實作 sensor_exists(sensor_id: int) -> bool
# 需求：sensors 表裡有這個 id 回傳 True，沒有回傳 False
# 提示：
#   - SQL：SELECT 1 FROM sensors WHERE id = ?
#   - 參數用 (sensor_id,) 傳入（注意逗號，單一元素的 tuple 要有逗號）
#   - cursor.fetchone() 找不到資料會回傳 None
#   - 一樣用 try ... finally 確保連線關閉
def sensor_exists(sensor_id: int) -> bool:
    """回傳 sensors 表裡是否有這個id"""
    conn = get_connection()
    try:
        # ? 是佔位符，值放在後面的 (sensor_id,)，單一元素要加逗號
        cursor = conn.execute(
            "SELECT 1 FROM sensors WHERE id = ?",
            (sensor_id,),
        )
        return cursor.fetchone() is not None
    finally:
        conn.close()


# TODO 3：實作 insert_sensor_log(sensor_id: int, log: SensorLogCreate) -> dict
# 需求：
#   - 把一筆紀錄寫入 sensor_logs，並回傳「剛新增的那一筆」（dict）
#   - recorded_at 沒給的話，用目前 UTC 時間，格式 "2026-10-15 08:00:00"
# 提示：
#   - 取得時間字串：datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
#   - 「沒給就用預設值」可以寫：log.recorded_at or 預設值
#   - INSERT 欄位：sensor_id, temperature, humidity, recorded_at
#   - 值一定要用 ? 佔位符傳入，不可以用字串相加（避免 SQL Injection）
#   - 寫入後一定要 conn.commit()，否則資料不會保存
#   - 剛新增的 id：cursor.lastrowid，再用 SELECT 查回那一筆轉成 dict
def insert_sensor_log(sensor_id: int, log: SensorLogCreate) -> dict:
    """新增一筆紀錄到 sensor_logs，並回傳剛新增的那一筆。"""
    recorded_at = log.recorded_at or datetime.now(timezone.utc).strftime(
        "%Y-%m-%d %H:%M:%S"
    )
    conn = get_connection()
    try:
        # 多行字串每行結尾要補空格，否則相鄰字串會黏在一起
        cursor = conn.execute(
            "INSERT INTO sensor_logs(sensor_id, temperature, humidity, recorded_at)"
            "VALUES(?,?,?,?)",
            (sensor_id, log.temperature, log.humidity, recorded_at),
        )
        # 寫入一定要 commit，否則關閉連線後資料不會保存
        conn.commit()
        new_id = cursor.lastrowid

        row = conn.execute(
            "SELECT id, sensor_id, temperature, humidity, recorded_at "
            "FROM sensor_logs WHERE id = ?",
            (new_id,),
        ).fetchone()
        return dict(row)
    finally:
        conn.close()


# TODO 4：實作 POST /sensors/{sensor_id}/logs 路由
# 需求：
#   - 路徑參數 sensor_id（int），Request Body 型別是 SensorLogCreate
#   - 感測器不存在 -> 回 404，detail 為 "Sensor not found"
#   - 新增成功 -> 回 201，內容是剛新增的那筆紀錄
# 提示：
#   - 裝飾器：@app.post("/sensors/{sensor_id}/logs", status_code=201)
#   - 函式參數：sensor_id: int, log: SensorLogCreate
#   - 回 404：raise HTTPException(status_code=404, detail="...")
#   - 路由只負責串接，邏輯交給 TODO 2、TODO 3 的函式
@app.post("/sensors/{sensor_id}/logs", status_code=201)
def create_sensor_log(sensor_id: int, log: SensorLogCreate) -> dict:
    """新增某台感測器的一筆紀錄;感測器不存在時回404。"""
    # 先檢查感測器是否存在，不存在就回 404
    if not sensor_exists(sensor_id):
        raise HTTPException(status_code=404, detail="Sensor not found")

    # 存在才寫入，並回傳剛新增的那一筆
    return insert_sensor_log(sensor_id, log)
