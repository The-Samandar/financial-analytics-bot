"""
Парсер сообщений о финансовых операциях.
Поддерживает русский и узбекский языки.
"""

import re
from datetime import datetime
from telegram import Message


# ─────────────────────────── keyword maps ───────────────────────────

INCOME_KEYWORDS = {"приход", "kirim"}
EXPENSE_KEYWORDS = {"расход", "chiqim"}

# Ключевые слова, которые указывают на попытку написать финансовое сообщение
FINANCE_KEYWORDS = INCOME_KEYWORDS | EXPENSE_KEYWORDS

# Паттерны для извлечения полей (русский + узбекский)
AMOUNT_PATTERNS = [
    r"сумма\s*:\s*(.+)",           # русский
    r"summa\s*:\s*(.+)",           # узбекский
]

COUNTERPARTY_PATTERNS = [
    r"контрагент[^:]*:\s*(.+)",    # русский
    r"kontragent[^:]*:\s*(.+)",    # узбекский
]

DETAILS_PATTERNS = [
    r"детали\s+платежа[^:]*:\s*(.+)",   # русский
    r"to['']lov\s+tafsilotlari[^:]*:\s*(.+)",  # узбекский
]


# ─────────────────────────── helpers ───────────────────────────

def _clean_amount(raw: str) -> float | None:
    """Преобразовать строку суммы в число. Допускает пробелы, запятые."""
    cleaned = re.sub(r"[\s_]", "", raw.strip())
    cleaned = cleaned.replace(",", ".")
    # Убрать возможный знак + в начале
    cleaned = cleaned.lstrip("+")
    try:
        return float(cleaned)
    except ValueError:
        return None


def _extract(text: str, patterns: list[str]) -> str | None:
    """Найти первое совпадение среди паттернов (регистронезависимо)."""
    for pattern in patterns:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            value = match.group(1).strip()
            if value:
                return value
    return None


def _get_username(message: Message) -> str:
    """Получить имя пользователя или username."""
    user = message.from_user
    if not user:
        return "unknown"
    if user.username:
        return f"@{user.username}"
    parts = [user.first_name or "", user.last_name or ""]
    return " ".join(p for p in parts if p) or str(user.id)


# ─────────────────────────── main parser ───────────────────────────

def parse_message(message: Message) -> dict:
    """
    Разобрать сообщение и вернуть dict с результатом.

    Возвращает:
        {
            "success": True,
            "data": { ... }       # если успешно
        }
        или
        {
            "success": False,
            "is_finance_attempt": bool,
            "error": str,         # русский
            "error_uz": str       # узбекский
        }
    """
    text = message.text or ""
    first_line = text.strip().split("\n")[0].strip().lower()

    # Определяем тип операции по первой строке
    is_income = first_line in INCOME_KEYWORDS
    is_expense = first_line in EXPENSE_KEYWORDS
    is_finance = first_line in FINANCE_KEYWORDS

    if not is_finance:
        return {
            "success": False,
            "is_finance_attempt": False,
            "error": "сообщение не соответствует шаблону",
            "error_uz": "xabar shablon bilan mos kelmaydi",
        }

    operation_type = "Приход / Kirim" if is_income else "Расход / Chiqim"

    # Извлечение суммы
    raw_amount = _extract(text, AMOUNT_PATTERNS)
    if raw_amount is None:
        return {
            "success": False,
            "is_finance_attempt": True,
            "error": "не указана сумма",
            "error_uz": "summa ko'rsatilmagan",
        }

    amount = _clean_amount(raw_amount)
    if amount is None:
        return {
            "success": False,
            "is_finance_attempt": True,
            "error": f"неверный формат суммы: «{raw_amount}»",
            "error_uz": f"summa formati noto'g'ri: «{raw_amount}»",
        }

    # Знак суммы
    signed_amount = amount if is_income else -amount

    # Извлечение контрагента
    counterparty = _extract(text, COUNTERPARTY_PATTERNS)
    if not counterparty:
        return {
            "success": False,
            "is_finance_attempt": True,
            "error": "не указан контрагент",
            "error_uz": "kontragent ko'rsatilmagan",
        }

    # Извлечение деталей платежа
    details = _extract(text, DETAILS_PATTERNS)
    if not details:
        return {
            "success": False,
            "is_finance_attempt": True,
            "error": "не указаны детали платежа",
            "error_uz": "to'lov tafsilotlari ko'rsatilmagan",
        }

    # Дата и пользователь
    msg_date = message.date or datetime.utcnow()
    date_str = msg_date.strftime("%Y-%m-%d %H:%M:%S")
    username = _get_username(message)

    return {
        "success": True,
        "data": {
            "message_id": str(message.message_id),
            "date": date_str,
            "user": username,
            "operation_type": operation_type,
            "amount": signed_amount,
            "counterparty": counterparty,
            "payment_details": details,
        },
    }
