#!/usr/bin/env python3
"""
Скрипт для просмотра сохраненных сообщений из папки mailbox (Async)
"""

import os
import email
import asyncio
import aiofiles
from datetime import datetime
import argparse
from email.header import decode_header

def decode_header_value(header_value):
    """Декодирует MIME-encoded заголовки"""
    if not header_value:
        return 'Без темы'
    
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
        print(f"Ошибка при декодировании заголовка '{header_value}': {e}")
        return str(header_value) if header_value else 'Без темы'

async def list_messages(mailbox_dir="mailbox"):
    """Асинхронно выводит список всех сохраненных сообщений"""
    if not os.path.exists(mailbox_dir):
        print(f"Папка {mailbox_dir} не существует")
        return
    
    messages = []
    files = os.listdir(mailbox_dir)
    
    # Создаем задачи для асинхронного чтения файлов
    tasks = []
    for filename in files:
        if filename.endswith('.eml'):
            task = asyncio.create_task(read_message_info(mailbox_dir, filename))
            tasks.append(task)
    
    # Ждем завершения всех задач
    if tasks:
        results = await asyncio.gather(*tasks, return_exceptions=True)
        messages = [result for result in results if isinstance(result, dict)]
    
    if not messages:
        print("Сообщений не найдено")
        return
    
    # Сортируем по дате (новые сначала)
    messages.sort(key=lambda x: x['filename'], reverse=True)
    
    print(f"\nНайдено {len(messages)} сообщений в папке {mailbox_dir}:\n")
    print(f"{'№':<3} {'Дата/Время':<20} {'От':<25} {'Тема':<40} {'Размер':<10}")
    print("-" * 100)
    
    for i, msg in enumerate(messages, 1):
        # Извлекаем дату из имени файла
        try:
            date_str = msg['filename'][:15]  # YYYYMMDD_HHMMSS
            date_obj = datetime.strptime(date_str, "%Y%m%d_%H%M%S")
            date_display = date_obj.strftime("%Y-%m-%d %H:%M:%S")
        except:
            date_display = "Неизвестно"
        
        # Обрезаем длинные строки
        sender = msg['from'][:24] if len(msg['from']) > 24 else msg['from']
        subject = msg['subject'][:39] if len(msg['subject']) > 39 else msg['subject']
        
        size_kb = msg['size'] / 1024
        size_str = f"{size_kb:.1f}KB"
        
        print(f"{i:<3} {date_display:<20} {sender:<25} {subject:<40} {size_str:<10}")

async def read_message_info(mailbox_dir, filename):
    """Асинхронно читает информацию о сообщении из файла"""
    filepath = os.path.join(mailbox_dir, filename)
    try:
        async with aiofiles.open(filepath, 'rb') as f:
            content = await f.read()
        
        msg = email.message_from_bytes(content)
        
        return {
            'filename': filename,
            'filepath': filepath,
            'subject': decode_header_value(msg.get('subject')),
            'from': decode_header_value(msg.get('from')),
            'to': decode_header_value(msg.get('to')),
            'date': msg.get('date', 'Неизвестно'),
            'size': os.path.getsize(filepath)
        }
    except Exception as e:
        print(f"Ошибка при чтении файла {filename}: {e}")
        return None

