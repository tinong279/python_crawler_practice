from exceptions import ApiRequesrError, InvalidSensorDataError
from logger_config import logger
from type_aliases import SensoeData


class ApiClient:
    def __init__(self, base_url: str) -> None:
        self.base_url = base_url

    def send(self, data: SensoeData) -> bool:
        required_keys = ["sensor_name", "temperature", "humidity"]

        if not data:
            raise InvalidSensorDataError("沒有資料，API傳送失敗")

        for key in required_keys:
            if key not in data:
                raise InvalidSensorDataError(f"缺少欄位:{key}，API傳送失敗")

        sensor_name = data["sensor_name"]
        temperature = data["temperature"]
        humidity = data["humidity"]

        if not isinstance(sensor_name, str):
            raise InvalidSensorDataError("感測器名稱格式錯誤")

        if not isinstance(temperature, (int, float)):
            raise InvalidSensorDataError("溫度格式錯誤")

        if not isinstance(humidity, (int, float)):
            raise InvalidSensorDataError("溼度格式錯誤")

        if temperature <= 0:
            raise InvalidSensorDataError("溫度異常")

        if temperature >= 40:
            raise InvalidSensorDataError("溼度異常")

        if humidity >= 100:
            raise InvalidSensorDataError("溼度超出合理範圍")

        if sensor_name == "API失敗感測器":
            raise ApiRequesrError("API 連線失敗")

        logger.info(f"準備送資料到:{self.base_url}")
        logger.info(f"送出的資料:{data}")
        logger.info("API傳送成功")

        return True
