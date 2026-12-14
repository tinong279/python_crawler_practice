"""
Week 22：API 錯誤處理（練習版，不含答案）

Week 22 目標：
- API 錯誤時回傳正確的 status code
- 所有錯誤都用同一種、清楚可讀的格式回應
- 驗收成果：400 / 404 / 409 / 422 / 500 的回應格式一致

統一的錯誤格式：
    {
        "error": {
            "status": 404,
            "message": "Sensor not found",
            "details": []
        }
    }
    （422 時 details 會列出每個出錯的欄位與原因）

新觀念：
    1. @app.exception_handler(...)：攔截某一類例外，統一決定回應格式
    2. JSONResponse(status_code=..., content=...)：自己指定狀態碼與內容
    3. RequestValidationError：FastAPI 驗證失敗（422）時丟出的例外
    4. 500 不可以把程式內部的錯誤訊息回給使用者
    5. 409：新增的感測器名稱已經存在

啟動方式：
    python init_db.py
    uvicorn main:app --reload --port 8001
"""

import sqlite3
from datetime import datetime, timezone
from pathlib import Path

from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from starlette.exceptions import HTTPException as StarletteHTTPException

# 資料庫檔案路徑（由 init_db.py 產生）
DB_PATH = Path(__file__).parent / "sensor_monitor.db"

app = FastAPI(title="Sensor Monitor API", version="0.7.0")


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
# 已完成：新增感測器的 Request Body 模型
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
# 已完成：寫入一台感測器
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
# 已完成：部分更新的 Request Body 模型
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
# 已完成：更新資料庫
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
# 已完成：PATCH /sensors/{sensor_id}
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
# Week 21 新增內容
# ===============================================================


# ---------------------------------------------------------------
# 已完成：依條件查詢感測器
# ---------------------------------------------------------------
def search_sensors(location: str | None, is_active: int | None) -> list[dict]:
    """依選填條件查詢感測器；沒給的條件就不篩選，依 id 由小到大排序。"""
    # 條件字串寫死在程式碼裡（白名單），使用者的值只放進 params
    conditions: list[str] = []
    params: list = []

    if location is not None:
        conditions.append("location = ?")
        params.append(location)
    if is_active is not None:
        conditions.append("is_active = ?")
        params.append(is_active)

    # 例如 "WHERE location = ? AND is_active = ?"；沒有任何條件就是空字串
    where_clause = ""
    if conditions:
        where_clause = "WHERE " + " AND ".join(conditions)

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
# 已完成：GET /sensors（支援選填的查詢參數）
# ---------------------------------------------------------------
@app.get("/sensors")
def list_sensors(
    location: str | None = None,
    is_active: int | None = Query(default=None, ge=0, le=1),
) -> list[dict]:
    """查詢感測器；可用 location、is_active 篩選，兩者都不給就是全部。"""
    # 篩選後沒有資料是 200 + []，不是 404（這是「查詢」，不是找某一筆）
    return search_sensors(location, is_active)


# ---------------------------------------------------------------
# 已完成：計算某台感測器的紀錄筆數
# ---------------------------------------------------------------
def count_sensor_logs(sensor_id: int) -> int:
    """回傳 sensor_logs 裡屬於這台感測器的紀錄筆數。"""
    conn = get_connection()
    try:
        cursor = conn.execute(
            "SELECT COUNT(*) FROM sensor_logs WHERE sensor_id = ?",
            (sensor_id,),
        )
        # COUNT(*) 一定會回傳一列，第 0 欄就是筆數（沒有資料時是 0，不是 None）
        return cursor.fetchone()[0]
    finally:
        conn.close()


# ---------------------------------------------------------------
# 已完成：刪除一台感測器
# ---------------------------------------------------------------
def delete_sensor_by_id(sensor_id: int) -> None:
    """從 sensors 刪除指定 id 的感測器。"""
    conn = get_connection()
    try:
        conn.execute("DELETE FROM sensors WHERE id = ?", (sensor_id,))
        # 寫入類操作（INSERT / UPDATE / DELETE）都要 commit
        conn.commit()
    finally:
        conn.close()