async def view_message(filename, mailbox_dir="mailbox"):
    """Асинхронно показывает содержимое конкретного сообщения"""
    filepath = os.path.join(mailbox_dir, filename)
    
    if not os.path.exists(filepath):
        print(f"Файл {filepath} не найден")
        return
    
    try:
        async with aiofiles.open(filepath, 'rb') as f:
            content = await f.read()
        
        msg = email.message_from_bytes(content)
        
        print(f"\n{'='*60}")
        print(f"СООБЩЕНИЕ: {filename}")
        print(f"{'='*60}")
        print(f"От: {decode_header_value(msg.get('from'))}")
        print(f"Кому: {decode_header_value(msg.get('to'))}")
        print(f"Тема: {decode_header_value(msg.get('subject'))}")
        print(f"Дата: {msg.get('date', 'Неизвестно')}")
        print(f"{'='*60}")
        
        # Выводим тело сообщения
        if msg.is_multipart():
            for part in msg.walk():
                if part.get_content_type() == "text/plain":
                    content = part.get_payload(decode=True)
                    if content:
                        print(f"\nСОДЕРЖИМОЕ:\n{content.decode('utf-8', errors='ignore')}")
                    break
        else:
            content = msg.get_payload(decode=True)
            if content:
                print(f"\nСОДЕРЖИМОЕ:\n{content.decode('utf-8', errors='ignore')}")
        
        print(f"{'='*60}")
        
    except Exception as e:
        print(f"Ошибка при чтении файла {filename}: {e}")

async def search_messages(search_term, mailbox_dir="mailbox"):
    """Асинхронно ищет сообщения по ключевому слову"""
    if not os.path.exists(mailbox_dir):
        print(f"Папка {mailbox_dir} не существует")
        return
    
    files = [f for f in os.listdir(mailbox_dir) if f.endswith('.eml')]
    tasks = []
    
    for filename in files:
        task = asyncio.create_task(search_in_message(mailbox_dir, filename, search_term))
        tasks.append(task)
    
    if tasks:
        results = await asyncio.gather(*tasks, return_exceptions=True)
        found_messages = [result for result in results if isinstance(result, dict) and result]
        
        if found_messages:
            print(f"\nНайдено {len(found_messages)} сообщений с '{search_term}':\n")
            for msg in found_messages:
                print(f"- {msg['filename']}: {msg['subject']}")
        else:
            print(f"Сообщения с '{search_term}' не найдены")

async def search_in_message(mailbox_dir, filename, search_term):
    """Асинхронно ищет ключевое слово в сообщении"""
    filepath = os.path.join(mailbox_dir, filename)
    try:
        async with aiofiles.open(filepath, 'rb') as f:
            content = await f.read()
        
        msg = email.message_from_bytes(content)
        subject = decode_header_value(msg.get('subject', '')).lower()
        
        # Ищем в теме
        if search_term.lower() in subject:
            return {
                'filename': filename,
                'subject': decode_header_value(msg.get('subject'))
            }
        
        # Ищем в содержимом
        if msg.is_multipart():
            for part in msg.walk():
                if part.get_content_type() == "text/plain":
                    content_text = part.get_payload(decode=True)
                    if content_text and search_term.lower() in content_text.decode('utf-8', errors='ignore').lower():
                        return {
                            'filename': filename,
                            'subject': decode_header_value(msg.get('subject'))
                        }
        else:
            content_text = msg.get_payload(decode=True)
            if content_text and search_term.lower() in content_text.decode('utf-8', errors='ignore').lower():
                return {
                    'filename': filename,
                    'subject': decode_header_value(msg.get('subject'))
                }
        
        return None
        
    except Exception as e:
        print(f"Ошибка при поиске в файле {filename}: {e}")
        return None

async def main():
    """Основная асинхронная функция"""
    parser = argparse.ArgumentParser(description='Просмотр сохраненных email сообщений (Async)')
    parser.add_argument('--list', '-l', action='store_true', help='Показать список всех сообщений')
    parser.add_argument('--view', '-v', type=str, help='Показать содержимое конкретного сообщения (имя файла)')
    parser.add_argument('--search', '-s', type=str, help='Поиск сообщений по ключевому слову')
    parser.add_argument('--mailbox', '-m', default='mailbox', help='Путь к папке с сообщениями (по умолчанию: mailbox)')
    
    args = parser.parse_args()
    
    if args.view:
        await view_message(args.view, args.mailbox)
    elif args.search:
        await search_messages(args.search, args.mailbox)
    elif args.list:
        await list_messages(args.mailbox)
    else:
        # По умолчанию показываем список
        await list_messages(args.mailbox)

if __name__ == "__main__":
    asyncio.run(main())
