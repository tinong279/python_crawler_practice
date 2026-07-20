class SensorReader:
    def __init__(self, sensor_name: str, temperature: float, humidity: float) -> None:
        self.sensor_name = sensor_name
        self.temperature = temperature
        self.humidity = humidity

    def read(self) -> dict:
        if self.sensor_name == "故障感測器":
            raise ValueError("感測器讀取失敗")

        return {
            "sensor_name": self.sensor_name,
            "temperature": self.temperature,
            "humidity": self.humidity,
        }


class ApiClient:
    def __init__(self, base_url: str) -> None:
        self.base_url = base_url

    def send(self, data: dict) -> bool:
        required_keys = ["sensor_name", "temperature", "humidity"]

        if not data:
            print("沒有資料，API傳送失敗")
            return False

        for key in required_keys:
            if key not in data:
                print(f"缺少欄位:{key}，API傳送失敗")
                return False

        if not isinstance(data["temperature"], (int, float)):
            print("溫度格式錯誤，API傳送失敗")
            return False

        if not isinstance(data["humidity"], (int, float)):
            print("濕度格式錯誤，API傳送失敗")
            return False

        if data["temperature"] <= 0:
            print("溫度異常，API 傳送失敗")
            return False

        if data["temperature"] >= 40:
            print("溫度過高，API 傳送失敗")
            return False

        if data["humidity"] <= 0:
            print("濕度異常，API 傳送失敗")
            return False

        if data["humidity"] >= 100:
            print("濕度超出合理範圍，API 傳送失敗")
            return False

        print(f"準備送資料到:{self.base_url}")
        print(f"送出的資料:{data}")
        print("傳送成功")
        return True


class DatabaseService:
    def __init__(self) -> None:
        self.records: list[dict] = []

    def save(self, data: dict) -> None:
        self.records.append(data)
        print("資料已存入資料庫")

    def show_all(self) -> None:
        print("目前資料庫內容")

        for record in self.records:
            print(record)


class MonitorService:
    def __init__(
        self,
        readers: list[SensorReader],
        api_client: ApiClient,
        database: DatabaseService,
    ) -> None:
        self.readers = readers
        self.api_client = api_client
        self.database = database

    def run(self) -> None:
        for reader in self.readers:
            try:
                sensor_data = reader.read()

                send_success = self.api_client.send(sensor_data)

                if send_success:
                    self.database.save(sensor_data)
                else:
                    print("API 傳送失敗，不儲存資料")
            except ValueError as error:
                print(f"讀取錯誤:{error}")

            except Exception as error:
                print(f"未知錯誤:{error}")

            print("_" * 30)


reader_a = SensorReader("倉庫溫溼度感測器", 28.3, 60)
reader_b = SensorReader("故障感測器", 0, 0)
reader_c = SensorReader("機房溫溼度感測器", 28.3, 55)
reader_d = SensorReader("戶外溫溼度感測器", 45.8, 70)

readers = [reader_a, reader_b, reader_c, reader_d]

api_client = ApiClient("https://example.com/api/sensor")
database = DatabaseService()

monitor = MonitorService(readers, api_client, database)

monitor.run()

database.show_all()
