import asyncio
import datetime
import json
import re
import threading
import time
import logging
import csv
import websockets
from telegram import Update
from telegram.constants import ParseMode
from telegram.ext import ContextTypes

from Data.CONSTANT_OF_PROJECT import WS_RPC_URL, PAYER
from SWAP.Tools.HandlerSwap import HandleSwap
from Scanner.Handle.RootHandler import do_get_all_data
from Tools.ToolsAll import ToolsAll


class Scanner_V1():

    def __init__(self,):
        # Connection URL
        self.url = WS_RPC_URL
        # Websocket variable
        self.websocket = None
        # Variable to track if socket is active
        self.run_websocket = False
        # Try passing context and update
        self.update = None
        self.context = None


        # Filter variables
        self.min_sol = None#self.context.chat_data['MIN_SOL']
        self.max_sol = None#self.context.chat_data['MAX_SOL']
        self.min_time = None#self.context.chat_data['MIN_TIME']
        self.max_time = None#self.context.chat_data['MAX_TIME']

        # Instance for running threads essentially
        self.HandleSwap = HandleSwap()
        self.ToolsAll = ToolsAll()

        # Logging...
        self.log_file = 'Scanner_V1.log'
        self.logger = logging.getLogger('Scanner_V1')
        self.logger.setLevel(logging.ERROR)

        # Create file if it doesn't exist
        open(self.log_file, 'a').close()

        # Check if file handler is already added
        if not self.logger.handlers:
            file_handler = logging.FileHandler(self.log_file, encoding='utf-8')
            file_handler.setLevel(logging.ERROR)
            formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
            file_handler.setFormatter(formatter)
            self.logger.addHandler(file_handler)

            # Add stream handler that outputs messages to console
            stream_handler = logging.StreamHandler()
            stream_handler.setLevel(logging.ERROR)
            stream_handler.setFormatter(formatter)
            self.logger.addHandler(stream_handler)

    def add_context_and_update(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        '''
        Add/Save context and update to the class
        :param update:
        :param context:
        :return:
        '''

        self.update = update
        self.context = context

        # Filter variables
        self.min_sol = self.context.chat_data['MIN_SOL']
        self.max_sol = self.context.chat_data['MAX_SOL']
        self.min_time = self.context.chat_data['MIN_TIME']
        self.max_time = self.context.chat_data['MAX_TIME']

    def disable_stream_handler(self):
        '''
            Method disables console logging
        '''
        for handler in self.logger.handlers:
            if isinstance(handler, logging.StreamHandler):
                self.logger.removeHandler(handler)

    def parsing_time(self, serv_time):
        '''

        :param serv_time:
        :return:
        '''
        try:
            # Get current time
            main_datetime = datetime.datetime.now()
            # Convert strings to datetime objects
            serv_datetime = datetime.datetime.strptime(str(serv_time), "%Y-%m-%d %H:%M:%S")
            #main_datetime = datetime.datetime.strptime(main_time, "%Y-%m-%d %H:%M:%S.%f")

            # Calculate difference in seconds
            time_difference = (serv_datetime - main_datetime).total_seconds()
            # Round time
            rounded_difference = round(time_difference)
            #print("Rounded difference in seconds:", rounded_difference)

            return rounded_difference

        except Exception as e:
            self.logger.error(f'[{datetime.datetime.now()}] Error in parsing_time function: {e}')

    def parser_item_logs(self, item):
        '''
        Function returns a dictionary with data from a data string.
        :param item:
        :return:
        '''
        # Use regex to extract JSON part of the string
        json_data_str = re.search(r'{.*}', item).group(0)
        # Add double quotes to JSON keys
        json_data_str = re.sub(r'(\w+):', r'"\1":', json_data_str)
        # Convert JSON string to dictionary
        data_dict = json.loads(json_data_str)
        return data_dict

    async def filters_listens_logs(self, data):
        '''
        Function filters logs and returns True or False
        :param data: log data
        :param filter_time: time for filter
        :param filter_time_feucher: time that should not be greater
        :param filter_sol: Sol in pool for filter
        :return:
        '''
        try:
            # Data from log
            dict_data = self.parser_item_logs(data)
            sol_pool = (dict_data['init_pc_amount'])/1000000000
            open_time = datetime.datetime.fromtimestamp(dict_data['open_time'])
            # Get time difference between open and detection.
            time_diff = self.parsing_time(open_time)

            t_d = datetime.datetime.now()
            # print(f'● [{t_d}] Time difference open and detection: {time_diff} sec.')
            # print(f'● [{t_d}] Pool open time: {open_time}')
            # print(f'● [{t_d}] SOL in Pool: {sol_pool} ')


            # Check a series of conditions

            if (int(self.max_time)>= int(time_diff) >= int(self.min_time)) and (self.max_sol >= sol_pool >= self.min_sol):
                #self.draw_spacex_rocket()

                # Text to send to user
                t1 = f'● [{t_d}] Time difference open and detection: {time_diff} sec.\n'
                t2 = f'● [{t_d}] Pool open time: {open_time}\n'
                t3 = f'● [{t_d}] SOL in Pool: {sol_pool} '
                o_t = t1 + t2 + t3
                await self.update.message.reply_text(f'{o_t}')

                return True
            else:
                return False

        except Exception as  e:
            self.logger.error(f'[{datetime.datetime.now()}] Error in filters_listens_logs function : {e}')
            return False

    async def parser_logs_programm(self, data):
        '''
        Function to search logs for new mint initialization
        :param data: received response from log listening
        :return: returns transaction hash
        '''
        try:
            # st = time.perf_counter()
            if 'params' in data:  # Remove later
                _data = data['params']['result']['value']['logs']
                for item in _data:
                    if item.startswith(f'Program log: initialize2: InitializeInstruction2'):
                        # print(f'[{datetime.datetime.now()}] {item}')
                        # Check data by filter
                        if await self.filters_listens_logs(data=item):

                            # Transaction signature
                            data_sign = data['params']['result']['value']['signature']
                            await self.update.message.reply_text(
                                f'[{datetime.datetime.now()}] Pool initialization transaction signature = \nhttps://solscan.io/tx/{data_sign}')

                            return data_sign

                return None

        except Exception as e:
            self.logger.error(f'[{datetime.datetime.now()}] Error in parser_logs_programm function : {e}')
            return None

    async def subscribe_programm(self, program_id='675kPX9MHTjS2zt1qfr1NYHuzeLXfQM9H24wFSUt1Mp8', send_ping:bool = True):
        '''
        Function that listens to logs of the passed program (pool) in the network
        :param program_id: program id
        :return:
        '''

        # Data to establish connection
        data = {"jsonrpc": "2.0",
                "id": 1,
                "method": "logsSubscribe",
                "params": [
                    {
                        "mentions": [program_id]},  # "675kPX9MHTjS2zt1qfr1NYHuzeLXfQM9H24wFSUt1Mp8"]},
                    {
                        "commitment": "processed"  # processed confirmed finalized
                        , "encoding": "jsonParsed"
                    }
                ]
                }

        while self.run_websocket:
            try:


                # Variable to store connection number
                log_socket = 0
                # Open asynchronous websocket
                async with websockets.connect(self.url) as ws:
                    # Send connection request
                    await ws.send(json.dumps(data))
                    ping_i = 0
                    # Get first message with identifier
                    first_msg = await ws.recv()
                    # Save stream identifier
                    log_socket = json.loads(first_msg)['result']
                    # Enter infinite loop listening to websocket
                    while self.run_websocket:
                        try:
                            # Get response
                            response = await ws.recv()
                            # Convert to json
                            data_recv = json.loads(response)
                            # Check if there is a field with the data we need
                            if 'params' in data_recv: # ['params']['result']['value']['signature'])
                                # Call function that parses data
                                coin_new = await self.parser_logs_programm(data_recv)



                                if coin_new:
                                    print(f'Parsed data = {coin_new}')
                                    data_coin = await do_get_all_data(coin_new)

                                    print(f'Received data = {data_coin}')

                                    # If data fits, we get token, otherwise None
                                    '''RUN THREADS EXACTLY HERE!!!'''
                                    if data_coin != None:
                                        print(f"data_coin['poolId'] = {data_coin['poolId']}")
                                        # Create new event loop
                                        loop = asyncio.new_event_loop()
                                        # Create thread
                                        t = threading.Thread(target=self.run_async_func_in_thread,
                                                             args=(loop, self.monitor_and_buy_and_sell(
                                                                 data_scanner=data_coin,
                                                                 pool_id=data_coin['poolId']),))
                                        t.name = data_coin['poolId']  # Set thread name

                                        # Save it to general list
                                        self.context.chat_data['THREAD_DICT'][data_coin['poolId']] = t

                                        print(f' RUNNING THREAD!!!')

                                        t.start()  # Start thread


                                        # self.run_websocket = False # Turns off scanner.
                                        # return data_coin # Returns data.

                            # Block that sends ping forcibly every 1000 iterations, if variable is True
                            if send_ping == True:
                                ping_i += 1
                                if ping_i == 10000: # If counter equals 1000
                                    await self.update.message.reply_text(f'Sending ping to server.')
                                    #print(f'Send ping!')
                                    await ws.send('ping')
                                    ping_i = 0

                            if self.run_websocket == False:
                                return None


                        except Exception as e:
                            # Data to disconnect
                            disconect = {
                                "jsonrpc": "2.0",
                                "id": 1,
                                "method": "logsUnsubscribe",
                                "params": int(log_socket)
                            }
                            await ws.send(json.dumps(disconect))
                            self.logger.error(f'[{datetime.datetime.now()}] Error in subscribe_programm function : {e}\nForced disconnection')

            except Exception as e:
                # log error
                self.logger.error(f'[{datetime.datetime.now()}] Error in subscribe_programm function : {e}')


    def append_to_csv(self, token, time_pool, time_my):
        file_name = 'data_parse.csv'
        # Open file for appending ('a')
        with open(file_name, 'a', newline='') as csvfile:
            # Create writer object, specify delimiter ";"
            writer = csv.writer(csvfile, delimiter=';')
            # Write passed strings to file
            writer.writerow([token, time_pool, time_my])

    #-------------------------------------------------------------------------------------------------------------------
    async def monitor_and_buy_and_sell(self, data_scanner, pool_id):
        '''
        Function contains code that monitors price and waits for growth, then sells the token
        :param data_sell:
        :param data_scanner:
        :param name:
        :return:
        '''
        # Get current thread name!
        th = threading.current_thread().name

        # Calculate amount to buy
        balance = await self.ToolsAll.get_balance(payer=self.context.chat_data['PAYER'])
        if balance != None:
            balance = self.HandleSwap.calculate_balance_for_buy(balance=balance, procent_of_buy=int(self.context.chat_data['PROCENT_BUY']))
            print(f'balanceX = {balance} round(balance,4) = {round(balance,5)}')

        elif balance == None:
            await self.update.message.reply_text(
                f'[{th}] Failed to get balance during purchase.')
            return None

        # Buy token
        buy_start_time = time.time() # time for purchase monitoring
        buy, coins = await self.HandleSwap.buy_token(pair=pool_id, balance=round(balance, 5), payer=self.context.chat_data['PAYER'])
        print(f'buy = {buy} \ncoins = {coins}')
        # self.DataWriter.write_data_of_buy_sell(data=buy, do='buy', th_name=th)
        # If purchase failed
        if buy == None or str(buy).startswith('Ошибка'):
            if coins <= 0:
                await self.update.message.reply_text(
                    f'[{th}] Failed to execute purchase!\n{buy}')
                return None
        buy_end_time = time.time() # time for purchase monitoring

        await self.update.message.reply_text(f'[{th}] Total time for purchase with confirmation {buy_end_time-buy_start_time} sec.')
        # self.DataWriter.write_time_sell_and_buy(second=buy_end_time-buy_start_time, do='buy', th_name=th)

        # Get price at which token was bought.
        while True:
            price_data = await self.ToolsAll.get_price_for_buy_2(data=data_scanner, hash_trans=buy)
            if price_data != None:
                await self.update.message.reply_text(
                    f'[{th}] Token bought at price: {price_data["price"]:.10f}, SOL amount on purchase {price_data["sol"]}, Token amount bought {price_data["token"]}\n')
                #self.DataWriter.write_price_of_buy(price=price_data['price'], sol=price_data['sol'], token=price_data['token'], th_name=th)
                break

        # Prepare data for sale
        # p.s Sale is divided into two parts using old approach
        while True:
            data_sell = await self.HandleSwap.data_for_sell(ctx=self.HandleSwap.ctx_n_a, token_swap=pool_id, payer=PAYER)
            if data_sell != None:
                break
            else:
                await self.update.message.reply_text(
                    f'[{th}] Failed to get data for sale!\nSell the token yourself!!!\n{data_sell}')

        #  Monitor price
        price_data = await self.ToolsAll.get_price_of_data(data_scanner)
        procent, price, empty_pool = await self.ToolsAll.monitoring_price(data_scanner, price_data, self.context.chat_data["PROCENT_SELL"])

        if (procent is not None) and (price is not None) and (empty_pool == False):
            # Price reached percentage
            await self.update.message.reply_text(
                f'THREAD[{th}]\n\nPrice reached: {procent}% ,\nCurrent Price: {self.ToolsAll.round_decimal_of_sol(price):.10f}', )

        elif (empty_pool == True):
            # Pool drained
            await self.update.message.reply_text(
                f'THREAD[{th}]\n\nPOOL DRAINED!!!\nPrice reached: {procent}% ,\nCurrent Price: {price}', )
            return None
        elif (procent is None) and (price is None) and (empty_pool is None):
            # Price monitoring returned error
            await self.update.message.reply_text(
                f'THREAD[{th}]\n\nPrice monitoring returned error!!!\nBot cannot sell token itself!!!', )
            return None

        #  Sell token
        sell_start_time = time.time()
        sell = await self.HandleSwap.sell_of_data(data_sell, 15, 120)
        if sell != None and str(sell).startswith('Ошибка') != True:
            #self.DataWriter.write_data_of_buy_sell(sell, do='sell')
            sell_end_time = time.time()
            #self.DataWriter.write_time_sell_and_buy(sell_end_time-sell_start_time,'sell')

            # Prepare text to send!
            t_time = str(round(sell_end_time - sell_start_time, 2)).replace('.', ',')
            solscan = f'[SOLSCAN](https://solscan.io/tx/{sell})'
            dexsc = f'[DEXSCREENER](https://dexscreener.com/solana/{pool_id}?maker={str(PAYER.pubkey())})'
            text = (
                f'THREAD[{th}]'
                f'Transaction Hash: `{sell}`\n\n'
                f'{solscan}\n'
                f'{dexsc}\n\n'
                f'Time elapsed: {t_time} seconds'
            )

            # Send message using Markdown2 and keyboard
            await self.update.message.reply_text(
                text,
                parse_mode=ParseMode.MARKDOWN_V2)

        # 10. Record balance after sale
        while True:
            balance = await self.ToolsAll.get_balance(payer=self.context.chat_data['PAYER'])
            if balance != None:  # If balance is None return to start
                await self.update.message.reply_text(f'THREAD[{th}]\n\nBalance after sale: {balance}')
                break

    def run_async_func_in_thread(self, loop, async_func):
        '''
        Runs async function in thread.
        :param loop:
        :param async_func:
        :return:
        '''
        asyncio.set_event_loop(loop)
        loop.run_until_complete(async_func)
    #-------------------------------------------------------------------------------------------------------------------


if __name__ == '__main__':
    async def main():
        ss = Scanner_V1()
        ss.run_websocket = True
        #start_task = asyncio.create_task(ss.subscribe_programm())#('675kPX9MHTjS2zt1qfr1NYHuzeLXfQM9H24wFSUt1Mp8'))
        start_task = asyncio.create_task(ss.subscribe_programm('675kPX9MHTjS2zt1qfr1NYHuzeLXfQM9H24wFSUt1Mp8'))
        data = await start_task
        print(data.keys())



    asyncio.run(main())


