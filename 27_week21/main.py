"""
Week 21：FastAPI 條件查詢與刪除感測器（練習版，不含答案）

Week 21 目標：
- 完成 GET /sensors?location=...&is_active=...（選填條件的查詢）
- 完成 DELETE /sensors/{sensor_id}（刪除，成功回 204）
- 驗收成果：可以依條件篩選感測器、刪除沒有紀錄的感測器，
  找不到回 404，仍有紀錄回 409

新觀念：
    1. 選填的查詢參數：location: str | None = None
    2. 動態組 WHERE：條件寫成白名單字串，值一律用 ? 傳入
    3. DELETE 成功回 204 No Content（沒有回應內容）
    4. 409 Conflict：請求本身沒錯，但和目前資料狀態衝突
       （感測器仍有紀錄，不能直接刪）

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

app = FastAPI(title="Sensor Monitor API", version="0.6.0")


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
# Week 20 新增內容
# ===============================================================


# ---------------------------------------------------------------
# TODO 1 解答：新增感測器的 Request Body 模型
# ---------------------------------------------------------------
class SensorCreate(BaseModel):
    """新增感測器時，前端送來的 JSON 格式。"""

    # 名稱、地點、類型都必填，且不能是空字串
    sensor_name: str = Field(min_length=1)
    location: str = Field(min_length=1)
    sensor_type: str = Field(min_length=1)
    # 啟用狀態只能是 0 或 1，沒給就預設 1（啟用）
    is_active: int = Field(default=1, ge=0, le=1)


# ---------------------------------------------------------------
# TODO 2 解答：寫入一台感測器
# ---------------------------------------------------------------
def insert_sensor(sensor: SensorCreate) -> dict:
    """新增一台感測器到 sensors，並回傳剛新增的那一筆。"""
    conn = get_connection()
    try:
        cursor = conn.execute(
            "INSERT INTO sensors (sensor_name, location, sensor_type, is_active) "
            "VALUES (?, ?, ?, ?)",
            (sensor.sensor_name, sensor.location, sensor.sensor_type, sensor.is_active),
        )
        conn.commit()
        row = conn.execute(
            "SELECT id, sensor_name, location, sensor_type, is_active "
            "FROM sensors WHERE id = ?",
            (cursor.lastrowid,),
        ).fetchone()
        return dict(row)
    finally:
        conn.close()


# ---------------------------------------------------------------
# TODO 3 解答：POST /sensors
# ---------------------------------------------------------------
@app.post("/sensors", status_code=201)
def create_sensor(sensor: SensorCreate) -> dict:
    """新增一台感測器；格式錯誤時 FastAPI 自動回 422。"""
    return insert_sensor(sensor)


# ---------------------------------------------------------------
# TODO 4 解答：部分更新的 Request Body 模型
# ---------------------------------------------------------------
class SensorUpdate(BaseModel):
    """部分更新感測器；所有欄位都是選填，有送才更新。

    型別刻意寫成 str / int（不加 | None），預設值才是 None：
    - 沒送：欄位沒被設定，exclude_unset=True 取不到它，不會更新
    - 明確送 null：驗證失敗回 422（資料表欄位是 NOT NULL，不能被改成空值）
    """

    sensor_name: str = Field(default=None, min_length=1)
    location: str = Field(default=None, min_length=1)
    sensor_type: str = Field(default=None, min_length=1)
    is_active: int = Field(default=None, ge=0, le=1)


# ---------------------------------------------------------------
# TODO 5 解答：更新資料庫
# ---------------------------------------------------------------
def update_sensor(sensor_id: int, changes: dict) -> dict:
    """依 changes 的欄位更新感測器，並回傳更新後的整筆資料。

    changes 的 key 來自 SensorUpdate 模型的欄位（程式碼白名單），
    不是使用者任意輸入，所以可以安全組進 SQL；值一律用 ? 傳入。
    """
    # 例如 {"location": "倉庫", "is_active": 0} -> "location = ?, is_active = ?"
    set_clause = ", ".join(f"{column} = ?" for column in changes)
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


# ---------------------------------------------------------------
# TODO 6 解答：PATCH /sensors/{sensor_id}
# ---------------------------------------------------------------
@app.patch("/sensors/{sensor_id}")
def patch_sensor(sensor_id: int, body: SensorUpdate) -> dict:
    """部分更新感測器：找不到回 404，沒有任何欄位回 400。"""
    # 先確認資源存在（404 優先於 400）
    if not sensor_exists(sensor_id):
        raise HTTPException(status_code=404, detail="Sensor not found")

    # exclude_unset=True：只取使用者「真的有送」的欄位
    # 這樣 {"is_active": 0} 不會被誤判成沒送，也不會把沒送的欄位改成 None
    changes = body.model_dump(exclude_unset=True)
    if not changes:
        raise HTTPException(status_code=400, detail="No fields to update")

    return update_sensor(sensor_id, changes)


# ===============================================================
# Week 21 新增內容（請完成以下 5 個 TODO）
# ===============================================================
# 注意：Week 20 的 GET /sensors 已經移到 TODO 2，請在那裡重寫


# ---------------------------------------------------------------
# TODO 1：依條件查詢感測器
# ---------------------------------------------------------------
# 需求：
#   - 實作 search_sensors(location, is_active) -> list[dict]
#   - location 有給（不是 None）才加「location = ?」條件
#   - is_active 有給（不是 None）才加「is_active = ?」條件
#   - 兩個條件都有時用 AND 連接；都沒給就查全部
#   - 結果依 id 由小到大排序
# 提示：
#   - 想法和 Week 20 的 update_sensor 一樣：
#       conditions 放條件字串，params 放對應的值
#       條件字串寫死在程式碼，使用者的值一律用 ? 傳入
#   - " AND ".join(conditions) 可以把條件接起來
#   - 沒有任何條件時，WHERE 整段要是空字串，不能留下單獨的 WHERE
#   - 注意 is_active 是 0 的時候也是「有給」，要用 is not None 判斷，
#     不能寫 if is_active:（0 會被當成 False）
#   - 組 SQL 的字串片段之間要留空格
def search_sensors(location: str | None, is_active: int | None) -> list[dict]:
    """依選填條件查詢感測器；沒給的條件就不篩選，依 id 由小到大排序。"""
    # 第 1 步：準備兩個空 list，一個放條件字串，一個放對應的值
    conditions: list[str] = []
    params: list = []

    # 第 2 步：location 有給才加條件
    if location is not None:
        conditions.append("location = ?")
        params.append(location)
    # 第 3 步：is_active 有給才加條件（0 也算有給，所以不能寫 if is_active:）
    if is_active is not None:
        conditions.append("is_active = ?")
        params.append(is_active)

    # 第 4 步：組出 WHERE；沒有任何條件時保持空字串
    where_clause = ""
    if conditions:
        where_clause = "WHERE " + " AND ".join(conditions)

    # 第 5 步：連線、執行、轉 dict
    conn = get_connection()
    try:
        cursor = conn.execute(
            "SELECT id, sensor_name, location, sensor_type, is_active "
            f"FROM sensors {where_clause} ORDER BY id",
            params,
        )
        return [dict(row) for row in cursor.fetchall()]
    finally:
        conn.close()


# ---------------------------------------------------------------
# TODO 2：GET /sensors（支援選填的查詢參數）
# ---------------------------------------------------------------
# 需求：
#   - 路徑 /sensors，查詢參數 location（選填字串）、is_active（選填整數，只能 0 或 1）
#   - 呼叫 TODO 1 的 search_sensors，直接回傳結果
#   - 篩選後沒有資料：回 200 和空 list，不是 404
#   - is_active 傳 5：FastAPI 自動回 422
# 提示：
#   - 選填的查詢參數：location: str | None = None
#   - 範圍限制沿用 Week 19：Query(default=None, ge=0, le=1)
#   - 這題是「查詢」不是「找某一筆」，所以不用 sensor_exists，也不用 404
@app.get("/sensors")
def list_sensors(
    location: str | None = None,
    is_active: int | None = Query(default=None, ge=0, le=1),
) -> list[dict]:
    """查詢感測器；可用 location、is_active 篩選，兩者都不給就是全部。"""
    # 篩選後沒有資料是 200 加 []，不需要 404
    return search_sensors(location, is_active)


# ---------------------------------------------------------------
# TODO 3：計算某台感測器的紀錄筆數
# ---------------------------------------------------------------
# 需求：
#   - 實作 count_sensor_logs(sensor_id: int) -> int
#   - 回傳 sensor_logs 裡 sensor_id 等於傳入值的筆數
# 提示：
#   - SQL：SELECT COUNT(*) FROM sensor_logs WHERE sensor_id = ?
#   - COUNT(*) 一定會回傳一列（沒有資料時值是 0），
#     所以 cursor.fetchone()[0] 就是筆數，不會是 None
#   - 參數 (sensor_id,) 要有逗號；一樣用 try ... finally 關閉連線
def count_sensor_logs(sensor_id: int) -> int:
    """回傳 sensor_logs 裡屬於這台感測器的紀錄筆數。"""
    conn = get_connection()
    try:
        cursor = conn.execute(
            "SELECT COUNT(*) FROM sensor_logs WHERE sensor_id= ?",
            (sensor_id,),
        )
        return cursor.fetchone()[0]
    finally:
        conn.close()


# ---------------------------------------------------------------
# TODO 4：刪除一台感測器
# ---------------------------------------------------------------
# 需求：
#   - 實作 delete_sensor_by_id(sensor_id: int) -> None
#   - 從 sensors 刪除指定 id 的資料，不需要回傳內容
# 提示：
#   - SQL：DELETE FROM sensors WHERE id = ?
#   - 刪除也是寫入類操作，一定要 conn.commit()
#   - 沒有 SELECT 回查，因為資料已經不存在了
def delete_sensor_by_id(sensor_id: int) -> None:
    """從 sensors 刪除指定 id 的感測器。"""
    conn = get_connection()
    try:
        # DELETE FROM 資料表 WHERE 條件；值一律用 ? 傳入
        conn.execute("DELETE FROM sensors WHERE id= ?", (sensor_id,))
        # 寫入類操作（INSERT、UPDATE、DELETE）都要 commit，否則不會保存
        conn.commit()
    finally:
        conn.close()


# ---------------------------------------------------------------
# TODO 5：DELETE /sensors/{sensor_id}
# ---------------------------------------------------------------
# 需求：
#   - 感測器不存在 -> 404，detail 為 "Sensor not found"
#   - 感測器還有紀錄 -> 409，detail 為 "Sensor has logs, cannot delete"
#   - 其他 -> 204（成功，沒有回應內容）
# 提示：
#   - 裝飾器：@app.delete("/sensors/{sensor_id}", status_code=204)
#   - 回傳型別寫 -> None，函式最後不要 return 任何東西
#   - 順序：先 404，再 409，最後才刪除
#   - 紀錄筆數 > 0 就代表還有紀錄（用 TODO 3 的函式）
#   - 409 Conflict：請求格式沒錯，但和目前資料狀態衝突，所以不是 400 也不是 422
@app.delete("/sensors/{sensor_id}", status_code=204)
def remove_sensor(sensor_id: int) -> None:
    """刪除感測器：找不到回 404，仍有紀錄回 409，成功回 204（無內容）。"""
    # 第 1 步：感測器不存在 -> 404
    if not sensor_exists(sensor_id):
        raise HTTPException(status_code=404, detail="Sensor not found")

    # 第 2 步：仍有紀錄（筆數大於 0）-> 409
    if count_sensor_logs(sensor_id) > 0:
        raise HTTPException(status_code=409, detail="Sensor has logs, connot delete")

    # 第 3 步：刪除；204 沒有回應內容，不要 return
    delete_sensor_by_id(sensor_id)
