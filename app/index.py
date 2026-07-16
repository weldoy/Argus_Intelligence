from web3 import Web3   # Библиотека для взаимодействия с Ethereum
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

while True:
    try:
        print(f'Текущее время: {datetime.now().strftime("%H:%M:%S")}')
        reserves = contract.functions.getReserves().call()  # Вызов функции getReserves контракта

        # print(reserves)  # Вывод всех резервов
        print(f'{reserves[0] / 10**18:.6f} ETH всего в контакте Uniswap V2')
        print(f'{reserves[1] / 10**6:.2f} USDT всего в контакте Uniswap V2')

        print(f'ETH/USDT: {reserves[1] / 10**6 / (reserves[0] / 10**18):.2f}')
        print(f'Время последнего обновления: {datetime.fromtimestamp(reserves[2])}')  # Вывод времени последнего обновления резервов
        print('---')
        sleep(10)
    except KeyboardInterrupt:
        print('Остановлено пользователем')
        break
