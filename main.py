
import asyncio
from aiogram import Bot, Dispatcher, F
from aiogram.types import (
    Message, CallbackQuery, ReplyKeyboardMarkup,
    KeyboardButton, InlineKeyboardMarkup, InlineKeyboardButton,
    LabeledPrice, PreCheckoutQuery
)
from aiogram.filters import CommandStart
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.context import FSMContext
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode

from config import BOT_TOKEN, ADMIN_ID
from database import (
    init_db, add_user, get_balance, add_balance
)

bot = Bot(
    token=BOT_TOKEN,
    default=DefaultBotProperties(parse_mode=ParseMode.HTML)
)
dp = Dispatcher()

# Главное меню
main_menu = ReplyKeyboardMarkup(
    keyboard=[
        [KeyboardButton(text="Открыть рулетку")],
        [KeyboardButton(text="Пополнить баланс")],
        [KeyboardButton(text="Поддержка")],
        [KeyboardButton(text="Сообщества")]
    ],
    resize_keyboard=True
)

# Состояния
class UserStates(StatesGroup):
    support = State()
    custom_stars = State()

class AdminStates(StatesGroup):
    message_id = State()
    message_text = State()
    reply_id = State()
    reply_text = State()

# Клавиатуры
def back_menu():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="Назад в меню", callback_data="menu")]
    ])

def payment_menu(amount):
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="Оплатить", callback_data=f"pay:{amount}")],
        [InlineKeyboardButton(text="Изменить сумму", callback_data="stars")],
        [InlineKeyboardButton(text="Назад в меню", callback_data="menu")]
    ])

def support_admin_keyboard(user_id):
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="Принять и начать чат", callback_data=f"accept:{user_id}")],
        [InlineKeyboardButton(text="Отказ по причине", callback_data=f"reject_reason:{user_id}")],
        [InlineKeyboardButton(text="Отказ без причины", callback_data=f"reject:{user_id}")],
        [InlineKeyboardButton(text="Заблокировать человека в боте", callback_data=f"block:{user_id}")],
        [InlineKeyboardButton(text="Обратно в меню", callback_data="admin")]
    ])

def stars_keyboard():
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="25 ⭐", callback_data="amount:25"),
            InlineKeyboardButton(text="50 ⭐", callback_data="amount:50")
        ],
        [
            InlineKeyboardButton(text="150 ⭐", callback_data="amount:150"),
            InlineKeyboardButton(text="300 ⭐", callback_data="amount:300")
        ],
        [InlineKeyboardButton(text="Ввести своё количество", callback_data="custom_stars")],
        [InlineKeyboardButton(text="Назад в меню", callback_data="menu")]
    ])

# Запуск
@dp.message(CommandStart())
async def start(message: Message):
    await add_user(message.from_user.id)
    await message.answer(
        "🎁 Добро пожаловать в LendyGift!\n\n"
        "💎 Открывайте NFT-кейсы, испытывайте удачу и пополняйте "
        "свою коллекцию уникальными цифровыми подарками!\n\n"
        "🍀 Желаем удачных открытий!",
        reply_markup=main_menu
    )

# Возврат в меню
@dp.callback_query(F.data == "menu")
async def menu_callback(callback: CallbackQuery, state: FSMContext):
    await state.clear()
    await callback.message.answer("Главное меню:", reply_markup=main_menu)
    await callback.answer()

# Рулетка
@dp.message(F.text == "Открыть рулетку")
async def roulette(message: Message):
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(
            text="Открыть рулетку",
            url="https://t.me/LendyGift_bot/grok"
        )]
    ])
    await message.answer("🎰 Открывайте рулетку LendyGift!", reply_markup=keyboard)

# Сообщества
@dp.message(F.text == "Сообщества")
async def communities(message: Message):
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(
            text="Перейти в сообщество",
            url="https://t.me/LendyGift"
        )],
        [InlineKeyboardButton(text="Назад в меню", callback_data="menu")]
    ])
    await message.answer(
        "💎 Присоединяйтесь к сообществу LendyGift!",
        reply_markup=keyboard
    )

# Баланс
@dp.message(F.text == "Пополнить баланс")
async def deposit(message: Message):
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="Telegram Stars", callback_data="stars")],
        [InlineKeyboardButton(text="Gift / Подарок", callback_data="gift")],
        [InlineKeyboardButton(text="Назад в меню", callback_data="menu")]
    ])
    await message.answer(
        "💎 Пополнение внутреннего баланса LendyGift.\n\n"
        "Выберите способ пополнения:",
        reply_markup=keyboard
    )

