import asyncio
import logging
from config import Config

# Настройка логирования
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

async def send_broadcast():
    """Отправляет рассылку всем администраторам"""
    from telegram import Bot
    
    # Текст рассылки (измените на нужный)
    message_text = """
📢 ВАЖНОЕ УВЕДОМЛЕНИЕ

Дорогие администраторы!

Это тестовая рассылка от бота. 
Все системы работают в штатном режиме.
Ведется работа по уничтожению проблем на сайте, а так-же идет работа полным ходом над новой версией!!
Уже скоро начнут работать фильтры и появятся красивые картинки, чтобы вы заходили и не удивлялись с проблем, а веселились
ведь работа нужна ради денег, а деньги нужны чтоб выживать. А живем мы ради интереса.
Всем хорошего дня :)
С уважением,
Ваш бот 🤖
    """
    
    # Создаем бота
    bot = Bot(token=Config.BOT_TOKEN)
    
    # Отправляем всем администраторам
    sent_count = 0
    for admin_id in Config.ADMIN_ID:
        try:
            await bot.send_message(
                chat_id=admin_id,
                text=message_text
            )
            print(f"✅ Сообщение отправлено администратору {admin_id}")
            sent_count += 1
        except Exception as e:
            print(f"❌ Ошибка отправки администратору {admin_id}: {e}")
    
    print(f"\n📊 Итог: отправлено {sent_count}/{len(Config.ADMIN_ID)} администраторам")
    
    # Закрываем сессию
    await bot.close()

if __name__ == "__main__":
    asyncio.run(send_broadcast())
