from api_client import ApiClient
from database_service import DatabaseService
from monitor_service import MonitorService
from sensor_reader import SensorReader

reader_a = SensorReader("倉庫溫溼度感測器", 28.3, 60)
reader_b = SensorReader("故障感測器", 0, 0)
reader_c = SensorReader("機房溫溼度感測器", 28.3, 110)
reader_d = SensorReader("戶外溫溼度感測器", 45.8, 70)
reader_e = SensorReader("API失敗感測器", 28.3, 55)

readers = [reader_a, reader_b, reader_c, reader_d, reader_e]

api_client = ApiClient("https://example.com/api/sensor")
database = DatabaseService()

monitor = MonitorService(readers, api_client, database)

monitor.run()

database.show_all()
