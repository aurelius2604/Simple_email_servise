#!/usr/bin/env python3
"""
Простой скрипт для отправки тестового сообщения на локальный SMTP сервер
"""

import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.header import Header

def send_test_message():
    """Отправляет тестовое сообщение с русской темой"""
    
    # Настройки SMTP сервера
    smtp_server = "127.0.0.1"
    smtp_port = 1025
    
    # Создаем сообщение
    msg = MIMEMultipart()
    msg['From'] = "test@example.com"
    msg['To'] = "user@localhost"
    
    # Создаем тему с русскими символами
    subject = "Тестовое сообщение с русской темой"
    msg['Subject'] = Header(subject, 'utf-8')
    
    # Добавляем тело сообщения
    body = """
    Привет! Это тестовое сообщение с русскими символами.
    
    Содержимое сообщения:
    - Строка 1: Привет мир!
    - Строка 2: Это работает!
    - Строка 3: Русские символы отображаются корректно
    
    С уважением,
    Тестовый клиент
    """
    
    msg.attach(MIMEText(body, 'plain', 'utf-8'))
    
    try:
        # Подключаемся к SMTP серверу
        print(f"Подключение к SMTP серверу {smtp_server}:{smtp_port}...")
        server = smtplib.SMTP(smtp_server, smtp_port)
        
        # Отправляем сообщение
        print("Отправка сообщения...")
        text = msg.as_string()
        server.sendmail(msg['From'], msg['To'], text)
        
        print("Сообщение успешно отправлено!")
        print(f"Тема: {subject}")
        server.quit()
        
    except Exception as e:
        print(f"Ошибка при отправке сообщения: {e}")

if __name__ == "__main__":
    send_test_message()