# ---------------------------------------------------------------
# 已完成：DELETE /sensors/{sensor_id}
# ---------------------------------------------------------------
@app.delete("/sensors/{sensor_id}", status_code=204)
def remove_sensor(sensor_id: int) -> None:
    """刪除感測器：找不到回 404，仍有紀錄回 409，成功回 204（無內容）。"""
    # 先確認資源存在（404）
    if not sensor_exists(sensor_id):
        raise HTTPException(status_code=404, detail="Sensor not found")

    # 仍有紀錄就不能刪，否則 sensor_logs 會留下找不到主人的資料
    if count_sensor_logs(sensor_id) > 0:
        raise HTTPException(status_code=409, detail="Sensor has logs, cannot delete")

    delete_sensor_by_id(sensor_id)
    # 204 不能有回應內容，所以不 return 任何東西


# ===============================================================
# Week 22 新增內容（請完成以下 6 個 TODO）
# ===============================================================


# 測試 500 用的路由（這裡直接提供）：故意讓程式出錯
@app.get("/debug/crash")
def debug_crash() -> dict:
    """故意除以零，用來確認 500 的回應格式。"""
    return {"result": 1 / 0}


# ---------------------------------------------------------------
# TODO 1：組出統一的錯誤格式
# ---------------------------------------------------------------
# 需求：
#   - 實作 build_error(status, message, details=None) -> dict
#   - 回傳的 dict 長這樣：
#       {"error": {"status": 404, "message": "Sensor not found", "details": []}}
#   - details 沒給（None）時，要放空 list []，不可以放 None
# 提示：
#   - 這題不碰資料庫，只是組一個 dict 再 return
#   - 「是 None 就改用 []」可以寫：details or []
#     （和 Week 18 的 log.recorded_at or 預設值 是同一招）
def build_error(status: int, message: str, details: list | None = None) -> dict:
    """回傳統一的錯誤格式；details 沒給時用空 list。"""
    return {
        "error": {
            "status": status,
            "message": message,
            # details 是 None 時改用空 list，讓格式永遠一致
            "details": details or [],
        }
    }


# ---------------------------------------------------------------
# TODO 2：攔截 HTTPException（400 / 404 / 409 ...）
# ---------------------------------------------------------------
# 需求：
#   - 程式裡任何 raise HTTPException(status_code=404, detail="Sensor not found")
#     回應都要變成統一格式，狀態碼維持原本的（404 還是 404）
#   - 路徑不存在（例如 /abc）的 404 也要是統一格式
# 提示：
#   - 裝飾器：@app.exception_handler(StarletteHTTPException)
#   - 函式固定收兩個參數：request: Request, exc: StarletteHTTPException
#   - exc.status_code 是狀態碼，exc.detail 是 raise 時寫的訊息
#   - 回傳：JSONResponse(status_code=..., content=...)
#     content 用 TODO 1 的 build_error 組出來
#   - 請把下面這一行的 ... 換成你的程式，並在 def 上面加上裝飾器
@app.exception_handler(StarletteHTTPException)
def handle_http_exception(
    request: Request, exc: StarletteHTTPException
) -> JSONResponse:
    """把 raise HTTPException(...) 轉成統一的錯誤格式。"""
    return JSONResponse(
        # 狀態碼沿用 raise 時給的 status_code
        status_code=exc.status_code,
        # 內容用 TODO 1 的函式組出來
        content=build_error(exc.status_code, str(exc.detail)),
    )


