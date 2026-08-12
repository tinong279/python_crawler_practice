from api_client import ApiClient
from database_service import DatabaseService
from exceptions import ApiRequesrError, InvalidSensorDataError, SensorConnectionError
from logger_config import logger
from sensor_reader import SensorReader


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
        logger.info("監測流程開始")

        for reader in self.readers:
            try:
                sensor_data = reader.read()
                send_success = self.api_client.send(sensor_data)

                if send_success:
                    self.database.save(sensor_data)

            except SensorConnectionError as error:
                logger.error(f"感測器連線錯誤:{error}")

            except InvalidSensorDataError as error:
                logger.error(f"資料驗證錯誤:{error}")

            except ApiRequesrError as error:
                logger.error(f"API 請求錯誤:{error}")

            except Exception as error:
                logger.exception(f"未知錯誤:{error}")

            logger.info("_" * 30)

        logger.info("監測流程結束")
