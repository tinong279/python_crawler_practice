from api_client import ApiClient
from database_service import DatabaseService
from exceptions import SensorConnectionError, InvalidSensorDataError, ApiRequestError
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
                print(f"API請求錯誤:{error}")

            except Exception as error:
                print(f"未知錯誤:{error}")

            print("_" * 30)
