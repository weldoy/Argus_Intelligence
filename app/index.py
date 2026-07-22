from web3 import Web3   # Библиотека для взаимодействия с Ethereum
import ccxt  # Библиотека для взаимодействия с криптовалютными биржами

import os
from dotenv import load_dotenv  # Загрузка переменных окружения из файла .env

from datetime import datetime
from time import sleep

load_dotenv()

rpc = os.getenv("ETH_RPC_URL")
w3 = Web3(Web3.HTTPProvider(rpc))   # Подключение к Web3 с RPC

# print(w3.is_connected())
# address = "0x0d4a11d5EEaaC28EC3F61d100daF4d40471f1852"
address = Web3.to_checksum_address("0x0d4a11d5EEaaC28EC3F61d100daF4d40471f1852")    # Так правильнее, чтобы избежать ошибок с регистром букв в адресе

abi = [
{
    "constant": True,
    "inputs": [],
    "name": "getReserves",
    "outputs": [
    { "internalType": "uint112", "name": "_reserve0", "type": "uint112" },
    { "internalType": "uint112", "name": "_reserve1", "type": "uint112" },
    { "internalType": "uint32", "name": "_blockTimestampLast", "type": "uint32" }
    ],
    "payable": False,
    "stateMutability": "view",
    "type": "function"
}
]                                                                                                                                                                                                                                                                                            

contract = w3.eth.contract(address=address, abi=abi)  # Создание контракта с указанным адресом и ABI

print('\n--- Uniswap V2 Reserves ---')
print(f'Текущее время: {datetime.now().strftime("%H:%M:%S")}')
reserves = contract.functions.getReserves().call()  # Вызов функции getReserves контракта

# print(reserves)  # Вывод всех резервов
# print(f'{reserves[0] / 10**18:.6f} ETH всего в контакте Uniswap V2')
# print(f'{reserves[1] / 10**6:.2f} USDT всего в контакте Uniswap V2')
uniswap_price = float(reserves[1] / 10**6 / (reserves[0] / 10**18))
print(f'ETH/USDT: {uniswap_price:.2f}')
print(f'Время последнего обновления: {datetime.fromtimestamp(reserves[2])}')  # Вывод времени последнего обновления резервов

# --------------------------------

exchange = ccxt.binance() # Без API ключей, только для получения публичных данных
ticket = exchange.fetch_ticker('ETH/USDT')  # Получение тикера для пары ETH/USDT

# Время последнего обновления тикера в миллисекундах
ts_ticket = ticket.get("timestamp")
timestamp_ms = 0
if ts_ticket is not None:
    timestamp_ms = int(ts_ticket)
    print(f'Время последнего обновления тикера: {datetime.fromtimestamp(timestamp_ms / 1000).strftime("%Y-%m-%d %H:%M:%S")}')

print(f'\n--- Binance Ticker ---')
binance_price = float(ticket.get("last") or 0)
print(f'Текущая цена ETH/USDT: {binance_price:.2f}')
print(f'Время последнего обновления: {datetime.fromtimestamp(timestamp_ms / 1000).strftime("%Y-%m-%d %H:%M:%S")}')  # Время в миллисекундах, поэтому делим на 1000

# --------------------------------

uniswap_fee = 0.003   # 0.3%
binance_fee = 0.001   # 0.1%
BINANCE_WITHDRAWAL_FEE_ETH = 0.0005  # фиксированная комиссия за вывод с Binance (ETH)

gas_price_wei = w3.eth.gas_price
gas_price = gas_price_wei / 10**9
gas_limit_uni_swap = 150000  # uniswap swap gas limit
gas_limit_uni_approve = 70000   # uniswap approve gas limit
gas_limit_binance = 21000  # binance transfer gas limit

gas_fee_uni_swap = (gas_price * gas_limit_uni_swap / 10**9) # in ETH
gas_fee_uni_approve = (gas_price * gas_limit_uni_approve / 10**9) # in ETH
gas_fee_binance = (gas_price * gas_limit_binance / 10**9) # in ETH

print(f'\n--- Gas Price ---')
print(f'Текущая цена газа: {gas_price:.2f} Gwei')

# --------------------------------

