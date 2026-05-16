import asyncio
import logging
import random
import uuid

from aiogram.enums import ContentType
from aiogram.utils.keyboard import InlineKeyboardBuilder

from config import *

from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import Command
from aiogram.types import Message, Update, InlineKeyboardButton, InlineKeyboardMarkup, ReplyKeyboardMarkup, \
    ReplyKeyboardRemove

# BotManager by Sprite | Version: 1.0

# Инициализация
logging.basicConfig(format='%(asctime)s | %(name)s | %(levelname)s | %(message)s', level=logging.INFO)

# ! Подключение бота
bot = Bot(TOKEN)
dp = Dispatcher(TOKEN=bot)

async def main(): await dp.start_polling(bot)

# Переменные
users_flags = {}  # флаги пользователей
pending_messages = {}  # Хранилище с уникальными ID для избежания конфликтов

# Списки

# Class

# Функции
def add_flag(user_id, flag, var):
    users_flags[user_id] = {flag: var}

def get_flag(user_id, flag):
    return users_flags.get(user_id, {}).get(flag)

def is_admin(user_id: int) -> bool:
    return user_id in admins

# Callback обработчик
@dp.callback_query(F.data.startswith("send_"))
async def handle_callback(callback: types.CallbackQuery):
    action, message_uuid = callback.data.split("_")[1], callback.data.split("_")[2]

    pending_data = pending_messages.get(message_uuid)

    if not pending_data:
        await callback.answer("Сообщение устарело", show_alert=True)
        return

    user_info = f"👤 {pending_data['first_name']}"
    if pending_data.get('username'):
        user_info += f" @{pending_data['username']}"

    if action == "yes":
        try:
            caption = f"✨ <b>НОВОЕ СООБЩЕНИЕ</b> ✨\n\n👤 <b>Отправитель:</b> {user_info}\n🆔 <b>ID:</b> <code>{pending_data['user_id']}</code>"

            admin_keyboard = InlineKeyboardBuilder()
            admin_keyboard.row(
                InlineKeyboardButton(text="🗑 Удалить", callback_data=f"delete_{pending_data['user_id']}"),
                InlineKeyboardButton(text="💬 Ответить", callback_data=f"reply_{pending_data['user_id']}")
            )
            admin_keyboard.row(
                InlineKeyboardButton(text="🚫 Заблокировать", callback_data=f"ban_{pending_data['user_id']}"),
                InlineKeyboardButton(text="💭 Вести диалог", callback_data=f"dialog_{pending_data['user_id']}")
            )

            if pending_data['type'] == 'text':
                for admin_id in admins:
                    await bot.send_message(
                        admin_id,
                        f"{caption}\n\n💬 <b>Сообщение:</b>\n{pending_data['content']}",
                        reply_markup=admin_keyboard.as_markup(),
                        parse_mode='HTML'
                    )

            elif pending_data['type'] == 'photo':
                if pending_data.get('caption'):
                    caption += f"\n\n💬 <b>Подпись:</b>\n{pending_data['caption']}"
                for admin_id in admins:
                    await bot.send_photo(
                        admin_id,
                        photo=pending_data['content'],
                        caption=caption,
                        reply_markup=admin_keyboard.as_markup(),
                        parse_mode='HTML'
                    )

            elif pending_data['type'] == 'document':
                for admin_id in admins:
                    await bot.send_document(
                        admin_id,
                        document=pending_data['content'],
                        caption=caption,
                        reply_markup=admin_keyboard.as_markup(),
                        parse_mode='HTML'
                    )

            elif pending_data['type'] == 'video':
                if pending_data.get('caption'):
                    caption += f"\n\n💬 <b>Подпись:</b>\n{pending_data['caption']}"
                for admin_id in admins:
                    await bot.send_video(
                        admin_id,
                        video=pending_data['content'],
                        caption=caption,
                        reply_markup=admin_keyboard.as_markup(),
                        parse_mode='HTML'
                    )

            elif pending_data['type'] == 'audio':
                for admin_id in admins:
                    await bot.send_audio(
                        admin_id,
                        audio=pending_data['content'],
                        caption=caption,
                        reply_markup=admin_keyboard.as_markup(),
                        parse_mode='HTML'
                    )

            elif pending_data['type'] == 'voice':
                for admin_id in admins:
                    await bot.send_voice(
                        admin_id,
                        voice=pending_data['content'],
                        caption=caption,
                        reply_markup=admin_keyboard.as_markup(),
                        parse_mode='HTML'
                    )

            await callback.message.edit_text("✅ Сообщение отправлено владельцу!")

        except Exception as e:
            await callback.message.edit_text("❌ Ошибка при отправке сообщения")

    elif action == "no":
        await callback.message.edit_text("❌ Сообщение не отправлено")

    pending_messages.pop(message_uuid, None)
    await callback.answer()


