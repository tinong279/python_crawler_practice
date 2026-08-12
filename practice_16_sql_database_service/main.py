from pathlib import Path

from api_client import ApiClient
from database_service import DatabaseService
from monitor_service import MonitorService
from sensor_reader import SensorReader

DB_FILE_PATH = Path(__file__).resolve().parent / "sensor_data.db"

reader_a = SensorReader("倉庫溫溼度感測器", 28.3, 60)
reader_b = SensorReader("故障感測器", 0, 0)
reader_c = SensorReader("機房溫溼度感測器", 28.3, 110)
reader_d = SensorReader("戶外溫溼度感測器", 32.5, 70)
reader_e = SensorReader("API失敗感測器", 28.3, 55)

readers = [reader_a, reader_b, reader_c, reader_d, reader_e]

api_client = ApiClient("https://example.com/api/sensor")
database = DatabaseService(DB_FILE_PATH)

monitor = MonitorService(readers, api_client, database)

monitor.run()

database.show_all()

database.find_by_sensor_name("倉庫溫溼度感測器")

database.show_high_temperature_records(30)

database.show_latest_records(3)

database.close()
