"""Делим счёт: кто кому сколько должен перевести, чтобы общие расходы разделились поровну.

Запуск: python src/main.py "Аня 1200" "Борис 300" "Вика 0"
"""
import re
import sys

AMOUNT = re.compile(r'(-?)([0-9]+)(?:[.,]([0-9]+))?')
MAX_RUBLE_DIGITS = 10  # до 999 999 999.99: больше — опечатка, а не общий счёт


class InputError(ValueError):
    """Ошибка во входных данных: пользователь видит сообщение, а не стек."""


def parse_amount(text):
    """'1200' -> 120000, '99,5' -> 9950. Деньги — целые копейки: float теряет копейки."""
    match = AMOUNT.fullmatch(text)
    if not match:
        raise InputError(f'«{text}» — не сумма (пример: 1200 или 99.50)')
    minus, rubles, kopecks = match.groups(default='')
    if minus:
        raise InputError(f'«{text}» — сумма не может быть отрицательной')
    if len(kopecks) > 2:
        raise InputError(f'«{text}» — больше двух знаков после запятой')
    if len(rubles) > MAX_RUBLE_DIGITS:
        raise InputError(f'«{text}» — слишком большая сумма')
    return int(rubles) * 100 + int(kopecks.ljust(2, '0'))


def parse_entry(entry, number):
    """'Аня 1200' -> ('Аня', 120000). number — номер записи для сообщения об ошибке."""
    where = f'запись {number} «{entry}»'
    parts = entry.split()
    if not parts:
        raise InputError(f'{where}: пустая запись')
    name, amount = ' '.join(parts[:-1]), parts[-1]
    if not name:
        raise InputError(f'{where}: нужно «Имя сумма», например «Аня 1200»')
    if re.search(r'\d', name):  # иначе «Аня 1 200» молча стало бы «Аня 1» с суммой 200
        raise InputError(f'{where}: в имени есть цифры — сумму пишите без пробелов, например 1200')
    try:
        return name, parse_amount(amount)
    except InputError as error:
        raise InputError(f'{where}: {error}') from None


def settle(balances):
    """Балансы (+ переплатил, − недоплатил) -> переводы. Жадно, не больше n − 1 переводов."""
    creditors = [[name, balance] for name, balance in balances.items() if balance > 0]
    debtors = [[name, -balance] for name, balance in balances.items() if balance < 0]
    # крупные суммы первыми — чаще совпадают, и переводов меньше; sort устойчив: равные — в порядке ввода
    creditors.sort(key=lambda item: -item[1])
    debtors.sort(key=lambda item: -item[1])
    transfers = []
    while creditors and debtors:
        creditor, debtor = creditors[0], debtors[0]
        amount = min(creditor[1], debtor[1])
        transfers.append((debtor[0], creditor[0], amount))
        creditor[1] -= amount
        debtor[1] -= amount
        if creditor[1] == 0:
            creditors.pop(0)
        if debtor[1] == 0:
            debtors.pop(0)
    return transfers


def split_bill(entries):
    """Записи «Имя сумма» -> (итог, доля каждого, переводы [(кто, кому, копейки)])."""
    paid = {}  # dict помнит порядок ввода: от него зависит, кому достанется остаток копеек
    for number, entry in enumerate(entries, start=1):
        name, kopecks = parse_entry(entry, number)
        paid[name] = paid.get(name, 0) + kopecks
    if len(paid) < 2:
        raise InputError('нужно минимум два участника, например «Аня 1200» и «Борис 300»')
    total = sum(paid.values())
    base, remainder = divmod(total, len(paid))
    # остаток копеек — первым по порядку ввода, чтобы сумма долей сходилась с итогом до копейки
    shares = {name: base + (1 if i < remainder else 0) for i, name in enumerate(paid)}
    return total, shares, settle({name: paid[name] - shares[name] for name in paid})


def money(kopecks):
    return f'{kopecks // 100}.{kopecks % 100:02d}'


def format_result(total, shares, transfers):
    low, high = min(shares.values()), max(shares.values())
    share = money(low) if low == high else f'{money(low)}–{money(high)}'
    lines = [f'Всего {money(total)}, участников: {len(shares)}, доля: {share}']
    lines += [f'{debtor} → {creditor}: {money(amount)}' for debtor, creditor, amount in transfers]
    if not transfers:
        lines.append('Все в расчёте, переводы не нужны')
    return '\n'.join(lines)


def run(entries):
    """(код выхода, текст) без print и exit: одно ядро для командной строки, бота и тестов."""
    try:
        return 0, format_result(*split_bill(entries))
    except InputError as error:
        return 1, f'Ошибка: {error}'


def use_utf8_output():
    """При выводе в файл или канал Windows берёт cp1251 и падает на «→», поэтому всегда UTF-8."""
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding='utf-8')


def execute(entries, stdout, stderr):
    """Выполнить команду, вернуть код выхода и записать ответ в нужный поток."""
    code, text = run(entries)
    print(text, file=stderr if code else stdout)
    return code


def main():
    use_utf8_output()
    return execute(sys.argv[1:], sys.stdout, sys.stderr)


if __name__ == '__main__':
    sys.exit(main())
