class SensorReader:
    def __init__(self, sensor_name, temperature, humidity):
        self.sensor_name = sensor_name
        self.temperature = temperature
        self.humidity = humidity

    def read(self):
        return {
            "sensor_name": self.sensor_name,
            "temperature": self.temperature,
            "humidity": self.humidity,
        }


class ApiClient:
    def __init__(self, base_url):
        self.base_url = base_url

    def send(self, data):
        print(f"準備送出資料到:{self.base_url}")
        print(f"送出的資料:{data}")
        print("API傳送成功")
        return True


class DatabaseService:
    def __init__(self):
        self.records = []

    def save(self, data):
        self.records.append(data)
        print("資料已存入資料庫")

    def show_all(self):
        print("目前資料庫內容:")
        for record in self.records:
            print(record)


class MonitorService:
    def __init__(self, reader, api_client, database):
        self.reader = reader
        self.api_client = api_client
        self.database = database

    def run(self):
        sensor_data = self.reader.read()

        send_success = self.api_client.send(sensor_data)

        if send_success:
            self.database.save(sensor_data)
        else:
            print("API 傳送失敗，不儲存資料")


reader = SensorReader("溫溼度感測器", 32.5, 60)
api_client = ApiClient("https://example.com/api/sensor")
database = DatabaseService()

monitor = MonitorService(reader, api_client, database)

monitor.run()

database.show_all()
