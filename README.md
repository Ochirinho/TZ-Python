# Собственная система аутентификации и авторизации

Backend-приложение с **самостоятельно реализованной** системой доступа к ресурсам.
Встроенные «из коробки» механизмы Django (`django.contrib.auth`, сессии Django,
authentication/permission-классы DRF) **намеренно не используются** — вся логика
написана вручную. DRF задействован только как удобный слой для разбора запросов,
валидации входных данных и формирования JSON-ответов.

Стек: **Python 3 + Django + Django REST Framework**, БД — **SQLite** по умолчанию
(одной переменной окружения переключается на **PostgreSQL**).

---

## 1. Аутентификация vs Авторизация — кратко

- **Аутентификация** — «кто ты?». Пользователь входит по email + паролю, получает
  **JWT**, который при последующих запросах идентифицирует его.
- **Авторизация** — «что тебе можно?». Зная пользователя и его роль, система решает,
  имеет ли он право на конкретное действие над конкретным ресурсом.

Соответствие ошибок:
- пользователь по запросу **не определён** → **401 Unauthorized**;
- пользователь определён, но ресурс ему **недоступен** → **403 Forbidden**.

---

## 2. Как устроена аутентификация

1. **Хранение паролей.** Пароль никогда не хранится в открытом виде. При регистрации
   он хэшируется через **bcrypt** (соль генерируется автоматически), в БД лежит только
   хэш. См. `accounts/security.py`.
2. **Токен.** При логине создаётся **JWT** (PyJWT) с полями `sub` (id пользователя),
   `jti` (id сессии) и `exp` (срок жизни). Токен возвращается в теле ответа и
   дополнительно ставится в `HttpOnly`-куку `access_token`.
3. **Сессии (таблица `sessions`).** Параллельно с токеном создаётся запись о сессии.
   Это превращает «чистый» stateless-JWT в управляемый: чтобы **logout** реально
   отзывал токен, при выходе сессия помечается `is_active=False`, и токен перестаёт
   работать, хотя формально ещё не истёк.
4. **Определение пользователя.** Своё **middleware** (`accounts/middleware.py`) на
   каждый запрос:
   - достаёт токен из заголовка `Authorization: Bearer <token>` или из куки;
   - валидирует подпись и срок JWT;
   - находит активную непросроченную сессию по `jti`;
   - проверяет, что пользователь активен;
   - кладёт пользователя в `request.current_user` (или `None`).

> Используется именно `request.current_user`, а не `request.user`, чтобы не
> пересекаться с собственным механизмом DRF (его auth-классы отключены в настройках).

---

## 3. Как устроена авторизация (модель RBAC)

Доступ описывается тремя таблицами:

```
roles ───────< access_roles_rules >─────── business_elements
```

### Таблица `roles`
Роли в проекте.

| поле | тип | описание |
|------|-----|----------|
| id | PK | |
| name | varchar, unique | admin, manager, user, guest |
| description | varchar | пояснение |

### Таблица `business_elements`
Объекты приложения, к которым разграничивается доступ.

| поле | тип | описание |
|------|-----|----------|
| id | PK | |
| name | varchar, unique | users, products, orders, stores, access_rules |
| description | varchar | пояснение |

### Таблица `access_roles_rules`
Что конкретная роль может делать с конкретным объектом. Уникальна пара (role, element).

| поле | тип | смысл |
|------|-----|-------|
| role_id | FK → roles | |
| element_id | FK → business_elements | |
| read_permission | bool | читать **свои** объекты |
| read_all_permission | bool | читать **все** объекты |
| create_permission | bool | создавать объекты |
| update_permission | bool | изменять **свои** объекты |
| update_all_permission | bool | изменять **все** объекты |
| delete_permission | bool | удалять **свои** объекты |
| delete_all_permission | bool | удалять **все** объекты |

**Ключевая идея «свои против всех».** Для read/update/delete есть пара флагов:

- `*_all_permission` — действие над любыми объектами (в т.ч. чужими);
- `*_permission` — действие только над объектами, которые пользователь **создал сам**
  (проверяется владелец объекта).

Для `create` владение не имеет смысла, поэтому флаг один.

### Алгоритм проверки (`access_control/permissions.py`)

```
authorize(user, element, action, owner_id=None):
    если user is None                          -> 401
    rule = правило (роль пользователя, element)
    если правила нет                            -> 403
    если action == create:
        create_permission ? разрешить : 403
    иначе (read/update/delete):
        если *_all_permission                   -> разрешить
        если *_permission и owner_id == user.id -> разрешить
        иначе                                    -> 403
```

Для списков используется `read_scope(...)`, который возвращает область видимости:
`all` (видны все), `own` (только свои) или `None` (нельзя → 403).

### Управление правилами через API
Изменять матрицу прав может только тот, у чьей роли есть права на объект
`access_rules` — в тестовых данных это роль **admin**. Отдельной «захардкоженной»
проверки на админа нет: гейт идёт через ту же систему `authorize(...)`.

---

## 4. Учётные записи (`users`)

| поле | описание |
|------|----------|
| first_name / last_name / middle_name | имя, фамилия, отчество |
| email | уникальный, логин |
| password_hash | bcrypt-хэш |
| role_id | FK → roles |
| is_active | флаг мягкого удаления |
| created_at / updated_at | служебные |

