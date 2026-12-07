"""
Week 19：FastAPI 查詢單一感測器與其紀錄（練習版，不含答案）

Week 19 目標：
- 完成 GET /sensors/{sensor_id}
- 完成 GET /sensors/{sensor_id}/logs?limit=N
- 驗收成果：可以查單一感測器、查某台感測器最新 N 筆紀錄，找不到時回 404

新觀念：
    1. 路徑參數（sensor_id）與查詢參數（limit）的差別
    2. 用 Query(ge=1, le=100) 限制查詢參數範圍
    3. 查不到資料時回傳 None，由路由決定回 404

驗證方式：
    瀏覽器開啟 http://127.0.0.1:8000/docs，用 Try it out 測試

啟動方式：
    python init_db.py
    uvicorn main:app --reload
"""

import sqlite3
from datetime import datetime, timezone
from pathlib import Path

from fastapi import FastAPI, HTTPException, Query
from pydantic import BaseModel, Field

# 資料庫檔案路徑（由 init_db.py 產生）
DB_PATH = Path(__file__).parent / "sensor_monitor.db"

app = FastAPI(title="Sensor Monitor API", version="0.4.0")


def get_connection() -> sqlite3.Connection:
    """建立連線，並讓查詢結果可用欄位名稱取值。"""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


# ---------------------------------------------------------------
# 前面週次已完成的內容，這裡直接提供
# ---------------------------------------------------------------
class SensorLogCreate(BaseModel):
    """新增感測器紀錄時，前端送來的 JSON 格式。"""

    temperature: float | None = None
    humidity: float | None = Field(default=None, ge=0, le=100)
    recorded_at: str | None = None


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


def sensor_exists(sensor_id: int) -> bool:
    """回傳 sensors 表裡是否有這個 id。"""
    conn = get_connection()
    try:
        cursor = conn.execute("SELECT 1 FROM sensors WHERE id = ?", (sensor_id,))
        return cursor.fetchone() is not None
    finally:
        conn.close()


def insert_sensor_log(sensor_id: int, log: SensorLogCreate) -> dict:
    """新增一筆紀錄到 sensor_logs，並回傳剛新增的那一筆。"""
    recorded_at = log.recorded_at or datetime.now(timezone.utc).strftime(
        "%Y-%m-%d %H:%M:%S"
    )
    conn = get_connection()
    try:
        cursor = conn.execute(
            "INSERT INTO sensor_logs (sensor_id, temperature, humidity, recorded_at) "
            "VALUES (?, ?, ?, ?)",
            (sensor_id, log.temperature, log.humidity, recorded_at),
        )
        conn.commit()
        row = conn.execute(
            "SELECT id, sensor_id, temperature, humidity, recorded_at "
            "FROM sensor_logs WHERE id = ?",
            (cursor.lastrowid,),
        ).fetchone()
        return dict(row)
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


@app.post("/sensors/{sensor_id}/logs", status_code=201)
def create_sensor_log(sensor_id: int, log: SensorLogCreate) -> dict:
    """新增某台感測器的一筆紀錄；感測器不存在時回 404。"""
    if not sensor_exists(sensor_id):
        raise HTTPException(status_code=404, detail="Sensor not found")
    return insert_sensor_log(sensor_id, log)


# TODO 1：實作 get_sensor_by_id(sensor_id: int) -> dict | None
# 需求：
#   - 依 id 查詢單一感測器，回傳 dict（五個欄位：id、sensor_name、location、
#     sensor_type、is_active）
#   - 找不到時回傳 None（不要丟出錯誤）
# 提示：
#   - SQL：SELECT ... FROM sensors WHERE id = ?，參數 (sensor_id,)
#   - fetchone() 找不到資料會回傳 None
#   - 不能對 None 直接做 dict(None)，要先判斷 row is None
#   - 一樣用 get_connection() 與 try ... finally 確保連線關閉
def get_sensor_by_id(sensor_id: int) -> dict | None:
    """依id查詢單一感測器；找不到時回傳None。"""
    conn = get_connection()
    try:
        cursor = conn.execute(
            "SELECT id, sensor_name, location, sensor_type, is_active "
            "FROM sensors WHERE id = ?",
            (sensor_id,),
        )
        row = cursor.fetchone()
        # 找不到時 row 是 None，不能直接 dict(None)
        if row is None:
            return None
        return dict(row)
    finally:
        conn.close()


# TODO 2：實作 GET /sensors/{sensor_id} 路由
# 需求：
#   - 回傳單一感測器的 dict
#   - 找不到時回 404，detail 為 "Sensor not found"
# 提示：
#   - 裝飾器：@app.get("/sensors/{sensor_id}")
#   - 呼叫 TODO 1 的函式，結果是 None 就 raise HTTPException(404, ...)
#   - 注意：路徑 /sensors/{sensor_id} 與 /sensors 是不同的路由，不會互相衝突
@app.get("/sensors/{sensor_id}")
def get_sensor(sensor_id: int) -> dict:
    """查詢單一感測器;找不到時回404。"""
    sensor = get_sensor_by_id(sensor_id)
    # None 代表資料庫查不到，由路由負責回404
    if sensor is None:
        raise HTTPException(status_code=404, detail="Sensor not found")
    return sensor


# TODO 3：實作 get_logs_by_sensor(sensor_id: int, limit: int) -> list[dict]
# 需求：
#   - 查詢某台感測器的紀錄，依 recorded_at 由新到舊排序
#   - 最多回傳 limit 筆
#   - 五個欄位：id、sensor_id、temperature、humidity、recorded_at
# 提示：
#   - SQL 結構：SELECT ... FROM sensor_logs WHERE ... ORDER BY ... DESC LIMIT ?
#   - 兩個 ? 的參數順序要和 SQL 裡出現的順序一致：(sensor_id, limit)
#   - 多行字串每行結尾要補空格（Week 18 踩過的坑）
#   - 回傳 [dict(row) for row in cursor.fetchall()]
def get_logs_by_sensor(sensor_id: int, limit: int) -> list[dict]:
    conn = get_connection()
    try:
        cursor = conn.execute(
            "SELECT id,sensor_id, temperature, humidity, recorded_at "
            "FROM sensor_logs WHERE sensor_id = ?"
            "ORDER BY recorded_at DESC LIMIT ?",
            (sensor_id, limit),
        )
        return [dict(row) for row in cursor.fetchall()]
    finally:
        conn.close()


# TODO 4：實作 GET /sensors/{sensor_id}/logs?limit=N 路由
# 需求：
#   - sensor_id 是路徑參數；limit 是查詢參數，預設 10，範圍 1~100
#   - 感測器不存在 -> 404，detail 為 "Sensor not found"
#   - 感測器存在但沒有紀錄 -> 200，回傳空 list []
#   - limit 超出範圍 -> 422（FastAPI 自動處理）
# 提示：
#   - 需要匯入的 Query 已在檔案上方 import
#   - 查詢參數寫法：limit: int = Query(default=10, ge=1, le=100)
#   - 先用 sensor_exists 檢查，再呼叫 TODO 3 的函式
#   - 路由函式請自行命名，例如 list_sensor_logs
@app.get("/sensors/{sensor_id}/logs")
def list_sensor_logs(
    sensor_id: int, limit: int = Query(default=10, ge=1, le=100)
) -> list[dict]:
    """查詢某台感測器最新的 limit 筆紀錄；感測器不存在時回 404。"""
    # sensor_exists 回傳 True/False，不存在時才回 404
    if not sensor_exists(sensor_id):
        raise HTTPException(status_code=404, detail="Sensor not found")
    return get_logs_by_sensor(sensor_id, limit)
