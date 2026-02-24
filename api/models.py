from django.contrib.auth.models import User
from django.db import models


class Category(models.Model):
    name = models.CharField("Категория", unique=True, max_length=100)

    class Meta:
        verbose_name = "Категория"
        verbose_name_plural = "Категории"

    def __str__(self) -> str:
        return str(self.name)


class Manufacturer(models.Model):
    name = models.CharField("Производитель", max_length=100)

    class Meta:
        verbose_name = "Производитель"
        verbose_name_plural = "Производители"

    def __str__(self) -> str:
        return str(self.name)


class Supplier(models.Model):
    name = models.CharField("Поставщик", max_length=100)

    class Meta:
        verbose_name = "Поставщик"
        verbose_name_plural = "Поставщики"

    def __str__(self) -> str:
        return str(self.name)


class Product(models.Model):
    article = models.CharField("Артикул", max_length=100, unique=True)
    name = models.CharField("Название", max_length=250)
    price = models.DecimalField("Цена", max_digits=10, decimal_places=2)
    discount = models.PositiveSmallIntegerField("Скидка (%)", default=0)
    quantity = models.PositiveIntegerField("Количество на складе", default=0)
    description = models.TextField("Описание", blank=True)
    image = models.ImageField(upload_to="products", blank=True, null=True)

    category = models.ForeignKey(Category, on_delete=models.PROTECT, verbose_name="Категория")
    manufacturer = models.ForeignKey(Manufacturer, on_delete=models.PROTECT, verbose_name="Производитель")
    supplier = models.ForeignKey(Supplier, on_delete=models.PROTECT, verbose_name="Поставщик")

    class Meta:
        verbose_name = "Товар"
        verbose_name_plural = "Товары"

    def __str__(self):
        return f"{self.name} ({self.article})"

    def get_discounted_price(self):
        return self.price * (100 - self.discount) / 100


class PickupPoint(models.Model):
    address = models.CharField("Адрес пункта выдачи", max_length=255)

    class Meta:
        verbose_name = "Пункт выдачи"
        verbose_name_plural = "Пункты выдачи"

    def __str__(self) -> str:
        return str(self.address)


class Order(models.Model):
    STATUS_CHOICES = [
        ("new", "Новый"),
        ("done", "Завершен"),
    ]

    number = models.PositiveIntegerField("Номер заказа", unique=True)
    client = models.ForeignKey(User, on_delete=models.PROTECT, verbose_name="Клиент")
    order_date = models.DateField("Дата заказа")
    delivery_date = models.DateField("Дата доставки")
    pickup_point = models.ForeignKey(PickupPoint, on_delete=models.PROTECT, verbose_name="Пункт выдачи")
    status = models.CharField("Статус", max_length=10, choices=STATUS_CHOICES, default="new")
    code = models.PositiveIntegerField("Код получения")

    class Meta:
        verbose_name = "Заказ"
        verbose_name_plural = "Заказы"

    @property
    def total_price(self):
        return sum(
            item.product.price * item.quantity
            for item in self.items.all()
        )

    def __str__(self) -> str:
        return f"Заказ №{self.number}"


class OrderItem(models.Model):
    order = models.ForeignKey(
        Order,
        on_delete=models.CASCADE,
        related_name="items",
        verbose_name="Заказ",
    )
    product = models.ForeignKey(
        Product,
        on_delete=models.PROTECT,
        verbose_name="Товар",
    )
    quantity = models.PositiveIntegerField("Количество")

    class Meta:
        verbose_name = "Позиция заказа"
        verbose_name_plural = "Позиции заказа"

    def __str__(self) -> str:
        return f"{self.product} × {self.quantity}"
