"""
Клиент для работы с Google Sheets.
Добавляет новые строки и обновляет существующие по message_id.
"""

import logging
import gspread
from google.oauth2.service_account import Credentials
from config import GOOGLE_CREDENTIALS_FILE, SPREADSHEET_ID, WORKSHEET_NAME

logger = logging.getLogger(__name__)

SCOPES = [
    "https://www.googleapis.com/auth/spreadsheets",
    "https://www.googleapis.com/auth/drive",
]

# Заголовки таблицы (порядок важен)
HEADERS = [
    "message_id",
    "date",
    "user",
    "operation_type",
    "amount",
    "counterparty",
    "payment_details",
]


class SheetsClient:
    def __init__(self):
        creds = Credentials.from_service_account_file(
            GOOGLE_CREDENTIALS_FILE, scopes=SCOPES
        )
        self._gc = gspread.authorize(creds)
        self._sheet = self._get_or_create_sheet()

    # ─────────────────────────── internal ───────────────────────────

    def _get_or_create_sheet(self) -> gspread.Worksheet:
        """Открыть таблицу и убедиться, что лист существует с заголовками."""
        spreadsheet = self._gc.open_by_key(SPREADSHEET_ID)

        try:
            ws = spreadsheet.worksheet(WORKSHEET_NAME)
        except gspread.WorksheetNotFound:
            ws = spreadsheet.add_worksheet(
                title=WORKSHEET_NAME, rows=1000, cols=len(HEADERS)
            )

        # Проверяем / создаём заголовки
        existing = ws.row_values(1)
        if existing != HEADERS:
            ws.update("A1", [HEADERS])
            # Форматирование заголовков (жирный)
            ws.format(
                "A1:G1",
                {
                    "textFormat": {"bold": True},
                    "backgroundColor": {"red": 0.2, "green": 0.6, "blue": 0.3},
                },
            )

        return ws

    def _row_from_data(self, data: dict) -> list:
        """Преобразовать dict в список значений по порядку HEADERS."""
        return [data.get(h, "") for h in HEADERS]

    def _find_row_by_message_id(self, message_id: str) -> int | None:
        """Найти номер строки (1-based) по message_id. None если не найдено."""
        try:
            cell = self._sheet.find(message_id, in_column=1)
            return cell.row if cell else None
        except gspread.exceptions.CellNotFound:
            return None

    # ─────────────────────────── public API ───────────────────────────

    def add_row(self, data: dict):
        """Добавить новую строку в конец таблицы."""
        row = self._row_from_data(data)
        self._sheet.append_row(row, value_input_option="USER_ENTERED")
        logger.info(f"Добавлена строка: message_id={data['message_id']}")

    def update_or_add_row(self, data: dict) -> bool:
        """
        Обновить строку по message_id, если она существует.
        Иначе добавить новую строку.

        Возвращает True если строка была обновлена, False если создана новая.
        """
        message_id = data["message_id"]
        row_num = self._find_row_by_message_id(message_id)

        if row_num is not None:
            row = self._row_from_data(data)
            # gspread: обновить всю строку начиная с колонки A
            cell_range = f"A{row_num}:{chr(ord('A') + len(HEADERS) - 1)}{row_num}"
            self._sheet.update(cell_range, [row], value_input_option="USER_ENTERED")
            logger.info(f"Обновлена строка {row_num}: message_id={message_id}")
            return True
        else:
            self.add_row(data)
            return False
