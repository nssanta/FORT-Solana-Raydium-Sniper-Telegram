import datetime
import logging

class DataWriter:
    def __init__(self):
        # Logging setup
        self.log_file = 'DataWriter.log'
        self.logger = logging.getLogger('DataWriter')
        self.logger.setLevel(logging.ERROR)

        # Create log file if it doesn't exist
        open(self.log_file, 'a').close()

        # Add file handler if not present
        if not self.logger.handlers:
            file_handler = logging.FileHandler(self.log_file, encoding='utf-8')
            file_handler.setLevel(logging.ERROR)
            formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
            file_handler.setFormatter(formatter)
            self.logger.addHandler(file_handler)

            # Add stream handler for console output
            stream_handler = logging.StreamHandler()
            stream_handler.setLevel(logging.ERROR)
            stream_handler.setFormatter(formatter)
            self.logger.addHandler(stream_handler)

    def disable_stream_handler(self):
        """
        Disables console logging.
        """
        for handler in self.logger.handlers:
            if isinstance(handler, logging.StreamHandler):
                self.logger.removeHandler(handler)

    def write_history_trade(self, text):
        """
        Writes trade history to a file.
        :param text: The text to write.
        """
        try:
            with open('DataWriter/history_trade.txt', 'a') as file:
                file.write(text + '\n')

        except Exception as e:
            self.logger.error(f"[{datetime.datetime.now()}] Error in write_history_trade: {e}")
    def write_catch(self, data,th_name=''):
        '''
        Функция записывает данные когда был выбран токен для покупки.
        :param data: данные
        :return:
        '''
        try:
            # Получаем время
            time = str(datetime.datetime.now())
            with open(self.root_file, "a", encoding='utf-8') as file:

                file.write(f"[{time}][{th_name}] Выбран токен: https://dexscreener.com/solana/{data}\n")

        except Exception as e:
            self.logger.error(f'[{datetime.datetime.now()}] Ошибка в функции write_catch : {e}')
    def write_full_info_pair(self, data, th_name=''):
        '''
        Функция записывает данные когда был выбран токен для покупки.
        :param data: данные
        :return:
        '''
        try:
            # Получаем время
            time = str(datetime.datetime.now())

            data_with_time = {"my_time":time , "data": data}

            with open(self.catch_full_file, "a") as file:
                json.dump(data_with_time, file, indent=4)

        except Exception as e:
            self.logger.error(f'[{datetime.datetime.now()}][{th_name}] Ошибка в функции write_full_info_pair : {e}')
    def write_data_of_buy_sell(self, data, do, th_name=''):
        '''
        Функция записывает данные после попытки совершить покупк, или ссылку на транзакцию или ошибку
        :param data: данные
        :return:
        '''
        try:
            if do == 'sell':
                work = 'продажи'
            elif do == 'buy':
                work = 'покупки'

            # Получаем время
            time = str(datetime.datetime.now())

            with open(self.root_file, "a", encoding='utf-8') as file:

                file.write(f"[{time}][{th_name}] Транзакция {work}: https://solscan.io/tx/{data}\n")

        except Exception as e:
            self.logger.error(f'[{datetime.datetime.now()}] Ошибка в функции write_data_of_buy : {e}')

    def write_price_of_buy(self, price, sol, token, th_name=''):
        '''
        Функция записывает данные, по какой цене в SOL была совершена покупка, на сколько и сколько монет.
        :param price:  Цена
        :param sol: Сколько SOL
        :param token: Сколько Токенов
        :return:
        '''
        try:
            # Получаем время
            time = str(datetime.datetime.now())

            with open(self.root_file, "a", encoding='utf-8') as file:

                file.write(f"[{time}][{th_name}] Токен куплен по цене: {price:.10f}, Кол-во SOL на покупке {sol}, Кол-во купленого токена {token}\n")

        except Exception as e:
            self.logger.error(f'[{datetime.datetime.now()}] Ошибка в функции write_price_of_buy : {e}')

    def write_balance_sol(self, data, th_name=''):
        '''
        Функция записывает баланс SOL в
        :param data:
        :return:
        '''
        try:
            # Получаем время
            time = str(datetime.datetime.now())

            with open(self.root_file, "a", encoding='utf-8') as file:

                file.write(f"[{time}][{th_name}] {data}\n")

        except Exception as e:
            self.logger.error(f'[{datetime.datetime.now()}] Ошибка в функции write_balance_sol : {e}')

    def write_procent_price(self, procent, price, empty_pool, th_name=''):
        '''
        Функция записывает в отладку процент разницы и цену
        :param procent:
        :param price:
        :return:
        '''
        try:
            # Получаем время
            time = str(datetime.datetime.now())

            with open(self.root_file, "a", encoding='utf-8') as file:

                if (procent is not None) and (price is not None) and (empty_pool == False):
                    file.write(f"[{time}][{th_name}] Цена : {price:.10f} , разница : {procent} %\n")
                elif (empty_pool == True):
                    file.write(f"[{time}][{th_name}] Пул выгружен.\n")
                elif (procent is None) and (price is None) and (empty_pool is None):
                    file.write(f"[{time}][{th_name}] Мониторинг цены вернул ошибку.\n")

        except Exception as e:
            self.logger.error(f'[{datetime.datetime.now()}][{th_name}] Ошибка в функции write_procent_price : {e}')

    def write_time_sell_and_buy(self, second, do, th_name=''):
        '''
            Функция записывает данные после попытки совершить покупк, или ссылку на транзакцию или ошибку
            :param data: данные
            :return:
        '''
        try:
            if do == 'sell':
                work = 'продажу'
            elif do == 'buy':
                work = 'покупку'

            # Получаем время
            time = str(datetime.datetime.now())

            with open(self.root_file, "a", encoding='utf-8') as file:

                file.write(f"[{time}][{th_name}] Полное время на {work} c подтверждением {second} сек.\n")

        except Exception as e:
            self.logger.error(f'[{datetime.datetime.now()}] Ошибка в функции write_time_sell_and_buy : {e}')

if __name__ == '__main__':
    dw = DataWriter()
    dw.write_catch('9912klafasfsaflkafs')
    dw.write_catch('9912klafasfsaflkafs')
