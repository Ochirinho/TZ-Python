"""
Вымышленные бизнес-объекты приложения.

Таблиц в БД для них не создаём (по условию задания) — держим данные в памяти.
Поле owner_email показывает, кто "создал" объект; оно нужно, чтобы
продемонстрировать разницу между правами на СВОИ и на ВСЕ объекты.
Изменения (create/update/delete) живут до перезапуска сервера.
"""

PRODUCTS = [
    {"id": 1, "name": "Ноутбук", "price": 1200.0, "owner_email": "manager@example.com"},
    {"id": 2, "name": "Кофеварка", "price": 150.0, "owner_email": "manager@example.com"},
    {"id": 3, "name": "Наушники", "price": 80.0, "owner_email": "admin@example.com"},
]

ORDERS = [
    {"id": 1, "product": "Ноутбук", "amount": 1, "owner_email": "user@example.com"},
    {"id": 2, "product": "Наушники", "amount": 2, "owner_email": "user@example.com"},
    {"id": 3, "product": "Кофеварка", "amount": 1, "owner_email": "manager@example.com"},
]


def next_id(dataset):
    return (max((item["id"] for item in dataset), default=0)) + 1
