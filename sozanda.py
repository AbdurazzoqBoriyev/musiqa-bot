import asyncio
import os
import static_ffmpeg  # 1. Kutubxonani chaqiramiz
from aiogram import Bot, Dispatcher, types, F
from shazamio import Shazam
from yt_dlp import YoutubeDL

# FFmpeg-ni avtomatik sozlash (bu buyruq hamma narsani tayyorlab beradi)
static_ffmpeg.add_paths()

TOKEN = "8624384825:AAGWOviHfRaG0E9r8SGXPyxbRLl5pQdQuLI"

bot = Bot(token=TOKEN)
dp = Dispatcher()
shazam = Shazam()

YDL_OPTIONS = {
    'format': 'bestaudio/best',
    'outtmpl': 'downloads/%(title)s.%(ext)s',
    'postprocessors': [{
        'key': 'FFmpegExtractAudio',
        'preferredcodec': 'mp3',
        'preferredquality': '192',
    }],
    'quiet': True,
    'noplaylist': True,
}

@dp.message(F.content_type.in_({'voice', 'audio', 'video', 'video_note'}))
async def identify_and_send(message: types.Message):
    status_msg = await message.answer("🔍 Musiqa tahlil qilinmoqda...")

    # Qaysi turdagi fayl kelganiga qarab ID olish
    content = getattr(message, message.content_type)
    file_id = content.file_id if not isinstance(content, list) else content[0].file_id

    file = await bot.get_file(file_id)
    temp_path = f"temp_{file_id}.mp3"
    await bot.download_file(file.file_path, temp_path)

    res = await shazam.recognize_song(temp_path)
    if os.path.exists(temp_path): os.remove(temp_path)

    if res.get('track'):
        track_title = f"{res['track']['subtitle']} - {res['track']['title']}"
        await status_msg.edit_text(f"✅ Topildi: {track_title}\n📥 Yuklab olinmoqda...")
        await download_and_send(message, track_title, status_msg)
    else:
        await status_msg.edit_text("❌ Musiqa topilmadi.")

@dp.message(F.text)
async def text_search(message: types.Message):
    if message.text.startswith('/start'):
        await message.answer("Salom! Menga qo'shiq nomi yozing yoki audio/video yuboring.")
        return
    status_msg = await message.answer(f"🔎 '{message.text}' qidirilmoqda...")
    await download_and_send(message, message.text, status_msg)

async def download_and_send(message, query, status_msg):
    try:
        with YoutubeDL(YDL_OPTIONS) as ydl:
            info = ydl.extract_info(f"ytsearch1:{query}", download=True)['entries'][0]
            # Fayl nomini olishda biroz ehtiyotkorlik
            file_name = ydl.prepare_filename(info)
            # yt-dlp mp3 ga o'girgandan keyin kengaytmani o'zgartirish
            base, _ = os.path.splitext(file_name)
            final_file = f"{base}.mp3"

            if os.path.exists(final_file):
                audio = types.FSInputFile(final_file)
                await message.answer_audio(audio, caption=f"🎵 {info['title']}")
                await status_msg.delete()
                os.remove(final_file)
            else:
                await status_msg.edit_text("⚠️ Faylni tayyorlashda xatolik.")
    except Exception as e:
        await status_msg.edit_text(f"⚠️ Topilmadi yoki xato: {str(e)}")

async def main():
    if not os.path.exists('downloads'): os.makedirs('downloads')
    print("Bot muvaffaqiyatli ishga tushdi!")
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())

import os
from aiohttp import web

# Render uchun kichik veb-server (uxlab qolmasligi uchun)
async def handle(request):
    return web.Response(text="Bot is running!")

app = web.Application()
app.router.add_get('/', handle)

async def start_web_server():
    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, '0.0.0.0', int(os.getenv('PORT', 8080)))
    await site.start()
