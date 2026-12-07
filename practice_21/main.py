"""
practice_21_fastapi_health（練習版，不含答案）

Week 16 目標：
- 建立 FastAPI 專案
- 完成 GET /health
- 讓 FastAPI 可以成功啟動（驗收成果）

專案結構：
    practice_21_fastapi_health/
    ├── main.py
    └── requirements.txt

環境建立步驟（Windows，在專案資料夾內開終端機）：
    1. python -m venv .venv
    2. .venv\\Scripts\\activate
    3. pip install -r requirements.txt

啟動方式：
    uvicorn main:app --reload
    （main 是檔名 main.py，app 是下面你要建立的變數名稱，
      --reload 代表存檔後自動重新載入，開發時很方便）

驗證方式：
    瀏覽器開啟 http://127.0.0.1:8000/health
    瀏覽器開啟 http://127.0.0.1:8000/docs
"""

# TODO 1：從 fastapi 匯入 FastAPI 類別
# 提示：from fastapi import ...
from fastapi import FastAPI

# TODO 2：（進階，TODO 5 會用到）從 datetime 匯入 datetime 與 timezone
from datetime import datetime, timezone

# TODO 3：建立 FastAPI 應用程式物件，變數名稱「必須」叫 app
# 提示：app = FastAPI(...)
#       可以用 title="Sensor Monitor API" 替它取一個名字，
#       這個名字會顯示在 /docs 頁面上
app = FastAPI(title="Sensor Monitor API")


# TODO 4：實作 GET /
# 需求：回傳 {"message": "Sensor Monitor API is running"}
# 提示：
#   - 用裝飾器 @app.get("路徑") 綁定「方法 + 路徑」
#   - 裝飾器下面接一個一般的 Python 函式
#   - 函式回傳 dict，FastAPI 會自動轉成 JSON
#   - 補上回傳型別標註（-> dict），延續 Week 5 的 Type Hinting 習慣
@app.get("/")
def read_root() -> dict:
    """首頁，用來確認服務有啟動"""
    return {"message": "Sensor Monitor API is running"}


# TODO 5：實作 GET /health
# 需求：回傳一個 dict，至少包含三個 key：
#   "status"  ：固定是 "ok"
#   "service" ：固定是 "sensor-monitor"
#   "time"    ：目前的 UTC 時間，ISO 格式字串
# 提示：datetime.now(timezone.utc).isoformat() 可以產生 UTC 的 ISO 格式時間
# 設計思考：/health 的用途是確認「服務本身還活著」，
#           所以這個函式裡「不需要」查詢資料庫（對應 practice_15 第 9 題）
@app.get("/health")
def health_check() -> dict:
    """服務存活檢查"""
    return {
        "status": "ok",
        "service": "sensor-monitor",
        "time": datetime.now(timezone.utc).isoformat(),
    }
