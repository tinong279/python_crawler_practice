class User:
    def __init__(self, name, age, email):
        self.name = name
        self.age = age
        self.email = email

    def introduce(self):
        print(f"使用者姓名:{self.name}")
        print(f"年齡:{self.age}")
        print(f"Email:{self.email}")
        print("_" * 30)


class Product:
    def __init__(self, name, price, url, discount):
        self.name = name
        self.price = price
        self.url = url
        self.discount = discount

    def discout_price(self):
        return self.price * self.discount

    def is_discounted(self):
        return self.discount < 1

    def show_info(self):
        print(f"商品名稱:{self.name}")
        print(f"商品原價:{self.price}")
        print(f"商品網址:{self.url}")
        print(f"商品折扣:{self.discount}")
        print(f"商品折扣後價格:{self.discout_price()}")

        if self.is_discounted():
            print("折扣狀態:有打折")
        else:
            print("折扣狀態:沒有打折")

        print("_" * 30)


class Sensor:
    def __init__(self, name, value, unit):
        self.name = name
        self.value = value
        self.unit = unit

    # 透過感測器的讀取方法拿資料，避免直接拿資料會有問題
    def read(self):
        return self.value

    def is_over_limit(self, limit):
        return self.value > limit

    def show_info(self):
        print(f"感測器名稱:{self.name}")
        print(f"目前數值:{self.read()}{self.unit}")

        if self.is_over_limit(35):
            print("狀態:超過警戒值")

        else:
            print("狀態:正常範圍")

        print("_" * 30)


user_a = User("小明", 25, "ming@example.com")
user_b = User("小美", 30, "mei@example.com")
product_a = Product("藍芽耳機", 1290, "https://example.com/product/1", 0.8)
sensor_a = Sensor("溫度感測器", 32.5, "°C")
sensor_b = Sensor("濕度感測器", 65, "%")

user_a.introduce()
user_b.introduce()
product_a.show_info()
sensor_a.show_info()
sensor_b.show_info()
