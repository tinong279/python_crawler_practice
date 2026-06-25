class SensorReader:
    def __init__(self, sensor_name, temperature, humidity):
        self.sensor_name = sensor_name
        self.temperature = temperature
        self.humidity = humidity

    def read(self):
        return {
            "sensor_name": self.sensor_name,
            "tempreature": self.temperature,
            "humidity": self.humidity,
        }


class ApiClient:
    def __init__(self, base_url):
        self.base_url = base_url

    def send(self, data):
        print(f"準備送資料到:{self.base_url}")
        print(f"送出的資料:{data}")
        print(f"API 傳送成功")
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


reader = SensorReader("溫溼度感測器", 32.5, 60)

api_Client = ApiClient("https://example.com/api/sensor")
database = DatabaseService()

sensor_data = reader.read()

send_success = api_Client.send(sensor_data)

if send_success:
    database.save(sensor_data)

database.show_all()
