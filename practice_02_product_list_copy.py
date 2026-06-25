class Product:
    def __init__(self, name, price, url, discount):
        self.name = name
        self.price = price
        self.url = url
        self.discount = discount

    def discount_price(self):
        return self.price * self.discount

    def show_info(self):
        print(f"商品名稱:{self.name}")
        print(f"商品原價:{self.price}")
        print(f"商品折扣:{self.discount}")
        print(f"商品折扣後價格:{self.discount_price()}")
        print("_" * 30)


product_a = Product("藍芽耳機", 1290, "https://example.com/product/1", 0.8)
product_b = Product("滑鼠", 890, "https://example.com/product/2", 0.7)
product_c = Product("鍵盤", 2390, "https://example.com/product/3", 0.9)

products = [product_a, product_b, product_c]

for product in products:
    product.show_info()