# ---------------------------------------------------------------
# TODO 3：攔截驗證錯誤（422）
# ---------------------------------------------------------------
# 需求：
#   - FastAPI 自動產生的 422 也要變成統一格式
#   - status 是 422，message 是 "Validation failed"
#   - details 是 list，每個出錯的欄位一筆：
#       {"field": "is_active", "message": "Input should be less than or equal to 1"}
# 提示：
#   - 裝飾器：@app.exception_handler(RequestValidationError)
#   - exc.errors() 會回傳 list，每個元素是 dict，例如：
#       {"loc": ("query", "is_active"), "msg": "Input should be ...", ...}
#   - 欄位名稱是 loc 的最後一個：str(err["loc"][-1])
#   - 原因是 err["msg"]
#   - 做法：先準備空 list，用 for 迴圈 append，最後交給 build_error
@app.exception_handler(RequestValidationError)
def handle_validation_error(
    request: Request, exc: RequestValidationError
) -> JSONResponse:
    """把 FastAPI 的驗證錯誤整理成「欄位 + 原因」的清單。"""
    # 第 1 步：準備空 list
    details = []

    for err in exc.errors():
        details.append(
            {
                # loc 例如 ("query", "is_active")，最後一個就是欄位名稱
                "field": str(err["loc"][-1]),
                "message": err["msg"],
            }
        )
    # 第 3 步：狀態碼與訊息都是固定的
    return JSONResponse(
        status_code=422, content=build_error(422, "Validation failed", details)
    )


# ---------------------------------------------------------------
# TODO 4：攔截其他沒處理到的例外（500）
# ---------------------------------------------------------------
# 需求：
#   - 程式出錯（例如 /debug/crash 的除以零）時回 500，一樣是統一格式
#   - message 固定是 "Internal server error"
#   - 不可以把 exc 的內容（例如 "division by zero"）回給使用者
# 提示：
#   - 裝飾器：@app.exception_handler(Exception)
#   - 結構和 TODO 2 一樣，只是狀態碼與訊息是固定的
#   - 真正的錯誤原因仍然會出現在 uvicorn 的視窗，給開發者看
@app.exception_handler(Exception)
def handle_unexpected_error(request: Request, exc: Exception) -> JSONResponse:
    return JSONResponse(
        status_code=500,
        # 訊息是固定文字，不使用 exc 的內容
        content=build_error(500, "Internal server error"),
    )


# ---------------------------------------------------------------
# TODO 5：檢查感測器名稱是否已存在
# ---------------------------------------------------------------
# 需求：
#   - 實作 sensor_name_exists(sensor_name: str) -> bool
#   - sensors 表裡有這個名稱回 True，沒有回 False
# 提示：
#   - 幾乎和 sensor_exists 一樣，只是比對的欄位從 id 換成 sensor_name
def sensor_name_exists(sensor_name: str) -> bool:
    """回傳 sensors 表裡是否有這個 id。"""
    conn = get_connection()
    try:
        # 和 sensor_exists 相同，只是比對的欄位從 id 換成 sensor_name
        cursor = conn.execute(
            "SELECT 1 FROM sensors WHERE sensor_name = ?", (sensor_name,)
        )
        # 有找到任何一列就代表名稱已存在
        return cursor.fetchone() is not None
    finally:
        conn.close()


# ---------------------------------------------------------------
# TODO 6：POST /sensors（名稱重複回 409）
# ---------------------------------------------------------------
# 需求：
#   - Week 20 的 POST /sensors 已經移到這裡，請重寫
#   - 名稱已存在 -> 409，detail 為 "Sensor name already exists"
#   - 其他 -> 201，回傳新增的那一筆（呼叫 insert_sensor）
# 提示：
#   - 要檢查的名稱是 sensor.sensor_name
#   - 這題要自己加上裝飾器與參數
@app.post("/sensors", status_code=201)
def create_sensor(sensor: SensorCreate) -> dict:
    """新增一台感測器，成功回 201。"""
    if sensor_name_exists(sensor.sensor_name):
        raise HTTPException(status_code=409, detail="Sensor name already exists")
    return insert_sensor(sensor)


# ---------------------------------------------------------------
# Week 26：在 feature/latest-log 分支開發的新功能
# ---------------------------------------------------------------
@app.get("/sensors/{sensor_id}/latest")
def get_latest_log(sensor_id: int) -> dict:
    """查詢某台感測器最新一筆紀錄；感測器不存在或沒有紀錄時回 404。"""
    # 先確認感測器存在
    if not sensor_exists(sensor_id):
        raise HTTPException(status_code=404, detail="Sensor not found")

    # 沿用 Week 19 的函式，只取最新 1 筆
    logs = get_logs_by_sensor(sensor_id, 1)
    if not logs:
        raise HTTPException(status_code=404, detail="This sensor has no logs yet")
    return logs[0]
