"""
Week 20：FastAPI 新增與部分更新感測器（練習版，不含答案）

Week 20 目標：
- 完成 POST /sensors（新增感測器，回 201）
- 完成 PATCH /sensors/{sensor_id}（部分更新，只改有送來的欄位）
- 驗收成果：可以新增感測器、只改其中幾個欄位，錯誤時回正確的狀態碼

新觀念：
    1. PATCH 與 PUT 的差別：PATCH 只更新「有送來」的欄位
    2. model_dump(exclude_unset=True)：取出使用者「真的有送」的欄位
    3. 動態組 UPDATE 語句：欄位名稱來自程式碼白名單，值一律用 ? 傳入
    4. 400（沒有任何要更新的欄位）與 404（找不到）與 422（格式錯誤）的分別

啟動方式：
    python init_db.py
    uvicorn main:app --reload --port 8001
"""

import sqlite3
from datetime import datetime, timezone
from pathlib import Path

from fastapi import FastAPI, HTTPException, Query
from pydantic import BaseModel, Field

# 資料庫檔案路徑（由 init_db.py 產生）
DB_PATH = Path(__file__).parent / "sensor_monitor.db"

app = FastAPI(title="Sensor Monitor API", version="0.5.0")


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


# ---------------------------------------------------------------
# Week 19 已完成：查詢單一感測器
# ---------------------------------------------------------------
def get_sensor_by_id(sensor_id: int) -> dict | None:
    """依 id 查詢單一感測器；找不到時回傳 None。"""
    conn = get_connection()
    try:
        cursor = conn.execute(
            "SELECT id, sensor_name, location, sensor_type, is_active "
            "FROM sensors WHERE id = ?",
            (sensor_id,),
        )
        row = cursor.fetchone()
        # 找不到時 fetchone() 是 None，不能直接 dict(None)，要先判斷
        if row is None:
            return None
        return dict(row)
    finally:
        conn.close()


# ---------------------------------------------------------------
# Week 19 已完成：GET /sensors/{sensor_id}
# ---------------------------------------------------------------
@app.get("/sensors/{sensor_id}")
def get_sensor(sensor_id: int) -> dict:
    """查詢單一感測器；找不到時回 404。"""
    sensor = get_sensor_by_id(sensor_id)
    if sensor is None:
        raise HTTPException(status_code=404, detail="Sensor not found")
    return sensor


# ---------------------------------------------------------------
# Week 19 已完成：查詢某台感測器的最新 N 筆紀錄
# ---------------------------------------------------------------
def get_logs_by_sensor(sensor_id: int, limit: int) -> list[dict]:
    """查詢某台感測器的紀錄，依時間由新到舊，最多 limit 筆。"""
    conn = get_connection()
    try:
        cursor = conn.execute(
            "SELECT id, sensor_id, temperature, humidity, recorded_at "
            "FROM sensor_logs WHERE sensor_id = ? "
            "ORDER BY recorded_at DESC LIMIT ?",
            (sensor_id, limit),
        )
        return [dict(row) for row in cursor.fetchall()]
    finally:
        conn.close()


# ---------------------------------------------------------------
# Week 19 已完成：GET /sensors/{sensor_id}/logs?limit=N
# ---------------------------------------------------------------
@app.get("/sensors/{sensor_id}/logs")
def list_sensor_logs(
    sensor_id: int,
    limit: int = Query(default=10, ge=1, le=100),
) -> list[dict]:
    """查詢某台感測器最新的 limit 筆紀錄；感測器不存在時回 404。"""
    # 感測器不存在是 404；存在但沒有紀錄則回傳空 list（200）
    if not sensor_exists(sensor_id):
        raise HTTPException(status_code=404, detail="Sensor not found")
    return get_logs_by_sensor(sensor_id, limit)


# ===============================================================
# Week 20 新增內容：共 6 個 TODO，分成兩部分
#   第一部分（TODO 1~3）：POST /sensors，和 Week 18 同類型，當作默寫練習
#   第二部分（TODO 4~6）：PATCH /sensors/{sensor_id}，這週的新觀念
# ===============================================================


# TODO 1：定義新增感測器的 Request Body 模型 SensorCreate
# 需求：
#   - sensor_name、location、sensor_type：字串，必填，不可以是空字串
#   - is_active：整數，只能是 0 或 1，沒給時預設 1
# 提示：
#   - 繼承 BaseModel；限制用 Field(...)（min_length、ge、le）
class SensorCreate(BaseModel):
    """新增感測器時，前端送來的 JSON 格式。"""

    # 名稱、地點、類型都必填，且不能是空字串（沒寫 default 就是必填）
    sensor_name: str = Field(min_length=1)
    location: str = Field(min_length=1)
    sensor_type: str = Field(min_length=1)
    # 啟用狀態只能是 0 或 1，沒給就預設 1（啟用）
    is_active: int = Field(default=1, ge=0, le=1)


