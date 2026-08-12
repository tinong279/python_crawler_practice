from exceptions import SensorConnectionError
from logger_config import logger
from type_aliases import SensoeData


class SensorReader:
    def __init__(self, sensor_name: str, temperature: float, humidity: float) -> None:
        self.sensor_name = sensor_name
        self.temperature = temperature
        self.humidity = humidity

    def read(self) -> SensoeData:
        logger.info(f"開始讀取感測器資料:{self.sensor_name}")

        if self.sensor_name == "故障感測器":
            raise SensorConnectionError("感測器讀取失敗")

        return {
            "sensor_name": self.sensor_name,
            "temperature": self.temperature,
            "humidity": self.humidity,
        }