# Выбор Stars
@dp.callback_query(F.data == "stars")
async def stars(callback: CallbackQuery):
    await callback.message.answer(
        "⭐ Выберите количество Telegram Stars.\n"
        "Минимум: 25 Stars. Максимум: 5000 Stars.",
        reply_markup=stars_keyboard()
    )
    await callback.answer()

# Выбор суммы
@dp.callback_query(F.data.startswith("amount:"))
async def choose_amount(callback: CallbackQuery):
    amount = int(callback.data.split(":")[1])
    await show_payment(callback.message, amount)
    await callback.answer()

async def show_payment(message, amount):
    gram = amount * 0.014
    keyboard = payment_menu(amount)
    await message.answer(
        "Подтверждение пополнения\n\n"
        f"⭐ Вы выбрали пополнение на {amount} Telegram Stars.\n"
        f"На ваш баланс поступит {gram:.2f} Gram.\n\n"
        "💎 Проверьте выбранную сумму и подтвердите пополнение.",
        reply_markup=keyboard
    )

# Своя сумма
@dp.callback_query(F.data == "custom_stars")
async def custom_stars(callback: CallbackQuery, state: FSMContext):
    await state.set_state(UserStates.custom_stars)
    await callback.message.answer("Введите количество Stars от 25 до 5000:")
    await callback.answer()

@dp.message(UserStates.custom_stars)
async def custom_amount(message: Message, state: FSMContext):
    try:
        amount = int(message.text)
        if not 25 <= amount <= 5000:
            raise ValueError
    except (ValueError, TypeError):
        await message.answer("Введите целое число от 25 до 5000.")
        return
    await state.clear()
    await show_payment(message, amount)

# Создание реального счёта Telegram Stars
@dp.callback_query(F.data.startswith("pay:"))
async def pay(callback: CallbackQuery):
    amount = int(callback.data.split(":")[1])
    if not 25 <= amount <= 5000:
        await callback.answer("Недопустимая сумма", show_alert=True)
        return

    await bot.send_invoice(
        chat_id=callback.from_user.id,
        title="Пополнение LendyGift",
        description=f"Пополнение баланса на {amount} Telegram Stars",
        payload=f"deposit:{callback.from_user.id}:{amount}",
        currency="XTR",
        prices=[LabeledPrice(label="Telegram Stars", amount=amount)]
    )
    await callback.answer()

# Подтверждение платежа Telegram
@dp.pre_checkout_query()
async def pre_checkout(query: PreCheckoutQuery):
    await query.answer(ok=True)

@dp.message(F.successful_payment)
async def successful_payment(message: Message):
    payment = message.successful_payment
    payload = payment.invoice_payload.split(":")
    if len(payload) != 3 or payload[0] != "deposit":
        return

    user_id = int(payload[1])
    amount = int(payload[2])

    if user_id != message.from_user.id:
        return
    if payment.currency != "XTR" or payment.total_amount != amount:
        return

    gram = amount * 0.014
    await add_user(user_id)
    await add_balance(user_id, gram, "telegram_stars")

    await message.answer(
        "⏳ Платёж успешно получен!\n\n"
        f"💎 На ваш баланс LendyGift зачислено {gram:.2f} Gram.\n\n"
        "❓ Не пришла валюта? Напишите в поддержку.",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [
                InlineKeyboardButton(text="Поддержка", callback_data="support"),
                InlineKeyboardButton(text="История", callback_data="history")
            ],
            [InlineKeyboardButton(text="Назад в меню", callback_data="menu")]
        ])
    )

# Поддержка
@dp.message(F.text == "Поддержка")
async def support(message: Message, state: FSMContext):
    await state.set_state(UserStates.support)
    await message.answer("✉️ Напишите ваше сообщение для поддержки:")

@dp.callback_query(F.data == "support")
async def support_callback(callback: CallbackQuery, state: FSMContext):
    await state.set_state(UserStates.support)
    await callback.message.answer("✉️ Напишите ваше сообщение для поддержки:")
    await callback.answer()

@dp.message(UserStates.support)
async def support_message(message: Message, state: FSMContext):
    await state.clear()
    user = message.from_user
    username = f"@{user.username}" if user.username else "нет username"

    await bot.send_message(
        ADMIN_ID,
        f"📩 Новое обращение в поддержку\n\n"
        f"Дата: {message.date}\n"
        f"ID: <code>{user.id}</code>\n"
        f"Пользователь: {username}\n\n"
        f"Сообщение:\n{message.text or '[не текстовое сообщение]'}",
        reply_markup=support_admin_keyboard(user.id)
    )
    await message.answer("✅ Ваше обращение отправлено в поддержку.", reply_markup=main_menu)

