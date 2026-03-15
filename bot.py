"""
Telegram Finance Bot
Записывает финансовые операции в Google Sheets
"""

import logging
import asyncio
from telegram import Update
from telegram.ext import (
    Application,
    MessageHandler,
    CommandHandler,
    filters,
    ContextTypes,
)
from config import BOT_TOKEN, DELETE_AFTER_SECONDS
from parser import parse_message
from sheets import SheetsClient

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO,
)
logger = logging.getLogger(__name__)

sheets = SheetsClient()


# ─────────────────────────── helpers ───────────────────────────

async def delete_message_later(context: ContextTypes.DEFAULT_TYPE, chat_id: int, message_id: int, delay: int):
    """Удалить сообщение через delay секунд."""
    await asyncio.sleep(delay)
    try:
        await context.bot.delete_message(chat_id=chat_id, message_id=message_id)
    except Exception as e:
        logger.warning(f"Не удалось удалить сообщение {message_id}: {e}")


def schedule_delete(context: ContextTypes.DEFAULT_TYPE, chat_id: int, message_id: int):
    """Запланировать удаление сообщения бота через 15 минут."""
    asyncio.create_task(
        delete_message_later(context, chat_id, message_id, DELETE_AFTER_SECONDS)
    )


# ─────────────────────────── commands ───────────────────────────

async def cmd_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = (
        "👋 *Финансовый бот / Moliya boti*\n\n"
        "Я автоматически записываю финансовые операции группы в Google Sheets.\n"
        "Я guruhning moliyaviy operatsiyalarini Google Sheets'ga yozaman.\n\n"
        "Используйте /help для просмотра шаблонов.\n"
        "Shablonlarni ko'rish uchun /help dan foydalaning."
    )
    await update.message.reply_text(text, parse_mode="Markdown")


async def cmd_help(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = (
        "📋 *Шаблоны сообщений / Xabar shablonlari*\n\n"
        "━━━━━━ 🇷🇺 Русский ━━━━━━\n\n"
        "*Приход:*\n"
        "```\n"
        "Приход\n"
        "Сумма: 1200000\n"
        "Контрагент (кто заплатил): Artel\n"
        "Детали платежа (за что заплатил): Оплата за разработку сайта\n"
        "```\n\n"
        "*Расход:*\n"
        "```\n"
        "Расход\n"
        "Сумма: 350000\n"
        "Контрагент (кому заплатили): Meta Ads\n"
        "Детали платежа (за что заплатили): Facebook реклама\n"
        "```\n\n"
        "━━━━━━ 🇺🇿 O'zbek ━━━━━━\n\n"
        "*Kirim:*\n"
        "```\n"
        "Kirim\n"
        "Summa: 1200000\n"
        "Kontragent (kim to'ladi): Artel\n"
        "To'lov tafsilotlari (nima uchun to'ladi): Sayt ishlab chiqish uchun to'lov\n"
        "```\n\n"
        "*Chiqim:*\n"
        "```\n"
        "Chiqim\n"
        "Summa: 350000\n"
        "Kontragent (kimga to'landi): Meta Ads\n"
        "To'lov tafsilotlari (nima uchun to'ladi): Facebook reklama\n"
        "```"
    )
    await update.message.reply_text(text, parse_mode="Markdown")


# ─────────────────────────── message handler ───────────────────────────

async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработка нового сообщения."""
    message = update.message
    if not message or not message.text:
        return

    result = parse_message(message)

    if result["success"]:
        try:
            sheets.add_row(result["data"])
            reply = await message.reply_text(
                "✅ Операция обработана\n✅ Operatsiya qayta ishlandi"
            )
            schedule_delete(context, message.chat_id, reply.message_id)
        except Exception as e:
            logger.error(f"Ошибка записи в Sheets: {e}")
            await message.reply_text(
                f"❌ Не удалось сохранить данные\n"
                f"Причина: ошибка подключения к Google Sheets\n\n"
                f"❌ Ma'lumotlarni saqlab bo'lmadi\n"
                f"Sabab: Google Sheets ulanish xatosi"
            )
    else:
        # Не соответствует шаблону — молчим (не все сообщения — операции)
        if result.get("is_finance_attempt"):
            await message.reply_text(
                f"❌ Не удалось обработать сообщение\n"
                f"Причина: {result['error']}\n\n"
                f"❌ Xabarni qayta ishlab bo'lmadi\n"
                f"Sabab: {result['error_uz']}"
            )


async def handle_edited_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработка отредактированного сообщения."""
    message = update.edited_message
    if not message or not message.text:
        return

    result = parse_message(message)

    if result["success"]:
        try:
            existed = sheets.update_or_add_row(result["data"])
            action = "обновлена" if existed else "обработана"
            reply = await message.reply_text(
                f"✅ Операция {action}\n✅ Operatsiya qayta ishlandi"
            )
            schedule_delete(context, message.chat_id, reply.message_id)
        except Exception as e:
            logger.error(f"Ошибка обновления в Sheets: {e}")
            await message.reply_text(
                "❌ Не удалось обновить данные\n"
                "❌ Ma'lumotlarni yangilab bo'lmadi"
            )
    else:
        if result.get("is_finance_attempt"):
            await message.reply_text(
                f"❌ Не удалось обработать исправленное сообщение\n"
                f"Причина: {result['error']}\n\n"
                f"❌ Tahrirlangan xabarni qayta ishlab bo'lmadi\n"
                f"Sabab: {result['error_uz']}"
            )


# ─────────────────────────── main ───────────────────────────

def main():
    app = Application.builder().token(BOT_TOKEN).build()

    app.add_handler(CommandHandler("start", cmd_start))
    app.add_handler(CommandHandler("help", cmd_help))

    app.add_handler(
        MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message)
    )
    app.add_handler(
        MessageHandler(filters.UpdateType.EDITED_MESSAGE & filters.TEXT, handle_edited_message)
    )

    logger.info("Бот запущен...")
    app.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()