# TODO 2：實作 insert_sensor(sensor: SensorCreate) -> dict
# 需求：
#   - 把一台感測器寫入 sensors 表，回傳「剛新增的那一筆」（五個欄位的 dict）
#   - 值一律用 ? 傳入，寫入後要 commit
def insert_sensor(sensor: SensorCreate) -> dict:
    """新增一台感測器到 sensors，並回傳剛新增的那一筆。"""
    conn = get_connection()
    try:
        # 四個 ? 對應四個值，順序要和欄位順序一致；值一律用 ? 傳入，避免 SQL Injection
        cursor = conn.execute(
            "INSERT INTO sensors (sensor_name,location, sensor_type,is_active) "
            "VALUES(?,?,?,?)",
            (sensor.sensor_name, sensor.location, sensor.sensor_type, sensor.is_active),
        )
        # 寫入一定要 commit，否則關閉連線後資料不會保存
        conn.commit()
        # lastrowid 是剛新增那一筆的 id，用它把整筆資料查回來
        row = conn.execute(
            "SELECT id, sensor_name, location, sensor_type, is_active "
            "FROM sensors WHERE id = ?",
            (cursor.lastrowid,),
        ).fetchone()
        return dict(row)
    finally:
        # 不論成功或失敗都關閉連線
        conn.close()


# TODO 3：實作 POST /sensors 路由
# 需求：
#   - 新增成功回 201，內容是剛新增的那一筆
#   - 格式錯誤（缺欄位、空字串、is_active 不是 0/1）由 FastAPI 自動回 422
@app.post("/sensors", status_code=201)
def create_sensor(sensor: SensorCreate) -> dict:
    """新增一台感測器，成功回201"""
    return insert_sensor(sensor)


# TODO 4：定義部分更新的 Request Body 模型 SensorUpdate
# 需求：
#   - 四個欄位（sensor_name、location、sensor_type、is_active）都是「選填」
#   - 限制與 SensorCreate 相同（不可空字串、is_active 只能 0 或 1）
#   - 沒送的欄位，預設值是 None
# 思考：為什麼 PATCH 的模型每個欄位都要允許 None？
class SensorUpdate(BaseModel):
    """部分更新感測器；所有欄位選填，沒送的欄位預設為 None（代表不更新）。"""

    sensor_name: str = Field(default=None, min_length=1)
    location: str = Field(default=None, min_length=1)
    sensor_type: str = Field(default=None, min_length=1)
    is_active: int = Field(default=None, ge=0, le=1)


# TODO 5：實作 update_sensor(sensor_id: int, changes: dict) -> dict
# 需求：
#   - changes 是「只包含要更新的欄位」的 dict，例如 {"location": "倉庫"}
#   - 只更新 changes 裡有的欄位，更新後回傳整筆感測器資料（dict）
# 提示：
#   - SQL 的 SET 部分要依 changes 動態組出來，例如
#     {"location": "倉庫", "is_active": 0} -> "location = ?, is_active = ?"
#   - 可用 ", ".join(...) 組字串；欄位「名稱」可以組進字串，
#     欄位「值」一律用 ? 傳入，不可以用字串相加
#   - 為什麼欄位名稱可以組進字串？因為它來自 SensorUpdate 模型，不是使用者任意輸入


def update_sensor(sensor_id: int, changes: dict) -> dict:
    """依 changes 的欄位更新感測器，並回傳更新後的整筆資料。"""
    set_clause = ",".join(f"{column}=?" for column in changes)
    values = list(changes.values()) + [sensor_id]
    conn = get_connection()

    try:
        conn.execute(f"UPDATE sensors SET {set_clause} WHERE id = ?", values)
        conn.commit()
        row = conn.execute(
            "SELECT id, sensor_name, location, sensor_type, is_active "
            "FROM sensors WHERE id = ?",
            (sensor_id,),
        ).fetchone()
        return dict(row)
    finally:
        conn.close()


# TODO 6：實作 PATCH /sensors/{sensor_id} 路由
# 需求：
#   - 感測器不存在 -> 404，detail 為 "Sensor not found"
#   - 使用者沒送任何欄位（Body 是 {}）-> 400，detail 為 "No fields to update"
#   - 其他 -> 200，回傳更新後的整筆資料
# 提示：
#   - 取得「使用者真的有送」的欄位：body.model_dump(exclude_unset=True)
#   - 先檢查 404，再檢查 400（順序有意義，驗收表會測）
@app.patch("/sensors/{sensor_id}")
def patch_sensor(sensor_id: int, body: SensorUpdate) -> dict:
    if not sensor_exists(sensor_id):
        raise HTTPException(status_code=404, detail="Sensor not found")
    changes = body.model_dump(exclude_unset=True)

    if not changes:
        raise HTTPException(status_code=400, detail="No fields to update")
    return update_sensor(sensor_id, changes)