**Мягкое удаление:** при удалении аккаунта запись остаётся в БД, но `is_active=False`,
все сессии гасятся, войти больше нельзя.

---

## 5. Запуск

```bash
# 1. виртуальное окружение
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate

# 2. зависимости
pip install -r requirements.txt

# 3. миграции (схема БД генерируется автоматически)
python manage.py makemigrations accounts access_control
python manage.py migrate

# 4. тестовые данные (роли, объекты, правила, пользователи)
python manage.py seed

# 5. запуск
python manage.py runserver
```

Сервер: `http://127.0.0.1:8000/`.

**PostgreSQL вместо SQLite:** задайте переменные окружения
`DB_ENGINE=postgres`, `DB_NAME`, `DB_USER`, `DB_PASSWORD`, `DB_HOST`, `DB_PORT`
(шаблон — в `.env.example`) и повторите шаги 3–5.

### Тестовые пользователи (пароль у всех `Password123`)

| email | роль | что может |
|-------|------|-----------|
| admin@example.com | admin | всё, включая управление правилами |
| manager@example.com | manager | управлять товарами, видеть/менять все заказы |
| user@example.com | user | видеть каталог, работать со своими заказами |
| guest@example.com | guest | только смотреть каталог товаров |

---

## 6. Эндпоинты

### Пользователь — `/api/auth/`
| метод | путь | описание | требует входа |
|-------|------|----------|:-:|
| POST | `/register` | регистрация (`first_name, email, password, password_repeat`) | нет |
| POST | `/login` | вход по email+паролю, выдаёт токен | нет |
| POST | `/logout` | выход (гасит сессию) | да |
| GET | `/me` | свой профиль | да |
| PATCH | `/me` | обновить свои данные | да |
| DELETE | `/me` | мягкое удаление аккаунта | да |

### Администрирование прав — `/api/access/` (нужны права на `access_rules`)
| метод | путь | описание |
|-------|------|----------|
| GET/POST | `/roles` | список / создание ролей |
| GET/POST | `/elements` | список / создание объектов приложения |
| GET/POST | `/rules` | список / создание правил доступа |
| GET/PATCH/DELETE | `/rules/<id>` | чтение / изменение / удаление правила |

### Бизнес-объекты (mock) — `/api/business/`
| метод | путь | объект |
|-------|------|--------|
| GET/POST | `/products` | список / создание товаров |
| GET/PATCH/DELETE | `/products/<id>` | товар |
| GET/POST | `/orders` | список / создание заказов |
| GET/PATCH/DELETE | `/orders/<id>` | заказ |

---

## 7. Демонстрация (curl)

```bash
# --- 401: без токена каталог недоступен (нужен вход) ---
curl -i http://127.0.0.1:8000/api/business/orders

# --- вход обычным пользователем ---
TOKEN=$(curl -s http://127.0.0.1:8000/api/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email":"user@example.com","password":"Password123"}' \
  | python -c "import sys,json;print(json.load(sys.stdin)['access_token'])")

# --- 200: видит ТОЛЬКО свои заказы (scope=own) ---
curl -s http://127.0.0.1:8000/api/business/orders \
  -H "Authorization: Bearer $TOKEN"

# --- 200: свой заказ (id=1 принадлежит user@example.com) ---
curl -i http://127.0.0.1:8000/api/business/orders/1 \
  -H "Authorization: Bearer $TOKEN"

# --- 403: чужой заказ (id=3 принадлежит менеджеру) ---
curl -i http://127.0.0.1:8000/api/business/orders/3 \
  -H "Authorization: Bearer $TOKEN"

# --- 403: обычный пользователь не может создавать товары ---
curl -i http://127.0.0.1:8000/api/business/products \
  -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
  -d '{"name":"Тест","price":1}'

# --- вход админом и просмотр/изменение правил ---
ADMIN=$(curl -s http://127.0.0.1:8000/api/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email":"admin@example.com","password":"Password123"}' \
  | python -c "import sys,json;print(json.load(sys.stdin)['access_token'])")

curl -s http://127.0.0.1:8000/api/access/rules \
  -H "Authorization: Bearer $ADMIN"
```

Ожидаемое поведение: гость и обычный пользователь видят каталог товаров; обычный
пользователь видит только свои заказы и получает **403** на чужие; менеджер видит все
заказы; только админ имеет доступ к `/api/access/...`.

---

## 8. Структура проекта

```
auth_access_project/
├── manage.py
├── requirements.txt
├── config/                 # настройки, маршрутизация, WSGI
├── accounts/               # пользователи + аутентификация
│   ├── models.py           #   User, Session
│   ├── security.py         #   bcrypt + JWT
│   ├── middleware.py       #   определение request.current_user
│   ├── serializers.py
│   └── views.py            #   register/login/logout/me
├── access_control/         # авторизация (RBAC)
│   ├── models.py           #   Role, BusinessElement, AccessRoleRule
│   ├── permissions.py      #   authorize() / read_scope() + 401/403
│   ├── views.py            #   админ-API управления правилами
│   └── management/commands/seed.py   # тестовые данные
└── business/               # mock-объекты приложения
    ├── mock_data.py
    └── views.py            #   products / orders с проверкой прав
```
