class Product:
    def __init__(self, name, price, url, discount):
        self.name = name
        self.price = price
        self.url = url
        self.discount = discount

    def discount_price(self):
        return self.price * self.discount

    def is_discounted(self):
        return self.discount < 1

    def is_expensive(self):
        return self.discount_price() >= 1000

    def show_info(self):
        print(f"商品名稱:{self.name}")
        print(f"商品原價:{self.price}")
        print(f"商品網址:{self.url}")
        print(f"商品折扣:{self.discount}")
        print(f"商品折扣後價格:{self.discount_price()}")

        if self.is_discounted():
            print("折扣狀態:有打折")
        else:
            print("折扣狀態:沒有打折")

        if self.is_expensive():
            print("價格判斷:高價商品")
        else:
            print("價格判斷:一般商品")

        print("_" * 30)


product_data = [
    {
        "name": "藍芽耳機",
        "price": 1290,
        "url": "https://example.com/product/1",
        "discount": 0.8,
    },
    {
        "name": "滑鼠",
        "price": 890,
        "url": "https://example.com/product/2",
        "discount": 0.7,
    },
    {
        "name": "鍵盤",
        "price": 2390,
        "url": "https://example.com/product/3",
        "discount": 0.9,
    },
    {
        "name": "充電線",
        "price": 390,
        "url": "https://example.com/product/4",
        "discount": 1,
    },
]

products = []

for item in product_data:
    product = Product(item["name"], item["price"], item["url"], item["discount"])

    products.append(product)

for product in products:
    product.show_info()
