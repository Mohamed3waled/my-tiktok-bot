import os
import asyncio
import yt_dlp
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, MessageHandler, filters, ContextTypes, CallbackQueryHandler
from flask import Flask
from threading import Thread

# ================= الإعدادات =================
TOKEN = '7922463036:AAHiBZLDJNld7VIj00J5QvwWreaV_F3zXas'
FACEBOOK_URL = 'https://www.facebook.com/share/1G5T8Cu3V7/' # رابط صفحتك على فيسبوك
# =============================================

# --- إعدادات السيرفر الوهمي (Flask) عشان البوت ماينامش على Render ---
app_web = Flask('')

@app_web.route('/')
def home():
    return "البوت يعمل بنجاح ومستيقظ! 🚀"

def run_web():
    port = int(os.environ.get("PORT", 8080))
    app_web.run(host='0.0.0.0', port=port)

def keep_alive():
    t = Thread(target=run_web)
    t.start()
# --------------------------------------------------------

# قاعدة بيانات مصغرة في الذاكرة
user_stats = {}        # لتسجيل عدد التحميلات
verified_users = set() # قائمة المستخدمين الموثقين للأبد

# وظيفة استلام الرابط وتحميل الفيديو
async def download_video(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.message.chat_id
    url = update.message.text

    # 1. التحقق: هل المستخدم ده "موثق" (عمل متابعة قبل كده)؟
    if user_id in verified_users:
        pass # كمل تحميل بدون قيود
    else:
        # 2. لو مش موثق، نشوف حمل كام مرة
        count = user_stats.get(user_id, 0)
        
        # لو حمل فيديوهين، نوقفه ونطلب المتابعة
        if count >= 2:
            keyboard = [
                [InlineKeyboardButton("🔗 ادعمني بمتابعة صفحة الفيسبوك", url=FACEBOOK_URL)],
                [InlineKeyboardButton("✅ تابعت الصفحة، افتح التحميل للأبد", callback_data='unlock')]
            ]
            reply_markup = InlineKeyboardMarkup(keyboard)
            await update.message.reply_text(
                "⚠️ لقد استنفدت رصيدك المجاني (فيديوهين).\nلطفاً ادعمني بمتابعة صفحتي على فيسبوك، وبعدها سيتم فتح التحميل لك مجاناً للأبد!",
                reply_markup=reply_markup
            )
            return

        # 3. لو لسه محملش فيديوهين، نزود العداد ونسمحله يحمل
        user_stats[user_id] = count + 1

    # --- بداية التحميل ---
    if "tiktok.com" in url:
        sent_msg = await update.message.reply_text("⏳ جاري التحميل بدون علامة مائية...")
        file_path = f"video_{user_id}.mp4"
        
        ydl_opts = {
            'format': 'bestvideo[ext=mp4]+bestaudio[ext=m4a]/best[ext=mp4]/best',
            'outtmpl': file_path,
            'quiet': True,
            'no_warnings': True,
            'user_agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
        }
        
        try:
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                ydl.download([url])
            
            with open(file_path, 'rb') as video:
                await update.message.reply_video(video=video, caption="✅ تم التحميل بنجاح!")
            
            os.remove(file_path)
            await sent_msg.delete()
            
        except Exception as e:
            await sent_msg.edit_text("❌ حدث خطأ أثناء التحميل. تأكد من الرابط أو حاول لاحقاً.")
    else:
        await update.message.reply_text("⚠️ من فضلك أرسل رابط تيك توك صحيح.")

# وظيفة فتح القفل (الخدعة النفسية والتوثيق للأبد)
async def unlock_button(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    user_id = query.message.chat_id
    
    # 1. إظهار رسالة منبثقة لطيفة (Alert)
    await query.answer(
        text="❤️ دعمك لينا بمتابعة الصفحة هو اللي بيخلينا نكمل ونطور البوت عشانك.. شكراً ليك مقدماً!", 
        show_alert=True
    )
    
    # 2. رسالة التحقق الوهمية
    await query.edit_message_text("⏳ جاري التحقق من متابعتك لصفحة الفيسبوك...")
    
    # 3. تأخير وهمي لمدة 3 ثواني
    await asyncio.sleep(3)
    
    # 4. إضافة المستخدم لقائمة الموثقين للأبد
    verified_users.add(user_id)
    await query.edit_message_text("✅ تم التحقق بنجاح! البوت دلوقتي مفتوح ليك للأبد تقدر تحمل براحتك بدون أي قيود.")

if __name__ == '__main__':
    # تشغيل السيرفر الوهمي
    keep_alive()
    
    # تشغيل البوت
    app = Application.builder().token(TOKEN).build()
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, download_video))
    app.add_handler(CallbackQueryHandler(unlock_button, pattern='unlock'))
    
    print("🚀 البوت يعمل الآن بنظام فيسبوك ومجهز للاستضافة...")
    app.run_polling()