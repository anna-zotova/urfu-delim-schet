"""Контракт execute из практики 4: проверяем код выхода и содержимое обоих потоков."""
import sys
import unittest
from io import StringIO
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))

from main import execute  # noqa: E402


class ExecuteTest(unittest.TestCase):
    def assert_cli(self, entries, code, stdout='', stderr=''):
        out, err = StringIO(), StringIO()
        actual_code = execute(entries, out, err)
        self.assertEqual((actual_code, out.getvalue(), err.getvalue()), (code, stdout, stderr))

    def test_three_participants(self):
        self.assert_cli(
            ['Аня 1200', 'Борис 300', 'Вика 0'], 0,
            stdout='Всего 1500.00, участников: 3, доля: 500.00\n'
                   'Вика → Аня: 500.00\nБорис → Аня: 200.00\n',
        )

    def test_zero_total(self):
        self.assert_cli(
            ['Аня 0', 'Борис 0'], 0,
            stdout='Всего 0.00, участников: 2, доля: 0.00\nВсе в расчёте, переводы не нужны\n',
        )

    def test_one_kopeck(self):
        self.assert_cli(
            ['Аня 0.01', 'Борис 0'], 0,
            stdout='Всего 0.01, участников: 2, доля: 0.00–0.01\nВсе в расчёте, переводы не нужны\n',
        )

    def test_maximum_amount(self):
        self.assert_cli(
            ['Аня 999999999.99', 'Борис 0'], 0,
            stdout='Всего 999999999.99, участников: 2, доля: 499999999.99–500000000.00\n'
                   'Борис → Аня: 499999999.99\n',
        )

    def test_no_entries(self):
        self.assert_cli(
            [], 1, stderr='Ошибка: нужно минимум два участника, например «Аня 1200» и «Борис 300»\n',
        )

    def test_amount_above_maximum(self):
        self.assert_cli(
            ['Аня 1000000000', 'Борис 0'], 1,
            stderr='Ошибка: запись 1 «Аня 1000000000»: «1000000000» — слишком большая сумма\n',
        )

    def test_negative_zero(self):
        self.assert_cli(
            ['Аня -0', 'Борис 0'], 1,
            stderr='Ошибка: запись 1 «Аня -0»: «-0» — сумма не может быть отрицательной\n',
        )

    def test_fraction_of_kopeck(self):
        self.assert_cli(
            ['Аня 0.001', 'Борис 0'], 1,
            stderr='Ошибка: запись 1 «Аня 0.001»: «0.001» — больше двух знаков после запятой\n',
        )

    def test_blank_entry(self):
        self.assert_cli(['Аня 1', '   '], 1, stderr='Ошибка: запись 2 «   »: пустая запись\n')
