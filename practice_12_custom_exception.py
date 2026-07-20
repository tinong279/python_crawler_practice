class SensorConnectionError(Exception):
    pass


class InvalidSensorDataError(Exception):
    pass


class ApiRequestError(Exception):
    pass


SensorData = dict[str, str | float]


class SensorReader:
    def __init__(self, sensor_name: str, temperature: float, humidity: float) -> None:
        self.sensor_name = sensor_name
        self.temperature = temperature
        self.humidity = humidity

    def read(self) -> SensorData:
        if self.sensor_name == "故障感測器":
            raise SensorConnectionError("感測器讀取失敗")

        return {
            "sensor_name": self.sensor_name,
            "temperature": self.temperature,
            "humidity": self.humidity,
        }


class ApiClient:
    def __init__(self, base_url: str) -> None:
        self.base_url = base_url

    def send(self, data: SensorData) -> bool:
        required_keys = ["sensor_name", "temperature", "humidity"]

        if not data:
            raise InvalidSensorDataError("沒有資料，API傳送失敗")

        for key in required_keys:
            if key not in data:
                raise InvalidSensorDataError(f"缺少欄位:{key}，API 傳送失敗")

        temperature = data["temperature"]
        humidity = data["humidity"]

        if not isinstance(temperature, (int, float)):
            raise InvalidSensorDataError("溫度格式錯誤，API 傳送失敗")

        if not isinstance(humidity, (int, float)):
            raise InvalidSensorDataError("濕度格式錯誤，API 傳送失敗")

        if temperature <= 0:
            raise InvalidSensorDataError("溫度異常，API傳送失敗")

        if temperature >= 40:
            raise InvalidSensorDataError("溫度過高，API傳送失敗")

        if humidity <= 0:
            raise InvalidSensorDataError("濕度異常，API傳送失敗")

        if humidity >= 100:
            raise InvalidSensorDataError("濕度超出合理範圍，API傳送失敗")

        if data["sensor_name"] == "API失敗感測器":
            raise ApiRequestError("API 連線失敗")

        print(f"準備送資料到:{self.base_url}")
        print(f"送出資料到:{data}")
        print("API 傳送成功")
        return True


class DatabaseService:
    def __init__(self) -> None:
        self.records: list[SensorData] = []

    def save(self, data: SensorData) -> None:
        self.records.append(data)
        print("資料已存入資料庫")

    def show_all(self) -> None:
        print("目前資料庫內容:")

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

            except SensorConnectionError as error:
                print(f"感測器連線錯誤:{error}")

            except InvalidSensorDataError as error:
                print(f"資料驗證錯誤:{error}")

            except ApiRequestError as error:
                print(f"API 請求錯誤:{error}")

            except Exception as error:
                print(f"未知錯誤:{error}")

            print("_" * 30)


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
