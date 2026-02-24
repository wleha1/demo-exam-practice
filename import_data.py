import csv
import os
import re
from datetime import datetime
from pathlib import Path

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'shop.settings')

import django
django.setup()

from django.contrib.auth.models import Group, User

from api.models import Category, Manufacturer, Order, OrderItem, PickupPoint, Product, Supplier

BASE_DIR = Path(__file__).resolve().parent
DATA_PATH = BASE_DIR / "static"


def get_or_create_groups():
    for name in ["Администратор", "Менеджер", "Клиент"]:
        Group.objects.get_or_create(name=name)
    print("Группы созданы")


def import_products():
    file_path = DATA_PATH / 'products.csv'
    count = 0

    with open(file_path, 'r', encoding='utf-8-sig') as f:
        reader = csv.DictReader(f)
        for row in reader:
            article = row.get('Артикул', '').strip()
            if not article:
                continue
            if Product.objects.filter(article=article).exists():
                continue

            category, _ = Category.objects.get_or_create(name=row.get('Категория товара', 'Без категории').strip() or 'Без категории')
            manufacturer, _ = Manufacturer.objects.get_or_create(name=row.get('Производитель', 'Неизвестно').strip() or 'Неизвестно')
            supplier, _ = Supplier.objects.get_or_create(name=row.get('Поставщик', 'Неизвестно').strip() or 'Неизвестно')

            Product.objects.create(
                article=article,
                name=row.get('Наименование товара', '').strip(),
                price=float(row.get('Цена', 0) or 0),
                discount=int(row.get('Действующая скидка', 0) or 0),
                quantity=int(row.get('Кол-во на складе', 0) or 0),
                description=row.get('Описание товара', '').strip(),
                category=category,
                manufacturer=manufacturer,
                supplier=supplier,
            )
            count += 1

    print(f'Импортировано товаров: {count}')


def import_pickup_points():
    file_path = DATA_PATH / 'pickup_points.csv'
    count = 0

    with open(file_path, 'r', encoding='utf-8-sig') as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            PickupPoint.objects.get_or_create(address=line)
            count += 1

    print(f'Импортировано пунктов выдачи: {count}')


def import_users():
    file_path = DATA_PATH / 'users.csv'
    count = 0

    with open(file_path, 'r', encoding='utf-8-sig') as f:
        reader = csv.DictReader(f)
        for row in reader:
            login = row.get('Логин', '').strip()
            if not login:
                continue

            role_text = row.get('Роль сотрудника', '').lower()
            if 'админ' in role_text:
                group_name = 'Администратор'
            elif 'менеджер' in role_text:
                group_name = 'Менеджер'
            else:
                group_name = 'Клиент'

            username = login.split('@')[0]
            if User.objects.filter(username=username).exists():
                continue

            user = User.objects.create_user(
                username=username,
                email=login,
                password=row.get('Пароль', 'password123').strip(),
            )

            fio = row.get('ФИО', '').split()
            if len(fio) >= 1:
                user.last_name = fio[0]
            if len(fio) >= 2:
                user.first_name = fio[1]
            user.save()

            group = Group.objects.get(name=group_name)
            user.groups.add(group)
            count += 1

    print(f'Импортировано пользователей: {count}')


def parse_date(date_str):
    date_str = date_str.strip()
    # Try M-D-YYYY
    m = re.match(r'^(\d{1,2})-(\d{1,2})-(\d{4})$', date_str)
    if m:
        month, day, year = int(m.group(1)), int(m.group(2)), int(m.group(3))
        try:
            return datetime(year, month, day).date()
        except ValueError:
            return None
    # Try DD.MM.YYYY
    m = re.match(r'^(\d{2})\.(\d{2})\.(\d{4})$', date_str)
    if m:
        day, month, year = int(m.group(1)), int(m.group(2)), int(m.group(3))
        try:
            return datetime(year, month, day).date()
        except ValueError:
            return None
    return None


def import_orders():
    file_path = DATA_PATH / 'orders.csv'
    count = 0
    skipped = 0

    pickup_points = list(PickupPoint.objects.all())

    with open(file_path, 'r', encoding='utf-8-sig') as f:
        reader = csv.DictReader(f)
        for row in reader:
            number_str = row.get('Номер заказа', '').strip()
            if not number_str:
                continue
            number = int(number_str)

            if Order.objects.filter(number=number).exists():
                continue

            order_date = parse_date(row.get('Дата заказа', ''))
            delivery_date = parse_date(row.get('Дата доставки', ''))
            if not order_date or not delivery_date:
                print(f"  Пропущен заказ №{number}: невалидная дата ({row.get('Дата заказа')} / {row.get('Дата доставки')})")
                skipped += 1
                continue

            # Pickup point: column contains index number (1-based position in file)
            pickup_idx_str = row.get('Адрес пункта выдачи', '').strip()
            try:
                pickup_idx = int(pickup_idx_str) - 1
                pickup_point = pickup_points[pickup_idx] if 0 <= pickup_idx < len(pickup_points) else pickup_points[0]
            except (ValueError, IndexError):
                pickup_point = pickup_points[0] if pickup_points else None

            if not pickup_point:
                print(f"  Пропущен заказ №{number}: нет пунктов выдачи")
                skipped += 1
                continue

            # Client by full name
            fio = row.get('ФИО авторизированного клиента', '').strip().split()
            client = None
            if fio:
                last_name = fio[0]
                first_name = fio[1] if len(fio) > 1 else ''
                client = User.objects.filter(last_name=last_name, first_name=first_name).first()
            if not client:
                client = User.objects.filter(groups__name='Клиент').first()
            if not client:
                client = User.objects.first()
            if not client:
                print(f"  Пропущен заказ №{number}: нет пользователей в БД")
                skipped += 1
                continue

            status_text = row.get('Статус заказа', '').strip()
            status = 'done' if 'завершен' in status_text.lower() else 'new'

            code_str = row.get('Код для получения', '0').strip()
            try:
                code = int(code_str)
            except ValueError:
                code = 0

            order = Order.objects.create(
                number=number,
                client=client,
                order_date=order_date,
                delivery_date=delivery_date,
                pickup_point=pickup_point,
                status=status,
                code=code,
            )

            # Parse articles: "А112Т4, 2, F635R4, 2" -> [(article, qty), ...]
            articles_raw = row.get('Артикул заказа', '').strip()
            parts = [p.strip() for p in articles_raw.split(',')]
            i = 0
            while i < len(parts) - 1:
                article = parts[i]
                try:
                    qty = int(parts[i + 1])
                    i += 2
                except ValueError:
                    i += 1
                    continue
                product = Product.objects.filter(article=article).first()
                if product:
                    OrderItem.objects.create(order=order, product=product, quantity=qty)
                else:
                    print(f"  Товар не найден: {article}")

            count += 1

    print(f'Импортировано заказов: {count}, пропущено: {skipped}')


if __name__ == '__main__':
    print('Начинаю импорт данных...\n')
    get_or_create_groups()
    import_products()
    import_pickup_points()
    import_users()
    import_orders()
    print('\nИмпорт завершен!')
