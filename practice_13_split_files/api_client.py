from exceptions import InvalidSensorDataError, ApiRequestError
from type_aliases import SensorData


class ApiClient:
    def __init__(self, base_url: str) -> None:
        self.base_url = base_url

    def send(self, data: SensorData) -> bool:
        required_keys = ["sensor_name", "temperature", "humidity"]

        if not data:
            raise InvalidSensorDataError("沒有資料，API傳送失敗")

        for key in required_keys:
            if key not in data:
                raise InvalidSensorDataError(f"缺少欄位:{key}，API傳送失敗")

        temperature = data["temperature"]
        humidity = data["humidity"]

        if not isinstance(temperature, (int, float)):
            raise InvalidSensorDataError("溫度格式錯誤，API傳送失敗")

        if not isinstance(humidity, (int, float)):
            raise InvalidSensorDataError("濕度格式錯誤，API傳送失敗")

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
        print(f"送出的資料:{data}")
        print("API 傳送成功")
        return True
