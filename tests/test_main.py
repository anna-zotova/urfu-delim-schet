"""Тесты «Делим счёт». Запуск из корня проекта: python -m unittest discover -s tests -v"""
import os
import subprocess
import sys
import unittest
from pathlib import Path

SRC = Path(__file__).resolve().parent.parent / 'src'
sys.path.insert(0, str(SRC))  # src — папка скриптов, а не пакет: так тесты видят их без установки

from bot import answer  # noqa: E402
from main import parse_amount, run, split_bill  # noqa: E402

README_EXAMPLE = ['Аня 1200', 'Борис 300', 'Вика 0']


def run_script(name, *args, env=None):
    """Запуск скрипта отдельным процессом — ровно так, как в README."""
    return subprocess.run([sys.executable, str(SRC / name), *args],
                          capture_output=True, encoding='utf-8', env=env)


class CoreTest(unittest.TestCase):
    def test_amount_becomes_kopecks(self):
        for text, kopecks in [('1200', 120000), ('99.5', 9950), ('99,05', 9905), ('0', 0)]:
            with self.subTest(text=text):
                self.assertEqual(parse_amount(text), kopecks)

    def test_readme_example(self):
        self.assertEqual(run(README_EXAMPLE), (0, 'Всего 1500.00, участников: 3, доля: 500.00\n'
                                                  'Вика → Аня: 500.00\n'
                                                  'Борис → Аня: 200.00'))

    def test_kopecks_are_not_lost(self):
        total, shares, transfers = split_bill(['Аня 100', 'Борис 0', 'Вика 0'])
        self.assertEqual(list(shares.values()), [3334, 3333, 3333])
        self.assertEqual(sum(shares.values()), total)
        self.assertEqual(transfers, [('Борис', 'Аня', 3333), ('Вика', 'Аня', 3333)])

    def test_payments_of_one_person_add_up(self):
        _, _, transfers = split_bill(['Аня 100', 'Борис 0', 'Аня 200'])
        self.assertEqual(transfers, [('Борис', 'Аня', 15000)])

    def test_nobody_owes(self):
        _, text = run(['Аня 500', 'Борис 500'])
        self.assertTrue(text.endswith('Все в расчёте, переводы не нужны'), text)


class BadInputTest(unittest.TestCase):
    CASES = [
        ([], 'нужно минимум два участника'),
        (['Аня 1200'], 'нужно минимум два участника'),
        (['Аня 1200', 'Аня 300'], 'нужно минимум два участника'),
        (['Аня 1200', 'Борис 3оо'], 'запись 2 «Борис 3оо»: «3оо» — не сумма'),
        (['Аня 12.5.0', 'Борис 0'], 'не сумма'),
        (['Аня -100', 'Борис 0'], 'не может быть отрицательной'),
        (['Аня 10.555', 'Борис 0'], 'больше двух знаков'),
        (['Аня 10000000000', 'Борис 0'], 'слишком большая сумма'),
        (['Аня 1 200', 'Борис 0'], 'в имени есть цифры'),
        (['1200', 'Борис 0'], 'нужно «Имя сумма»'),
        (['Аня 1200', '   '], 'пустая запись'),
    ]

    def test_message_and_exit_code_1(self):
        for entries, message in self.CASES:
            with self.subTest(entries=entries):
                code, text = run(entries)
                self.assertEqual(code, 1)
                self.assertTrue(text.startswith('Ошибка: '), text)
                self.assertIn(message, text)


class CliTest(unittest.TestCase):
    def test_result_goes_to_stdout(self):
        result = run_script('main.py', *README_EXAMPLE)
        self.assertEqual((result.returncode, result.stderr), (0, ''))
        self.assertIn('Вика → Аня: 500.00', result.stdout)

    def test_error_goes_to_stderr_with_code_1(self):
        result = run_script('main.py', 'Аня 1200', 'Борис 3оо')
        self.assertEqual((result.returncode, result.stdout), (1, ''))
        self.assertIn('не сумма', result.stderr)


class BotTest(unittest.TestCase):
    """Сеть и токен не нужны: бот лишь передаёт строки сообщения в то же ядро."""

    def test_message_lines_are_entries(self):
        self.assertEqual(answer('Аня 1200\nБорис 300\n\nВика 0'), run(README_EXAMPLE)[1])

    def test_start_shows_help(self):
        self.assertIn('Имя сумма', answer('/start'))

    def test_bad_input_is_explained(self):
        self.assertTrue(answer('Аня 12о0\nБорис 0').startswith('Ошибка: запись 1'))

    def test_without_token_explains_and_exits(self):
        env = {key: value for key, value in os.environ.items() if key != 'TELEGRAM_BOT_TOKEN'}
        result = run_script('bot.py', env=env)
        self.assertEqual(result.returncode, 1)
        self.assertIn('TELEGRAM_BOT_TOKEN', result.stderr)
