class Product:
    def __init__(self, name, price, url, discount):
        self.name = name
        self.price = price
        self.url = url
        self.discount = discount

    def show_info(self):
        print(f"商品名稱:{self.name}")
        print(f"商品價格:{self.price}")
        print(f"商品連結:{self.url}")
        print(f"商品折扣後價格:{self.discount_price()}")

    def discount_price(self):
        return self.price * self.discount


product_a = Product("藍芽耳機", 1290, "https://example.com/product/1", 0.8)
product_b = Product("滑鼠", 890, "https://example.com/product/2", 0.7)

product_a.show_info()
product_b.show_info()