def calculate_profit(uniswap_price, binance_price, uniswap_fee, binance_fee, gas_fee_uni_swap, gas_fee_uni_approve, gas_fee_binance, is_first_transaction=True):
    """Вычисляет прибыль и возвращает детализированный словарь с расчётом для двух сценариев.

    Параметры:
      - цены и комиссии
      - gas_fee_* в ETH
      - is_first_transaction: если True -> учитываем стоимость approve, иначе 0
    """
    try:
        investment = float(input("\nВведите сумму для инвестирования в USDT: "))
        if investment <= 0:
            print("Сумма инвестирования должна быть положительной.")
            return None

        approve_cost_eth = gas_fee_uni_approve if is_first_transaction else 0.0

        # Сценарий 1: Uniswap -> Binance
        usdt_amount = investment
        # 1) Покупаем ETH на Uniswap: комиссия берётся от объёма USDT
        eth_received = usdt_amount * (1 - uniswap_fee) / uniswap_price
        # 2) Платим газ в ETH (swap + возможно approve один раз)
        eth_after_gas = eth_received - (gas_fee_uni_swap + approve_cost_eth)
        # 3) Продаём на Binance (учёт биржевой комиссии на продажу)
        usdt_received_binance = eth_after_gas * binance_price * (1 - binance_fee)
        profit_uni_to_bin = usdt_received_binance - usdt_amount
        pct_uni_to_bin = (profit_uni_to_bin / usdt_amount) * 100

        # Сценарий 2: Binance -> Uniswap
        # 1) Покупаем ETH на Binance (учёт комиссии на покупку)
        eth_received_b = usdt_amount * (1 - binance_fee) / binance_price
        # 2) Вывод с Binance: фиксированная комиссия в ETH
        eth_after_withdraw = eth_received_b - BINANCE_WITHDRAWAL_FEE_ETH
        # 3) Платим газ на Uniswap (swap + approve если нужно)
        eth_after_gas_b = eth_after_withdraw - (gas_fee_uni_swap + approve_cost_eth)
        # 4) Продаём на Uniswap (учёт комиссии Uniswap)
        usdt_received_uni = eth_after_gas_b * uniswap_price * (1 - uniswap_fee)
        profit_bin_to_uni = usdt_received_uni - usdt_amount
        pct_bin_to_uni = (profit_bin_to_uni / usdt_amount) * 100

        # Печать детального отчёта
        print('')
        print(f'Инвестиция: {usdt_amount:.2f} USDT')
        print('\nСценарий: Uniswap → Binance')
        print(f'  Получено ETH (до газа): {eth_received:.6f} ETH')
        print(f'  Газ (swap): {gas_fee_uni_swap:.6f} ETH')
        print(f'  Газ (approve): {approve_cost_eth:.6f} ETH')
        print(f'  Получено ETH (после газа): {eth_after_gas:.6f} ETH')
        print(f'  Получено USDT на Binance: {usdt_received_binance:.2f} USDT')
        print(f'  Чистая прибыль: {profit_uni_to_bin:.2f} USDT ({pct_uni_to_bin:.4f}%)')
        print('  ' + ('АРБИТРАЖ ВЫГОДЕН' if profit_uni_to_bin > 0 else 'АРБИТРАЖ НЕВЫГОДЕН'))

        print('\nСценарий: Binance → Uniswap')
        print(f'  Получено ETH (на Binance, до вывода): {eth_received_b:.6f} ETH')
        print(f'  Комиссия вывода Binance: {BINANCE_WITHDRAWAL_FEE_ETH:.6f} ETH')
        print(f'  Газ (swap): {gas_fee_uni_swap:.6f} ETH')
        print(f'  Газ (approve): {approve_cost_eth:.6f} ETH')
        print(f'  Получено ETH (после вывода и газа): {eth_after_gas_b:.6f} ETH')
        print(f'  Получено USDT на Uniswap: {usdt_received_uni:.2f} USDT')
        print(f'  Чистая прибыль: {profit_bin_to_uni:.2f} USDT ({pct_bin_to_uni:.4f}%)')
        print('  ' + ('АРБИТРАЖ ВЫГОДЕН' if profit_bin_to_uni > 0 else 'АРБИТРАЖ НЕВЫГОДЕН'))

        return None
    except ValueError:
        print("Пожалуйста, введите корректное, положительное число.")
        return None

# --------------------------------

print(f'\n--- Profit Calculation ---')
calculate_profit(uniswap_price, binance_price, uniswap_fee, binance_fee, gas_fee_uni_swap, gas_fee_uni_approve, gas_fee_binance, is_first_transaction=True)

#TODO : добавить возможность повторного расчёта без повторного запуска скрипта
#TODO : добавить проскальзывание цены (slippage) в расчёт прибыли