# Админ-панель
@dp.message(F.text == "/admin")
async def admin_panel(message: Message):
    if message.from_user.id != ADMIN_ID:
        return

    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="Статистика", callback_data="stats")],
        [InlineKeyboardButton(text="Пользователи", callback_data="users")],
        [InlineKeyboardButton(text="Баланс пользователей", callback_data="balances")],
        [InlineKeyboardButton(text="История платежей", callback_data="history")],
        [InlineKeyboardButton(text="NFT-подарки", callback_data="gifts")],
        [InlineKeyboardButton(text="Управление рулеткой", callback_data="roulette_admin")],
        [InlineKeyboardButton(text="Обращения поддержки", callback_data="tickets")],
        [InlineKeyboardButton(text="Рассылка", callback_data="broadcast")],
        [InlineKeyboardButton(text="Написать пользователю", callback_data="send_user")],
        [InlineKeyboardButton(text="Заблокированные", callback_data="blocked")],
        [InlineKeyboardButton(text="Настройки бота", callback_data="settings")],
        [InlineKeyboardButton(text="В меню", callback_data="menu")]
    ])
    await message.answer("⚙️ Админ-панель LendyGift", reply_markup=keyboard)

@dp.callback_query(F.data == "admin")
async def admin_callback(callback: CallbackQuery):
    if callback.from_user.id != ADMIN_ID:
        await callback.answer("Нет доступа", show_alert=True)
        return
    await callback.message.answer("Админ-панель: отправьте /admin")
    await callback.answer()

@dp.callback_query(F.data.startswith("accept:"))
async def accept_support(callback: CallbackQuery):
    if callback.from_user.id != ADMIN_ID:
        return
    user_id = int(callback.data.split(":")[1])
    await callback.message.answer(f"Чат с пользователем {user_id} принят. Для ответа используйте /reply {user_id}")
    await callback.answer("Обращение принято")

@dp.callback_query(F.data.startswith("reject:"))
async def reject_support(callback: CallbackQuery):
    if callback.from_user.id != ADMIN_ID:
        return
    user_id = int(callback.data.split(":")[1])
    await bot.send_message(user_id, "Ваше обращение отклонено.")
    await callback.answer("Отказ отправлен")

@dp.callback_query(F.data.startswith("block:"))
async def block_support(callback: CallbackQuery):
    if callback.from_user.id != ADMIN_ID:
        return
    user_id = int(callback.data.split(":")[1])
    import aiosqlite
    async with aiosqlite.connect("lendygift.db") as db:
        await db.execute("UPDATE users SET blocked=1 WHERE user_id=?", (user_id,))
        await db.commit()
    await bot.send_message(user_id, "Вы заблокированы в боте.")
    await callback.answer("Пользователь заблокирован")

# История
@dp.callback_query(F.data == "history")
async def history(callback: CallbackQuery):
    if callback.from_user.id == ADMIN_ID:
        await callback.message.answer("История платежей доступна в базе данных.")
    else:
        await callback.message.answer("История ваших операций пока пуста.")
    await callback.answer()

# Подарки
@dp.callback_query(F.data == "gift")
async def gift(callback: CallbackQuery):
    await callback.message.answer(
        "🎁 Оценка NFT-подарка\n\n"
        "Введите название NFT-подарка для оценки."
    )
    await callback.answer()

# Прочие разделы панели
@dp.callback_query(F.data.in_({
    "stats", "users", "balances", "gifts",
    "roulette_admin", "tickets", "broadcast",
    "send_user", "blocked", "settings"
}))
async def admin_sections(callback: CallbackQuery):
    if callback.from_user.id != ADMIN_ID:
        await callback.answer("Нет доступа", show_alert=True)
        return
    await callback.answer("Этот раздел будет добавлен в следующем обновлении.", show_alert=True)

# Ответ пользователю
@dp.message(F.text.startswith("/reply"))
async def reply_command(message: Message, state: FSMContext):
    if message.from_user.id != ADMIN_ID:
        return
    parts = message.text.split(maxsplit=1)
    if len(parts) != 2 or not parts[1].isdigit():
        await message.answer("Использование: /reply TELEGRAM_ID")
        return
    await state.update_data(reply_id=int(parts[1]))
    await state.set_state(AdminStates.reply_text)
    await message.answer("Введите текст ответа пользователю:")

@dp.message(AdminStates.reply_text)
async def reply_text(message: Message, state: FSMContext):
    if message.from_user.id != ADMIN_ID:
        return
    data = await state.get_data()
    await bot.send_message(data["reply_id"], message.text)
    await state.clear()
    await message.answer("Ответ отправлен.")

async def main():
    await init_db()
    print("LendyGift запущен")
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