@dp.callback_query(F.data.startswith("ban_"))
async def ban_user(callback: types.CallbackQuery):
    user_id = int(callback.data.split("_")[1])
    add_flag(user_id, 'ban', True)
    await callback.answer("Пользователь заблокирован")
    await callback.message.edit_reply_markup(reply_markup=None)
    await bot.send_message(user_id, "🚫 Вы были заблокированы в поддержке")


@dp.callback_query(F.data.startswith("delete_"))
async def delete_message(callback: types.CallbackQuery):
    await callback.message.delete()
    await callback.answer("Сообщение удалено")


@dp.callback_query(F.data.startswith("reply_"))
async def reply_to_user(callback: types.CallbackQuery):
    user_id = int(callback.data.split("_")[1])
    add_flag(callback.from_user.id, 'reply_to', user_id)
    await callback.answer("Введите ответ для пользователя")
    await callback.message.answer(f"💬 Введите ответ для пользователя {user_id}:")


@dp.callback_query(F.data.startswith("dialog_"))
async def start_dialog(callback: types.CallbackQuery):
    user_id = int(callback.data.split("_")[1])
    add_flag(callback.from_user.id, 'dialog_with', user_id)
    add_flag(user_id, 'dialog_with', callback.from_user.id)

    dialog_keyboard = ReplyKeyboardMarkup(
        keyboard=[[types.KeyboardButton(text="❌ Завершить диалог")]],
        resize_keyboard=True
    )

    await callback.answer("Диалог начат")
    await callback.message.answer(
        f"💭 Вы начали диалог с пользователем {user_id}\n\nТеперь все ваши сообщения будут отправляться ему.",
        reply_markup=dialog_keyboard
    )

    await bot.send_message(
        user_id,
        f"💭 Администратор начал диалог с вами\n\nТеперь все ваши сообщения будут отправляться администратору."
    )


# Команды
@dp.message(Command("start"))
async def start(message: Message):
    if get_flag(message.from_user.id, 'ban'):
        await message.answer("🚫 Вы заблокированы в поддержке")
        return

    sprite = random.randint(1, 5)
    if sprite == 2: await message.answer('Автор бота <a href="https://t.me/@Dexp0v">Sprite</a>. Спасибо за доверие 💙', parse_mode='html', disable_web_page_preview=True)

    await message.answer(
        f'<b>🤗 Привет, я бот менеджер такой личности как: {owner_name}. Напиши мне любое сообщение и я его отправлю администраторам.</b>\n\n'
        f'<blockquote>🤔 Обрати внимание на правила: \n\n{rules}</blockquote>\n\n'
        f'<blockquote>🤩 Чтобы администрация тебе быстрее ответила: \n\n{problem_formulation}</blockquote>',
        parse_mode='html')


@dp.message(Command("send"))
async def send_message_command(message: Message):
    if not is_admin(message.from_user.id):
        return

    try:
        parts = message.text.split(' ', 2)
        user_id = int(parts[1])
        text = parts[2]
        await bot.send_message(user_id, text)
        await message.answer("✅ Сообщение отправлено")
        sprite = random.randint(1, 5)
        if sprite == 2: await message.answer('Автор бота <a href="https://t.me/@Dexov">@Dexov</a>. Спасибо за доверие 💙',
                                             parse_mode='html',
                                             disable_web_page_preview=True)
        if sprite == 3: await bot.send_message(user_id, 'Автор бота <a href="https://t.me/@Dexov">@Dexov</a>. Спасибо за доверие 💙',
                                               parse_mode='html',
                                               disable_web_page_preview=True)
    except:
        await message.answer("❌ Используйте: /send [user_id] [текст]")


@dp.message(Command("unban"))
async def unban_user_command(message: Message):
    if not is_admin(message.from_user.id):
        return

    try:
        parts = message.text.split(' ', 1)
        user_id = int(parts[1])
        add_flag(user_id, 'ban', False)
        sprite = random.randint(1,5)
        if sprite == 2: await message.answer('Автор бота <a href="https://t.me/@Dexov">@Dexov</a>. Спасибо за доверие 💙',
                                             parse_mode='html',
                                             disable_web_page_preview=True)
        if sprite == 3: await bot.send_message(user_id,'Автор бота <a href="https://t.me/@Dexov">@Dexove</a>. Спасибо за доверие 💙',
                                            parse_mode='html',
                                            disable_web_page_preview=True)
        await message.answer("✅ Пользователь разблокирован")
        await bot.send_message(user_id, "✅ Вы были разблокированы в поддержке")
    except:
        await message.answer("❌ Используйте: /unban [user_id]")


