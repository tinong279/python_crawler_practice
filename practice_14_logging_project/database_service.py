from logger_config import logger
from type_aliases import SensorData

class DatabaseService:
    def __init__(self)->None:
       self.records:list[SensorData]=[]

    def save (self,data:SensorData)->None:
        self.records.append(data)
        logger.info("資料已存入資料庫")

    def show_all(self)->None:
        logger.info("目前資料庫內容")

        for record in self.records:
            logger.info(record)       
        