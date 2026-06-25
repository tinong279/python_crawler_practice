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


reader_a = SensorReader("倉庫溫溼度感測器", 32.5, 60)
reader_b = SensorReader("機房溫溼度感測器", 28.3, 55)
reader_c = SensorReader("戶外溫溼度感測器", 35.8, 70)

readers = [reader_a, reader_b, reader_c]

for reader in readers:
    sensor_data = reader.read()

    print(f"感測器名稱:{sensor_data['sensor_name']}")
    print(f"溫度:{sensor_data['temperature']}°C")
    print(f"濕度:{sensor_data['humidity']}")

    if sensor_data["temperature"] >= 30:
        print("溫度狀態:超過警戒值")
    else:
        print("溫度狀態:正常")

    print("_" * 30)