# Обработчик сообщений
@dp.message(F.content_type.in_([ContentType.TEXT, ContentType.PHOTO, ContentType.DOCUMENT, ContentType.VIDEO, ContentType.AUDIO,ContentType.VOICE,
                                ContentType.STICKER, ContentType.ANIMATION]))
async def handle_all_messages(message: types.Message):
    if is_admin(message.from_user.id):
        if message.text == "❌ Завершить диалог":
            dialog_with = get_flag(message.from_user.id, 'dialog_with')
            if dialog_with:
                add_flag(message.from_user.id, 'dialog_with', None)
                add_flag(dialog_with, 'dialog_with', None)
                await message.answer("Диалог завершен", reply_markup=ReplyKeyboardRemove())
                await bot.send_message(dialog_with, "💭 Администратор завершил диалог")
            return

        dialog_with = get_flag(message.from_user.id, 'dialog_with')
        if dialog_with:
            if message.text:
                await bot.send_message(dialog_with, f"💬 <b>Сообщение от администратора:</b>\n\n{message.text}",
                                       parse_mode='HTML')
            elif message.photo:
                await bot.send_photo(dialog_with, message.photo[-1].file_id,
                                     caption=f"💬 <b>Сообщение от администратора:</b>\n\n{message.caption}" if message.caption else "💬 Сообщение от администратора",
                                     parse_mode='HTML')
            elif message.document:
                await bot.send_document(dialog_with, message.document.file_id,
                                        caption=f"💬 <b>Сообщение от администратора:</b>\n\n{message.caption}" if message.caption else "💬 Сообщение от администратора",
                                        parse_mode='HTML')
            elif message.video:
                await bot.send_video(dialog_with, message.video.file_id,
                                     caption=f"💬 <b>Сообщение от администратора:</b>\n\n{message.caption}" if message.caption else "💬 Сообщение от администратора",
                                     parse_mode='HTML')
            elif message.audio:
                await bot.send_audio(dialog_with, message.audio.file_id,
                                     caption=f"💬 <b>Сообщение от администратора:</b>\n\n{message.caption}" if message.caption else "💬 Сообщение от администратора",
                                     parse_mode='HTML')
            elif message.voice:
                await bot.send_voice(dialog_with, message.voice.file_id, caption="💬 Сообщение от администратора",
                                     parse_mode='HTML')
            elif message.sticker:
                await bot.send_sticker(dialog_with, message.sticker.file_id)
            elif message.animation:
                await bot.send_animation(dialog_with, message.animation.file_id,
                                         caption=f"💬 <b>Сообщение от администратора:</b>\n\n{message.caption}" if message.caption else "💬 Сообщение от администратора",
                                         parse_mode='HTML')

            await message.answer("✅ Сообщение отправлено в диалог")
            return

        reply_to = get_flag(message.from_user.id, 'reply_to')
        if reply_to:
            if message.text:
                await bot.send_message(reply_to, f"💬 <b>Ответ от администрации:</b>\n\n{message.text}",
                                       parse_mode='HTML')
            elif message.photo:
                await bot.send_photo(reply_to, message.photo[-1].file_id,
                                     caption=f"💬 <b>Ответ от администрации:</b>\n\n{message.caption}" if message.caption else "💬 Ответ от администрации",
                                     parse_mode='HTML')
            elif message.document:
                await bot.send_document(reply_to, message.document.file_id,
                                        caption=f"💬 <b>Ответ от администрации:</b>\n\n{message.caption}" if message.caption else "💬 Ответ от администрации",
                                        parse_mode='HTML')
            elif message.video:
                await bot.send_video(reply_to, message.video.file_id,
                                     caption=f"💬 <b>Ответ от администрации:</b>\n\n{message.caption}" if message.caption else "💬 Ответ от администрации",
                                     parse_mode='HTML')
            elif message.audio:
                await bot.send_audio(reply_to, message.audio.file_id,
                                     caption=f"💬 <b>Ответ от администрации:</b>\n\n{message.caption}" if message.caption else "💬 Ответ от администрации",
                                     parse_mode='HTML')
            elif message.voice:
                await bot.send_voice(reply_to, message.voice.file_id, caption="💬 Ответ от администрации",
                                     parse_mode='HTML')
            elif message.sticker:
                await bot.send_sticker(reply_to, message.sticker.file_id)
            elif message.animation:
                await bot.send_animation(reply_to, message.animation.file_id,
                                         caption=f"💬 <b>Ответ от администрации:</b>\n\n{message.caption}" if message.caption else "💬 Ответ от администрации",
                                         parse_mode='HTML')

            await message.answer("✅ Ответ отправлен")
            add_flag(message.from_user.id, 'reply_to', None)
        return

    if get_flag(message.from_user.id, 'ban'):
        await message.answer("🚫 Вы заблокированы в поддержке")
        return

    dialog_with = get_flag(message.from_user.id, 'dialog_with')
    if dialog_with:
        if message.text:
            await bot.send_message(dialog_with, f"💬 <b>Сообщение от пользователя:</b>\n\n{message.text}",
                                   parse_mode='HTML')
        elif message.photo:
            await bot.send_photo(dialog_with, message.photo[-1].file_id,
                                 caption=f"💬 <b>Сообщение от пользователя:</b>\n\n{message.caption}" if message.caption else "💬 Сообщение от пользователя",
                                 parse_mode='HTML')
        elif message.document:
            await bot.send_document(dialog_with, message.document.file_id,
                                    caption=f"💬 <b>Сообщение от пользователя:</b>\n\n{message.caption}" if message.caption else "💬 Сообщение от пользователя",
                                    parse_mode='HTML')
        elif message.video:
            await bot.send_video(dialog_with, message.video.file_id,
                                 caption=f"💬 <b>Сообщение от пользователя:</b>\n\n{message.caption}" if message.caption else "💬 Сообщение от пользователя",
                                 parse_mode='HTML')
        elif message.audio:
            await bot.send_audio(dialog_with, message.audio.file_id,
                                 caption=f"💬 <b>Сообщение от пользователя:</b>\n\n{message.caption}" if message.caption else "💬 Сообщение от пользователя",
                                 parse_mode='HTML')
        elif message.voice:
            await bot.send_voice(dialog_with, message.voice.file_id, caption="💬 Сообщение от пользователя",
                                 parse_mode='HTML')
        elif message.sticker:
            await bot.send_sticker(dialog_with, message.sticker.file_id)
        elif message.animation:
            await bot.send_animation(dialog_with, message.animation.file_id,
                                     caption=f"💬 <b>Сообщение от пользователя:</b>\n\n{message.caption}" if message.caption else "💬 Сообщение от пользователя",
                                     parse_mode='HTML')
        return

    message_uuid = str(uuid.uuid4())

    pending_data = {
        'user_id': message.from_user.id,
        'username': message.from_user.username,
        'first_name': message.from_user.first_name,
        'message_id': message.message_id
    }

    preview = ""

    if message.text:
        pending_data.update({
            'type': 'text',
            'content': message.text
        })
        preview = f"📝 {message.text[:200]}" + ("..." if len(message.text) > 200 else "")

    elif message.photo:
        pending_data.update({
            'type': 'photo',
            'content': message.photo[-1].file_id,
            'caption': message.caption
        })
        preview = "🖼 Фото" + (f" с подписью: {message.caption}" if message.caption else "")

    elif message.document:
        pending_data.update({
            'type': 'document',
            'content': message.document.file_id,
            'filename': message.document.file_name
        })
        preview = f"📎 Документ: {message.document.file_name}"

    elif message.video:
        pending_data.update({
            'type': 'video',
            'content': message.video.file_id,
            'caption': message.caption
        })
        preview = "🎥 Видео" + (f" с подписью: {message.caption}" if message.caption else "")

    elif message.audio:
        pending_data.update({
            'type': 'audio',
            'content': message.audio.file_id,
            'title': message.audio.title
        })
        preview = "🎵 Аудио" + (f": {message.audio.title}" if message.audio.title else "")

    elif message.voice:
        pending_data.update({
            'type': 'voice',
            'content': message.voice.file_id
        })
        preview = "🎤 Голосовое сообщение"

    else:
        await message.answer("❌ Этот тип сообщения не поддерживается")
        return

    pending_messages[message_uuid] = pending_data

    builder = InlineKeyboardBuilder()
    builder.row(
        InlineKeyboardButton(text="✅ Отправить", callback_data=f"send_yes_{message_uuid}"),
        InlineKeyboardButton(text="❌ Отменить", callback_data=f"send_no_{message_uuid}")
    )

    await message.answer(
        f"Отправить это сообщение владельцу?\n\n{preview}",
        reply_markup=builder.as_markup()
    )


if __name__ == '__main__':
    print("""
    ╔══════════════════════════════════════════════╗
    ║              @Dexov                          ║
    ║             t.me/@Dexov                      ║
    ╚══════════════════════════════════════════════╝
    """)
    asyncio.run(main())