import asyncio
import email
import os
import aiosmtpd
from aiosmtpd.controller import Controller
from aiosmtpd.smtp import SMTP
import logging
from datetime import datetime
import re
import aiofiles
from loguru import logger
from email.header import decode_header


class MailService:
    """Обработчик сообщений для SMTP сервера"""
    
    def __init__(self):
        self.messages = []
        self.mailbox_dir = "mailbox"
        # Создаем папку mailbox если она не существует
        if not os.path.exists(self.mailbox_dir):
            os.makedirs(self.mailbox_dir)
            logger.info(f"Создана папка {self.mailbox_dir}")
    
    def _sanitize_filename(self, filename):
        """Очищает имя файла от недопустимых символов"""
        # Заменяем недопустимые символы на подчеркивания
        filename = re.sub(r'[<>:"/\\|?*]', '_', filename)
        # Убираем лишние пробелы и подчеркивания
        filename = re.sub(r'\s+', '_', filename)
        filename = re.sub(r'_+', '_', filename)
        return filename.strip('_')
    
    def _decode_header(self, header_value):
        """Декодирует MIME-encoded заголовки"""
        if not header_value:
            return 'Без_темы'
        
        try:
            # Декодируем заголовок
            decoded_parts = decode_header(header_value)
            decoded_string = ''
            
            for part, encoding in decoded_parts:
                if isinstance(part, bytes):
                    if encoding:
                        decoded_string += part.decode(encoding, errors='ignore')
                    else:
                        decoded_string += part.decode('utf-8', errors='ignore')
                else:
                    decoded_string += str(part)
            
            return decoded_string.strip()
        except Exception as e:
            logger.warning(f"Ошибка при декодировании заголовка '{header_value}': {e}")
            return str(header_value) if header_value else 'Без_темы'
    
    def _generate_filename(self, envelope, message):
        """Генерирует имя файла для сохранения сообщения"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        # Получаем тему сообщения с правильным декодированием
        subject = self._decode_header(message.get('subject'))
        subject = self._sanitize_filename(subject)
        
        # Получаем отправителя
        sender = envelope.mail_from or 'unknown'
        sender = self._sanitize_filename(sender.replace('@', '_at_'))
        
        # Ограничиваем длину имени файла
        if len(subject) > 50:
            subject = subject[:50]
        
        filename = f"{timestamp}_{sender}_{subject}.eml"
        return filename
    
    async def handle_RCPT(self, server, session, envelope, address, rcpt_options):
        """Обработка получателей"""
        if not address.endswith('@localhost'):
            return '550 not relaying to that domain'
        envelope.rcpt_tos.append(address)
        logger.info(f"Получатель добавлен: {address}")
        return '250 OK'
    
    async def handle_DATA(self, server, session, envelope):
        """Обработка данных сообщения"""
        try:
            # Парсим email сообщение
            message = email.message_from_bytes(envelope.content)
            
            # Декодируем тему сообщения
            decoded_subject = self._decode_header(message.get('subject'))
            
            # Сохраняем сообщение в память
            self.messages.append({
                'from': envelope.mail_from,
                'to': envelope.rcpt_tos,
                'subject': decoded_subject,
                'content': envelope.content.decode('utf-8', errors='ignore'),
                'message': message
            })
            
            # Сохраняем сообщение в файл .eml асинхронно
            filename = self._generate_filename(envelope, message)
            filepath = os.path.join(self.mailbox_dir, filename)
            
            try:
                async with aiofiles.open(filepath, 'wb') as f:
                    await f.write(envelope.content)
                logger.info(f"Сообщение сохранено в файл: {filepath}")
            except Exception as e:
                logger.error(f"Ошибка при сохранении файла {filepath}: {e}")
            
            logger.info(f"Получено сообщение от {envelope.mail_from} к {envelope.rcpt_tos}")
            logger.info(f"Тема: {decoded_subject}")
            
            # Выводим содержимое в консоль асинхронно
            await self._print_message_info(envelope, message, filepath, decoded_subject)
            
            return '250 Message accepted for delivery'
            
        except Exception as e:
            logger.error(f"Ошибка при обработке сообщения: {e}")
            return '500 Error processing message'
    
    async def _print_message_info(self, envelope, message, filepath, decoded_subject):
        """Асинхронно выводит информацию о сообщении в консоль"""
        print(f"\n{'='*50}")
        print(f"НОВОЕ СООБЩЕНИЕ")
        print(f"От: {envelope.mail_from}")
        print(f"Кому: {', '.join(envelope.rcpt_tos)}")
        print(f"Тема: {decoded_subject}")
        print(f"Сохранено в: {filepath}")
        print(f"{'='*50}")
        
        # Выводим тело сообщения
        if message.is_multipart():
            for part in message.walk():
                if part.get_content_type() == "text/plain":
                    content = part.get_payload(decode=True)
                    if content:
                        print(f"\nСодержимое:\n{content.decode('utf-8', errors='ignore')}")
                    break
        else:
            content = message.get_payload(decode=True)
            if content:
                print(f"\nСодержимое:\n{content.decode('utf-8', errors='ignore')}")
        print(f"{'='*50}\n")

async def main():
    """Основная функция для запуска SMTP сервера"""
    # Создаем обработчик сообщений
    handler = MailService()
    
    # Создаем контроллер сервера
    controller = Controller(
        handler,
        hostname='127.0.0.1',  # Локальный адрес
        port=1025,             # Порт для SMTP
        server_hostname='localhost'
    )
    
    # Запускаем сервер
    controller.start()
    
    logger.info("SMTP сервер запущен на 127.0.0.1:1025")
    logger.info("Для остановки нажмите Ctrl+C")
    
    try:
        # Держим сервер запущенным
        while True:
            await asyncio.sleep(1)
    except KeyboardInterrupt:
        logger.info("Остановка сервера...")
    finally:
        controller.stop()
        logger.info("Сервер остановлен")

if __name__ == "__main__":
    asyncio.run(main())
    