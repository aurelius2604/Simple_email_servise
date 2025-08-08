import asyncio
import aiosmtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

async def send_test_email():
    """Асинхронная функция для отправки тестового email на локальный SMTP сервер"""
    
    # Настройки SMTP сервера
    smtp_server = "127.0.0.1"
    smtp_port = 1025
    
    # Создаем сообщение
    msg = MIMEMultipart()
    msg['From'] = "test@example.com"
    msg['To'] = "user@localhost"
    msg['Subject'] = "Тестовое сообщение от Python SMTP клиента (Async)"
    
    # Добавляем тело сообщения
    body = """
    Это тестовое сообщение, отправленное на локальный SMTP сервер.
    
    Содержимое сообщения:
    - Строка 1
    - Строка 2
    - Строка 3
    
    С уважением,
    Тестовый клиент (Async)
    """
    
    msg.attach(MIMEText(body, 'plain', 'utf-8'))
    
    try:
        # Подключаемся к SMTP серверу асинхронно
        print(f"Подключение к SMTP серверу {smtp_server}:{smtp_port}...")
        
        # Отправляем сообщение асинхронно
        print("Отправка сообщения...")
        await aiosmtplib.send(
            msg,
            hostname=smtp_server,
            port=smtp_port,
            use_tls=False
        )
        
        print("Сообщение успешно отправлено!")
        
    except Exception as e:
        print(f"Ошибка при отправке сообщения: {e}")

async def send_multiple_emails(count=3):
    """Отправляет несколько тестовых сообщений асинхронно"""
    tasks = []
    for i in range(count):
        task = asyncio.create_task(send_test_email_with_delay(i + 1))
        tasks.append(task)
    
    print(f"Отправка {count} сообщений...")
    await asyncio.gather(*tasks)
    print("Все сообщения отправлены!")

async def send_test_email_with_delay(email_num):
    """Отправляет тестовое сообщение с задержкой"""
    await asyncio.sleep(email_num * 0.5)  # Небольшая задержка между сообщениями
    
    # Настройки SMTP сервера
    smtp_server = "127.0.0.1"
    smtp_port = 1025
    
    # Создаем сообщение
    msg = MIMEMultipart()
    msg['From'] = f"test{email_num}@example.com"
    msg['To'] = "user@localhost"
    msg['Subject'] = f"Тестовое сообщение #{email_num} (Async)"
    
    # Добавляем тело сообщения
    body = f"""
    Это тестовое сообщение #{email_num}, отправленное на локальный SMTP сервер.
    
    Содержимое сообщения:
    - Сообщение номер {email_num}
    - Отправлено асинхронно
    - Время: {asyncio.get_event_loop().time()}
    
    С уважением,
    Тестовый клиент (Async)
    """
    
    msg.attach(MIMEText(body, 'plain', 'utf-8'))
    
    try:
        await aiosmtplib.send(
            msg,
            hostname=smtp_server,
            port=smtp_port,
            use_tls=False
        )
        print(f"Сообщение #{email_num} отправлено!")
        
    except Exception as e:
        print(f"Ошибка при отправке сообщения #{email_num}: {e}")

async def main():
    """Основная асинхронная функция"""
    print("Выберите режим:")
    print("1. Отправить одно тестовое сообщение")
    print("2. Отправить несколько тестовых сообщений")
    
    try:
        choice = input("Введите выбор (1 или 2): ").strip()
        
        if choice == "2":
            count = int(input("Сколько сообщений отправить? (по умолчанию 3): ") or "3")
            await send_multiple_emails(count)
        else:
            await send_test_email()
            
    except KeyboardInterrupt:
        print("\nОперация прервана пользователем")
    except ValueError:
        print("Неверный ввод. Отправляю одно сообщение...")
        await send_test_email()

if __name__ == "__main__":
    asyncio.run(main())
