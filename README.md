# 💰 Telegram Finance Bot

Telegram-бот для автоматического учёта финансовых операций в Google Sheets.
Поддерживает **русский и узбекский языки**.

---

## 📁 Структура проекта

```
finance_bot/
├── bot.py              # Главный файл — запуск, обработчики
├── parser.py           # Парсер сообщений
├── sheets.py           # Клиент Google Sheets
├── config.py           # Конфигурация из .env
├── requirements.txt    # Зависимости Python
├── .env.example        # Шаблон переменных окружения
├── .env                # Ваши секреты (создать самостоятельно)
└── credentials.json    # Ключ сервисного аккаунта Google (добавить самостоятельно)
```

---

## 🚀 Быстрый старт

### Шаг 1 — Клонировать и установить зависимости

```bash
# Скопируйте папку проекта на сервер, затем:
cd finance_bot

# Создать виртуальное окружение
python3 -m venv venv
source venv/bin/activate        # Linux / macOS
# venv\Scripts\activate         # Windows

# Установить зависимости
pip install -r requirements.txt
```

---

### Шаг 2 — Создать Telegram-бота

1. Откройте [@BotFather](https://t.me/BotFather) в Telegram
2. Отправьте `/newbot`
3. Укажите имя и username бота
4. Скопируйте **токен** (вида `123456789:ABC-DEF...`)
5. Добавьте бота в вашу группу
6. Назначьте бота **администратором** группы (чтобы он мог удалять сообщения)

---

### Шаг 3 — Подключить Google Sheets API

#### 3.1 Создать проект в Google Cloud

1. Перейдите на [console.cloud.google.com](https://console.cloud.google.com)
2. Создайте новый проект (или выберите существующий)
3. В меню слева: **APIs & Services → Library**
4. Найдите и включите:
   - **Google Sheets API**
   - **Google Drive API**

#### 3.2 Создать сервисный аккаунт

1. **APIs & Services → Credentials → Create Credentials → Service account**
2. Укажите любое имя, нажмите **Create and Continue**
3. Роль: **Editor** (или Basic → Editor), нажмите **Done**
4. Нажмите на созданный аккаунт → вкладка **Keys**
5. **Add Key → Create new key → JSON**
6. Сохраните скачанный файл как `credentials.json` в папку проекта

#### 3.3 Создать Google Sheets таблицу

1. Откройте [Google Sheets](https://sheets.google.com) и создайте новую таблицу
2. Скопируйте **ID таблицы** из URL:
   ```
   https://docs.google.com/spreadsheets/d/[SPREADSHEET_ID]/edit
   ```
3. Откройте файл `credentials.json`, найдите поле `client_email`
4. **Поделитесь** таблицей с этим email (роль: Редактор)

#### 3.4 Структура таблицы

Бот автоматически создаст лист **"Операции"** с такими столбцами:

| message_id | date | user | operation_type | amount | counterparty | payment_details |
|------------|------|------|----------------|--------|--------------|-----------------|
| 12345 | 2024-01-15 10:30:00 | @ivanov | Приход / Kirim | 1200000 | Artel | Оплата за разработку |
| 12346 | 2024-01-15 14:00:00 | @petrov | Расход / Chiqim | -350000 | Meta Ads | Facebook реклама |

- `amount` для прихода — **положительное** число
- `amount` для расхода — **отрицательное** число

---

### Шаг 4 — Настроить .env файл

```bash
cp .env.example .env
nano .env   # или откройте в любом редакторе
```

Заполните:

```env
BOT_TOKEN=123456789:ABC-DEFyour_token_here
SPREADSHEET_ID=1BxiMVs0XRA5nFMdKvBdBZjgmUUqptlbs74OgVE2upms
GOOGLE_CREDENTIALS_FILE=credentials.json
WORKSHEET_NAME=Операции
DELETE_AFTER_SECONDS=900
```

---

### Шаг 5 — Запустить бота

```bash
source venv/bin/activate
python bot.py
```

---

## 📋 Шаблоны сообщений

### 🇷🇺 Русский — Приход

```
Приход
Сумма: 1200000
Контрагент (кто заплатил): Artel
Детали платежа (за что заплатил): Оплата за разработку сайта
```

### 🇷🇺 Русский — Расход

```
Расход
Сумма: 350000
Контрагент (кому заплатили): Meta Ads
Детали платежа (за что заплатили): Facebook реклама
```

### 🇺🇿 O'zbek — Kirim

```
Kirim
Summa: 1200000
Kontragent (kim to'ladi): Artel
To'lov tafsilotlari (nima uchun to'ladi): Sayt ishlab chiqish uchun to'lov
```

### 🇺🇿 O'zbek — Chiqim

```
Chiqim
Summa: 350000
Kontragent (kimga to'landi): Meta Ads
To'lov tafsilotlari (nima uchun to'ladi): Facebook reklama
```

---

## ⚙️ Поведение бота

| Ситуация | Действие |
|----------|----------|
| Корректное сообщение | ✅ Запись в таблицу + reply с подтверждением |
| Подтверждение | Удаляется через 15 минут |
| Ошибка формата | ❌ Reply с описанием ошибки (не удаляется) |
| Редактирование корректного сообщения | Обновляет существующую строку в таблице |
| Редактирование некорректного → корректное | Создаёт новую строку |
| Обычные сообщения (не финансовые) | Игнорируются |

---

## 🔁 Запуск как системный сервис (Linux/systemd)

Создайте файл `/etc/systemd/system/finance-bot.service`:

```ini
[Unit]
Description=Telegram Finance Bot
After=network.target

[Service]
Type=simple
User=ubuntu
WorkingDirectory=/home/ubuntu/finance_bot
ExecStart=/home/ubuntu/finance_bot/venv/bin/python bot.py
Restart=on-failure
RestartSec=5

[Install]
WantedBy=multi-user.target
```

Затем:

```bash
sudo systemctl daemon-reload
sudo systemctl enable finance-bot
sudo systemctl start finance-bot
sudo systemctl status finance-bot
```

---

## 🛠 Устранение ошибок

| Ошибка | Решение |
|--------|---------|
| `BOT_TOKEN not set` | Проверьте `.env` файл |
| `SPREADSHEET_ID not set` | Проверьте `.env` файл |
| `gspread.exceptions.SpreadsheetNotFound` | Проверьте ID таблицы и доступ сервисного аккаунта |
| `google.auth.exceptions.DefaultCredentialsError` | Проверьте путь к `credentials.json` |
| Бот не удаляет сообщения | Убедитесь, что бот — администратор группы |

---

## 📞 Команды бота

- `/start` — описание бота
- `/help` — показать шаблоны сообщений
