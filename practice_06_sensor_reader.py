class SensorReader:
    def __init__(self, sensor_name):
        self.sensor_name = sensor_name

    def read(self):
        return {"sensor_name": self.sensor_name, "temperature": 32.5, "humidity": 60}


reader = SensorReader("溫濕度感測器")

sensor_data = reader.read()

print(f"感測器名稱:{sensor_data['sensor_name']}")
print(f"溫度:{sensor_data['temperature']}°C")
print(f"濕度:{sensor_data['humidity']}%")

if sensor_data["temperature"] >= 30:
    print("溫度狀態:超過警戒值")
else:
    print("溫度狀態:正常")
