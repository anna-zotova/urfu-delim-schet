"""Telegram-бот «Делим счёт»: тонкий адаптер над ядром из main.py, только стандартная библиотека.

Запуск: задайте переменную окружения TELEGRAM_BOT_TOKEN и выполните python src/bot.py
"""
import json
import os
import sys
import time
import traceback
import urllib.error
import urllib.parse
import urllib.request

from main import run, use_utf8_output

HELP = ('Пришлите, кто сколько заплатил, — по записи «Имя сумма» на строку:\n\n'
        'Аня 1200\nБорис 300\nВика 0\n\n'
        'Отвечу, кто кому сколько должен перевести.')
POLL_SECONDS = 50  # long polling: Telegram держит запрос открытым, пока не придёт сообщение


def answer(text):
    """Текст сообщения -> текст ответа. Без сети, поэтому тестируется как обычная функция."""
    if text.startswith(('/start', '/help')):
        return HELP
    return run([line for line in text.splitlines() if line.strip()])[1]


def call(token, method, **params):
    """Запрос к Bot API. Токен — часть адреса, поэтому адрес нигде не печатаем."""
    url = f'https://api.telegram.org/bot{token}/{method}'
    data = urllib.parse.urlencode(params).encode()
    with urllib.request.urlopen(url, data, timeout=POLL_SECONDS + 10) as response:
        return json.load(response)['result']


def main():
    use_utf8_output()
    token = os.environ.get('TELEGRAM_BOT_TOKEN')
    if not token:
        print('Ошибка: задайте переменную окружения TELEGRAM_BOT_TOKEN — токен бота от @BotFather',
              file=sys.stderr)
        return 1
    print('Бот запущен. Остановить: Ctrl+C', flush=True)  # иначе в лог-файле строка придёт позже ошибок
    offset = 0
    while True:
        try:
            updates = call(token, 'getUpdates', offset=offset, timeout=POLL_SECONDS)
        except OSError as error:  # нет сети, таймаут или Telegram ответил ошибкой
            if isinstance(error, urllib.error.HTTPError) and error.code < 500:
                # 401 — неверный токен, 409 — бот уже запущен в другом месте: повтор не поможет
                print(f'Ошибка Telegram {error.code}: {error.reason}', file=sys.stderr)
                return 1
            print(f'Нет связи с Telegram ({error}), повтор через 5 с', file=sys.stderr)
            time.sleep(5)
            continue
        for update in updates:
            offset = update['update_id'] + 1  # подтверждаем сразу: сбойное сообщение не пойдёт по кругу
            message = update.get('message', {})
            if 'text' not in message:
                continue  # стикеры, фото и прочее — не ввод
            try:
                reply = answer(message['text'])
            except Exception:  # баг на одном сообщении не должен ронять бота для всех
                traceback.print_exc()
                reply = 'Внутренняя ошибка бота, попробуйте позже'
            try:
                call(token, 'sendMessage', chat_id=message['chat']['id'], text=reply)
            except OSError as error:  # например, пользователь заблокировал бота
                print(f'Не удалось ответить: {error}', file=sys.stderr)


if __name__ == '__main__':
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        print('Бот остановлен')
