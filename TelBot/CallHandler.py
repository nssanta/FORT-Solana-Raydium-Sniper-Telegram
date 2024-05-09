import asyncio
import datetime
import logging
import threading
import time
import os

import base58
from solders.keypair import Keypair
from solders.pubkey import Pubkey
from telegram import Update, ReplyKeyboardRemove
from telegram.constants import ParseMode
from telegram.ext import ContextTypes

from Scanner.Scan_V1.Scanner_V1 import Scanner_V1
from TelBot import DataStorage
from TelBot.DataStorage import ROOT_LIST, BUY_TOKEN_STATE, INPUT_BUY_TOKEN_STATE, WORKING_STATE, INPUT_SELL_TOKEN_STATE, \
    INPUT_SELL_TOKEN_TRANS_STATE, SETTING_STATE, INPUT_COUNT_THREAD, INPUT_LIQUIDITY_SOL, INPUT_PROCENT_AUTOSELL, \
    INPUT_PROCENT_AUTOBUY, INPUT_MIN_MAX_TIME, INPUT_PAYER_KEY, INPUT_RPC
from TelBot.UIBot import UIBot

from solana.rpc.api import Client
from solana.rpc.async_api import AsyncClient
from solana.rpc.commitment import Commitment

from Data.CONSTANT_OF_PROJECT import PAYER
import Data.CONSTANT_OF_PROJECT as CONST

from Tools.ToolsAll import ToolsAll
from SWAP.Tools.HandlerSwap import HandleSwap


class CallHandler:
    def __init__(self):
        # Sync Client
        self.ctx_n_a = Client(CONST.RPC_URL, commitment=Commitment("finalized"), timeout=120)
        # Async Client
        self.ctx = AsyncClient(endpoint=CONST.RPC_URL, commitment=Commitment("finalized"), timeout=120)
        
        self.ToolsAll = None 
        self.HandleSwap = None 
        
        # UI Bot Instance
        self.UIBot = UIBot()

        # Logging setup
        self.log_file = "tb_call_handler.log"
        self.logger = logging.getLogger("TB_CallHandler")
        self.logger.setLevel(logging.ERROR)
        
        open(self.log_file, 'a').close()
        
        if not self.logger.handlers:
            file_handler = logging.FileHandler(self.log_file, encoding='utf-8')
            file_handler.setLevel(logging.ERROR)
            formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
            file_handler.setFormatter(formatter)
            self.logger.addHandler(file_handler)
            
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

    async def initialize_variables(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """
        Initializes session variables after authorization.
        :param update: Update object.
        :param context: Context object.
        """
        try:
            context.chat_data.setdefault('INITIALIZED', True)
            context.bot_data.setdefault('AUTHORIZED_USERS', [])

            # Thread dictionary for the current chat
            context.chat_data.setdefault('THREAD_DICT', {})

            # User settings defaults
            context.chat_data.setdefault('PROCENT_SELL', 15)
            context.chat_data.setdefault('PROCENT_BUY', 10)
            context.chat_data.setdefault('MAX_THREAD', 3) 

            # Scanner limits
            context.chat_data.setdefault('MAX_SOL', 1060)
            context.chat_data.setdefault('MIN_SOL', 50)
            context.chat_data.setdefault('MIN_TIME', -60)
            context.chat_data.setdefault('MAX_TIME', 0)

            # User Wallet
            context.chat_data.setdefault('PAYER', PAYER)

            # Scanner state
            context.chat_data.setdefault('RUN_SCANNER', False)

            context.chat_data.setdefault('HandleSwap', HandleSwap())
            context.chat_data.setdefault('ToolsAll', ToolsAll())
            self.HandleSwap = context.chat_data['HandleSwap']
            self.ToolsAll = context.chat_data['ToolsAll']

        except Exception as e:
            self.logger.error(f"[{datetime.datetime.now()}] Error: {e} in initialize_variables")

    async def password(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """
        Handles password verification and user authentication.
        :param update: Update object.
        :param context: Context object.
        :return: Next state.
        """
        user = update.effective_user.id
        try:
            if update.message.text == DataStorage.PASSWORD:
                context.bot_data['AUTHORIZED_USERS'].append(str(user))
                await update.message.reply_text('Access granted.\nUse the interactive menu to control the bot.\n' 
                                                'If you encounter issues, try /help ', 
                                                reply_markup=self.UIBot.keyboard_start_menu(update, context))
                return DataStorage.WORKING_STATE
            else:
                await update.message.reply_text('Incorrect password')
                return DataStorage.PASS_STATE

        except Exception as e:
            self.logger.error(f"[{datetime.datetime.now()}] Error: {e} in password function")

    async def input_buy_token(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """
        Handles input for token contract address to buy.
        :param update: Update object.
        :param context: Context object.
        :return: Next state.
        """
        try:
            text = update.message.text
            context.chat_data.setdefault('token', str(text))
            context.chat_data['token'] = text

            await update.message.reply_text('Select buy percentage from balance', reply_markup=self.UIBot.keyboard_buy_token(update, context))

            return BUY_TOKEN_STATE

        except Exception as e:
            self.logger.error(f"[{datetime.datetime.now()}] Error: {e} in input_buy_token")

    async def input_sell_token(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """
        Handles token selling logic.
        :param update: Update object.
        :param context: Context object.
        :return: Next state.
        """
        try:
            text = update.message.text
            if text == '<- Back':
                await update.message.reply_text('Returning to menu', reply_markup=self.UIBot.keyboard_start_menu(update, context))
                return WORKING_STATE
            else:
                start_time = time.time()
                data_sell = await self.HandleSwap.data_for_sell(ctx=self.ctx_n_a, token_swap=text, payer=context.chat_data['PAYER'])
                sell = await self.HandleSwap.sell_of_data(data_sell, 1, 120)
                end_time = time.time()

                if sell != None and not str(sell).startswith('Error'):
                    await update.message.reply_text(
                        f'Transaction Successful:\n\nhttps://solscan.io/tx/{sell}'
                        f'\n\nTime elapsed: {end_time - start_time:.2f} seconds.',
                        reply_markup=self.UIBot.keyboard_start_menu(update, context))
                    return WORKING_STATE

                elif str(sell).startswith('Error') or sell == None:
                    await update.message.reply_text(
                        f'Transaction Error:\n\n{sell}\n\nTime elapsed: {end_time - start_time:.2f} seconds.',
                        reply_markup=self.UIBot.keyboard_start_menu(update, context))
                    return WORKING_STATE

        except Exception as e:
            self.logger.error(f"[{datetime.datetime.now()}] Error: {e} in input_sell_token")

    async def func_thread_sell_procent_of_transaction(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """
        Thread function for auto-selling based on percentage.
        :param update: Update object.
        :param context: Context object.
        """
        try:
            curr_name = threading.current_thread().name
            price_data = context.chat_data['temp_price_data']

            pair_or_mint = Pubkey.from_string(price_data['pool_id'])
            data_scanner = await self.HandleSwap.get_pool_keys_for_trans_string(rpc=CONST.RPC_URL, token=pair_or_mint)

            # Prepare sell data
            while True:
                data_sell = await self.HandleSwap.data_for_sell(ctx=self.ctx_n_a, token_swap=price_data['pool_id'],
                                                                payer=context.chat_data['PAYER'])
                if data_sell != None:
                    break
            if data_sell == None:
                return None

            proc_sell = context.chat_data['PROCENT_SELL']

            # Monitor price
            price_data = await self.ToolsAll.get_price_of_data(data_scanner)
            procent, price, empty_pool = await self.ToolsAll.monitoring_price(data_scanner, price_data, proc_sell)

            if (procent is not None) and (price is not None) and (empty_pool == False):
                await update.message.reply_text(f'THREAD[{curr_name}]\n\nTarget reached: {procent}% ,\nCurrent Price: {self.ToolsAll.round_decimal_of_sol(price):.10f}', )

            elif (empty_pool == True):
                await update.message.reply_text(f'THREAD[{curr_name}]\n\nPOOL DRAINED!!!\nThread stopping.', )
                return None
            elif (procent is None) and (price is None) and (empty_pool is None):
                await update.message.reply_text(
                    f'THREAD[{curr_name}]\n\nPrice monitoring error!!!\nBot cannot auto-sell.', )
                return None

            # Execute Sell
            sell_start_time = time.time()
            sell = await self.HandleSwap.sell_of_data(data_sell, 15, 120)
            if sell != None and str(sell).startswith('Error') != True:
                sell_end_time = time.time()

                t_time = str(round(sell_end_time - sell_start_time, 2)).replace('.', ',')
                solscan = f'[SOLSCAN](https://solscan.io/tx/{sell})'
                dexsc = f'[DEXSCREENER](https://dexscreener.com/solana/{context.chat_data["token"]}?maker={str(context.chat_data["PAYER"].pubkey())})'
                text = (
                    f'THREAD[{curr_name}]'
                    f'Transaction Hash: `{sell}`\n\n'
                    f'{solscan}\n'
                    f'{dexsc}\n\n'
                    f'Time elapsed: {t_time} seconds'
                )

                await update.message.reply_text(text, parse_mode=ParseMode.MARKDOWN_V2)

            # Check balance after sale
            while True:
                balance = await self.ToolsAll.get_balance(payer=context.chat_data['PAYER'])
                if balance != None:
                    await update.message.reply_text(f'THREAD[{curr_name}]\n\nBalance after sell: {balance}')
                    break

        except Exception as e:
            self.logger.error(f"[{datetime.datetime.now()}] Error: {e} in func_thread_sell_procent_of_transaction")
            return None

    async def sell_token_of_transaction_thread(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """
        Initiates a thread to sell a token based on a previous buy transaction.
        :param update: Update object.
        :param context: Context object.
        :return: Next state.
        """
        try:
            text = update.message.text
            if text == '<- назад':
                await update.message.reply_text('Returning to menu',
                                                reply_markup=self.UIBot.keyboard_start_menu(update, context))
                return WORKING_STATE

            else:
                price_data = None

                # Get price data from buy transaction
                for x in range(10):
                    price_data = await self.ToolsAll.get_price_for_buy(hash_trans=text, payer=context.chat_data['PAYER'])
                    if price_data != None:
                        break

                if price_data == None:
                    return

                context.chat_data.setdefault('temp_price_data', price_data)
                context.chat_data['temp_price_data'] = price_data

                # Create loop and thread
                loop = asyncio.new_event_loop()
                t = threading.Thread(target=self.run_async_func_in_thread,
                                     args=(loop, self.func_thread_sell_procent_of_transaction(update,context),))
                t.name = price_data['pool_id']
                context.chat_data['THREAD_DICT'][price_data['pool_id']] = t
                t.start()

            await update.message.reply_text(f'Thread ID : \n{price_data["pool_id"]}\nStarted!!!',
                                            reply_markup=self.UIBot.keyboard_start_menu(update, context))
            return WORKING_STATE

        except Exception as e:
            self.logger.error(f"[{datetime.datetime.now()}] Error: {e} in sell_token_of_transaction_thread")

    async def buy_token_for_procent(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """
        Buys token using a percentage of the balance.
        :param update: Update object.
        :param context: Context object.
        :return: Next state.
        """
        try:
            procent = context.chat_data.get('procent_token') / 100
            balance = await self.ToolsAll.get_balance(payer=context.chat_data['PAYER'])
            buy_balance = self.ToolsAll.round_decimal_of_sol(number=procent*balance)

            await update.message.reply_text(f'Buying for {buy_balance} SOL = {procent*100}% of {balance}')

            start_time = time.time()
            data = await self.HandleSwap.data_for_buy(ctx=self.ctx_n_a, pairs=context.chat_data['token'], payer=context.chat_data['PAYER'], amount=buy_balance)

            if data == None:
                await update.message.reply_text('Error creating buy data, please retry.',
                                                reply_markup=self.UIBot.keyboard_start_menu(update, context))

                return WORKING_STATE

            else:
                buy, coins = await self.HandleSwap.buy_of_data(data=data, number_of_sampl=1, time_sec=120)
                end_time = time.time()

                if buy != None and coins != None:
                    if coins != 0 and coins != None:
                        t_time = str(round(end_time - start_time, 2)).replace('.', ',')
                        solscan = f'[SOLSCAN](https://solscan.io/tx/{buy})'
                        dexsc = f'[DEXSCREENER](https://dexscreener.com/solana/{context.chat_data["token"]}?maker={str(context.chat_data["PAYER"].pubkey())})'
                        text = (
                            f'Transaction Hash: `{buy}`\n\n'
                            f'{solscan}\n'
                            f'{dexsc}\n\n'
                            f'Tokens Acquired: {coins}\n\n'
                            f'Time elapsed: {t_time} seconds'
                        )

                        await update.message.reply_text(
                            text,
                            parse_mode=ParseMode.MARKDOWN_V2, reply_markup=self.UIBot.keyboard_start_menu(update, context))

                        return WORKING_STATE

                    elif str(buy).startswith('Error') or buy == None:
                        await update.message.reply_text(
                            f'Transaction Error:\n\n{buy}\n\nTokens Acquired: {coins}\n\nTime elapsed: {end_time-start_time:.2f} seconds.',
                            reply_markup=self.UIBot.keyboard_start_menu(update, context))

                        return WORKING_STATE
                else:
                    await update.message.reply_text(
                        f'Error in buy_of_data, returned None\n{buy}\n\nTime elapsed: {end_time-start_time:.2f} seconds.'
                        f'\nPlease check your wallet.',
                        reply_markup=self.UIBot.keyboard_start_menu(update, context))
                    return WORKING_STATE

        except Exception as e:
            self.logger.error(f"[{datetime.datetime.now()}] Error: {e} in buy_token_for_procent")
            await update.message.reply_text(
                f'Error in buy_token_for_procent, check logs.', reply_markup=self.UIBot.keyboard_start_menu(update, context))
            return WORKING_STATE

    def run_async_func_in_thread(self, loop, async_func):
        """
        Runs an async function in a separate thread loop.
        """
        asyncio.set_event_loop(loop)
        loop.run_until_complete(async_func)

    async def start_scanner(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """
        Starts the scanner in a separate thread.
        """
        try:
            if context.chat_data['RUN_SCANNER'] != True:
                context.chat_data.setdefault('SCANNER', Scanner_V1())
                scanner = context.chat_data['SCANNER']
                scanner.run_websocket = True
                scanner.add_context_and_update(update=update, context=context)

                loop = asyncio.new_event_loop()
                t = threading.Thread(target=self.run_async_func_in_thread,
                                     args=(loop, scanner.subscribe_programm(),))
                t.name = 'SCANNER' 
                t.start()

                context.chat_data['RUN_SCANNER'] = True
                context.chat_data['THREAD_DICT'][t.name] = t

                await update.message.reply_text('Scanner started. Listening for new pools.\n' 
                                                'Bot will auto-buy upon detection based on conditions.', )

            else:
                await update.message.reply_text(
                    f'Scanner is already running!')

        except Exception as e:
            self.logger.error(f"[{datetime.datetime.now()}] Error: {e} in start_scanner")
            await update.message.reply_text(
                f'[{datetime.datetime.now()}] Error in start_scanner: {e}')

    async def stop_scanner(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """
        Stops the scanner thread.
        """
        try:
            context.chat_data['SCANNER'].run_websocket = False
            context.chat_data['SCANNER'].add_context_and_update(update=update, context=context)
            context.chat_data['RUN_SCANNER'] = False
        except Exception as e:
            self.logger.error(f"[{datetime.datetime.now()}] Error: {e} in stop_scanner")
            await update.message.reply_text(
                f'[{datetime.datetime.now()}] Error in stop_scanner')

    async def print_dict_threads(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """
        Prints active threads to the chat.
        """
        try:
            output_print = ''

            if len(context.chat_data['THREAD_DICT']) != 0:
                t_dict = context.chat_data['THREAD_DICT']
                if len(t_dict) > 0:
                    idx = 1
                    for key, value in t_dict.items():
                        if value.is_alive() == True:
                            temp_str = f'{idx}\) `{value.name}`\n'
                            output_print+=temp_str
                            idx +=1

            if output_print != '':
                await update.message.reply_text(text=output_print, parse_mode=ParseMode.MARKDOWN_V2)

            else:
                await update.message.reply_text(f'No active threads')

        except Exception as e:
            self.logger.error(f"[{datetime.datetime.now()}] Error: {e} in print_dict_threads")
            await update.message.reply_text(
                f'[{datetime.datetime.now()}] Error in print_dict_threads: {e}')

    async def input_count_threading(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """
        Handles input for maximum thread count.
        """
        try:
            text = update.message.text
            if text.isdigit():
                if  10 >= int(text) >=2:
                    context.chat_data['MAX_THREAD']=int(text)
                    await update.message.reply_text(f"Set to: {context.chat_data['MAX_THREAD']} threads", reply_markup=self.UIBot.keyboard_setting(update=update,context=context))
                    return SETTING_STATE
                else:
                    await update.message.reply_text('Enter a number between 2 and 10', )
            else:
                await update.message.reply_text('Enter a number between 2 and 10\nDigits only!',)

        except Exception as e:
            self.logger.error(f"[{datetime.datetime.now()}] Error: {e} in input_count_threading")
            await update.message.reply_text(
                f'[{datetime.datetime.now()}] Error in input_count_threading',reply_markup=self.UIBot.keyboard_start_menu(update=update,context=context))
            return WORKING_STATE

    async def input_liquidity_sol(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """
        Handles input for SOL liquidity limits (min max).
        """
        try:
            text = update.message.text
            numbers = text.split()
            if len(numbers) != 2 or not all(num.isdigit() for num in numbers):
                await update.message.reply_text(f'Enter two numbers separated by space!',)

            else:
                number1, number2 = map(int, numbers)

                if number1 < number2:
                    if 999999999999 >= number1 >= 1:

                        context.chat_data['MIN_SOL']= number1
                        context.chat_data['MAX_SOL']= number2

                        await update.message.reply_text(f'Scanner limits set:\n' 
                                                        f"From {context.chat_data['MIN_SOL']} to {context.chat_data['MAX_SOL']}",
                                                        reply_markup=self.UIBot.keyboard_setting(update=update, context=context))

                        return SETTING_STATE

                    else:
                        await update.message.reply_text(f'Enter correct numbers from 1 to 999999999999', )

        except Exception as e:
            self.logger.error(f"[{datetime.datetime.now()}] Error: {e} in input_liquidity_sol")
            await update.message.reply_text(
                f'[{datetime.datetime.now()}] Error in input_liquidity_sol',reply_markup=self.UIBot.keyboard_start_menu(update=update,context=context))
            return WORKING_STATE

    async def input_procent_autosell(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """
        Handles input for auto-sell percentage.
        """
        try:
            text = update.message.text
            if text.isdigit():
                if 1000000000 >= int(text) >= 1:
                    context.chat_data['PROCENT_SELL']= int(text)
                    await update.message.reply_text(f"Set to: {context.chat_data['PROCENT_SELL']} percent auto-sell",
                                                    reply_markup=self.UIBot.keyboard_setting(update=update,
                                                                                             context=context))
                    return SETTING_STATE
                else:
                    await update.message.reply_text('Enter a number between 1 and 1000000000', )
            else:
                await update.message.reply_text('Digits only!',)

        except Exception as e:
            self.logger.error(f"[{datetime.datetime.now()}] Error: {e} in input_procent_autosell")
            await update.message.reply_text(
                f'[{datetime.datetime.now()}] Error in input_procent_autosell',reply_markup=self.UIBot.keyboard_start_menu(update=update,context=context))
            return WORKING_STATE

    async def input_procent_autobuy(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """
        Handles input for auto-buy percentage of balance.
        """
        try:
            text = update.message.text
            if text.isdigit():
                if 75 >= int(text) >= 5:
                    context.chat_data['PROCENT_BUY']= int(text)
                    await update.message.reply_text(f"Set to: {context.chat_data['PROCENT_BUY']} percent of balance for auto-buy",
                                                    reply_markup=self.UIBot.keyboard_setting(update=update,
                                                                                             context=context))
                    return SETTING_STATE
                else:
                    await update.message.reply_text('Enter a number between 5 and 75', )
            else:
                await update.message.reply_text('Digits only!',)

        except Exception as e:
            self.logger.error(f"[{datetime.datetime.now()}] Error: {e} in input_procent_autobuy")
            await update.message.reply_text(
                f'[{datetime.datetime.now()}] Error in input_procent_autobuy', reply_markup=self.UIBot.keyboard_start_menu(update=update,context=context))
            return WORKING_STATE

    async def input_min_max_time(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """
        Handles input for scanner time limits.
        """
        try:
            text = update.message.text
            numbers = text.split()
            if len(numbers) != 2 or not all(num.lstrip('-').isdigit() for num in numbers):
                await update.message.reply_text(f'Enter two numbers separated by space!',)

            else:
                number1, number2 = map(int, numbers)

                if number1 < number2:
                    if 1000000000 >= number1 >= -1000000000:

                        context.chat_data['MIN_TIME']= number1
                        context.chat_data['MAX_TIME']= number2

                        await update.message.reply_text(f'Scanner limits set:\n' 
                                                        f"From {context.chat_data['MIN_TIME']} to {context.chat_data['MAX_TIME']}",
                                                        reply_markup=self.UIBot.keyboard_setting(update=update, context=context))

                        return SETTING_STATE

                    else:
                        await update.message.reply_text(f'Enter correct numbers from -1B to 1B', )

        except Exception as e:
            self.logger.error(f"[{datetime.datetime.now()}] Error: {e} in input_min_max_time")
            await update.message.reply_text(
                f'[{datetime.datetime.now()}] Error in input_min_max_time',reply_markup=self.UIBot.keyboard_start_menu(update=update,context=context))
            return WORKING_STATE

    async def input_payer_key(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """
        Handles input for Payer Private Key (Session only).
        """
        try:
            text = update.message.text
            if text != '':
                try:
                    context.chat_data['PAYER'] = Keypair.from_bytes(base58.b58decode(text))
                    await update.message.reply_text(f'Wallet {context.chat_data["PAYER"].pubkey()} connected.',
                                                    reply_markup=self.UIBot.keyboard_setting(update=update,
                                                                                                 context=context))
                    return SETTING_STATE
                except Exception:
                     await update.message.reply_text('Invalid Private Key format!', )
            else:
                await update.message.reply_text('Enter the key!', )

        except Exception as e:
            self.logger.error(f"[{datetime.datetime.now()}] Error: {e} in input_payer_key")
            await update.message.reply_text(
                f'[{datetime.datetime.now()}] Error in input_payer_key',reply_markup=self.UIBot.keyboard_start_menu(update=update,context=context))
            return WORKING_STATE

    async def input_rpc(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """
        Handles input for RPC URL (Session only).
        """
        try:
            text = update.message.text
            if text != '':

                CONST.RPC_URL= text
                await update.message.reply_text(f'RPC changed to {CONST.RPC_URL}',
                                                reply_markup=self.UIBot.keyboard_setting(update=update,
                                                                                             context=context))

                return SETTING_STATE

            else:
                await update.message.reply_text('Enter RPC URL!', )

        except Exception as e:
            self.logger.error(f"[{datetime.datetime.now()}] Error: {e} in input_rpc")
            await update.message.reply_text(
                f'[{datetime.datetime.now()}] Error in input_rpc', reply_markup=self.UIBot.keyboard_start_menu(update=update,context=context))
            return WORKING_STATE


    async def reboot(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """
        Reboot command handler.
        """
        try:
            await update.message.reply_text(f'reboot', reply_markup=self.UIBot.keyboard_start_menu(update=update, context=context))
            return WORKING_STATE

        except Exception as e:
            self.logger.error(f"[{datetime.datetime.now()}] Error: {e} in reboot")
            await update.message.reply_text(
                f'[{datetime.datetime.now()}] Error in reboot',
                reply_markup=self.UIBot.keyboard_start_menu(update=update, context=context))
            return WORKING_STATE

    # -------------------------------------------------------------------------
    # BUTTON HANDLERS
    # -------------------------------------------------------------------------
    
    async def bh_start_menu(self,update: Update, context: ContextTypes.DEFAULT_TYPE):
        """
        Handles Start Menu button clicks.
        """
        try:
            user_id = update.effective_user.id
            authorized_users = context.bot_data.get('AUTHORIZED_USERS')
            text = update.message.text

            if str(user_id) in authorized_users:

                if text == "Купить":
                    await update.message.reply_text('Enter Pool ID (Pair address)!\nThen click button to buy',
                                                    reply_markup=ReplyKeyboardRemove())
                    return INPUT_BUY_TOKEN_STATE

                elif text == "Продать":
                    await update.message.reply_text('Enter Pool ID (Pair address)!\nAll tokens will be sold.',reply_markup=self.UIBot.keyboard_back(context=context, update=update))
                    return INPUT_SELL_TOKEN_STATE
                
                elif text == 'Продать по Trans..':
                    await update.message.reply_text('Enter Buy Transaction Hash.\nAll tokens will be sold based on settings.',
                                                    reply_markup=self.UIBot.keyboard_back(context=context, update=update))
                    return INPUT_SELL_TOKEN_TRANS_STATE

                elif text == "Запустить":
                    if str(user_id) in ROOT_LIST:
                        await self.start_scanner(update=update, context=context)

                elif text == "Остановить":
                    if str(user_id) in ROOT_LIST:
                        await self.stop_scanner(update=update, context=context)
                        await update.message.reply_text('Stopping scanner... ')

                elif text =='Показать текущие потоки':
                    await self.print_dict_threads(context=context, update=update)

                elif text == "Запросить баланс SOL":
                    await update.message.reply_text(f'Current Wallet Balance: {await self.ToolsAll.get_balance(payer=context.chat_data["PAYER"])}')

                elif text == 'Настройки':
                    await update.message.reply_text('Settings Menu.\nPlease be careful.',
                                                    reply_markup=self.UIBot.keyboard_setting(context=context, update=update))
                    return SETTING_STATE
            else:
                await update.message.reply_text('Sorry, you are not authorized.',
                                                reply_markup=ReplyKeyboardRemove())

        except Exception as e:
            self.logger.error(f"[{datetime.datetime.now()}] Error: {e} in bh_start_menu")

    async def bh_buy_token_menu(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """
        Handles Buy Token Menu button clicks.
        """
        try:
            user_id = update.effective_user.id
            authorized_users = context.bot_data.get('AUTHORIZED_USERS')
            text = update.message.text

            if str(user_id) in authorized_users:
                if text == "5%":
                    context.chat_data.setdefault('procent_token', int(5))
                    context.chat_data['procent_token'] = 5
                    await self.buy_token_for_procent(context=context, update=update)
                    return WORKING_STATE

                elif text == "10%":
                    context.chat_data.setdefault('procent_token', int(10))
                    context.chat_data['procent_token'] = 10
                    await self.buy_token_for_procent(context=context, update=update)
                    return WORKING_STATE

                elif text == "15%":
                    context.chat_data.setdefault('procent_token', int(15))
                    context.chat_data['procent_token'] = 15
                    await self.buy_token_for_procent(context=context, update=update)
                    return WORKING_STATE

                elif text == "25%":
                    context.chat_data.setdefault('procent_token', int(25))
                    context.chat_data['procent_token'] = 25
                    await self.buy_token_for_procent(context=context, update=update)
                    return WORKING_STATE

                elif text == "50%":
                    context.chat_data.setdefault('procent_token', int(50))
                    context.chat_data['procent_token'] = 50
                    await self.buy_token_for_procent(context=context, update=update)
                    return WORKING_STATE

                elif text == '75%':
                    context.chat_data.setdefault('procent_token', int(75))
                    context.chat_data['procent_token'] = 75
                    await self.buy_token_for_procent(context=context, update=update)
                    return WORKING_STATE

                elif text == '<- назад':
                    await update.message.reply_text("Main Menu",
                                                    reply_markup=self.UIBot.keyboard_start_menu(update, context))
                    return WORKING_STATE

            else:
                await update.message.reply_text('Sorry, you are not authorized.',
                                                reply_markup=ReplyKeyboardRemove())


        except Exception as e:
            self.logger.error(f"[{datetime.datetime.now()}] Error: {e} in bh_buy_token_menu")

    async def bh_setting_menu(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """
        Handles Settings Menu button clicks.
        """
        try:
            user_id = update.effective_user.id
            authorized_users = context.bot_data.get('AUTHORIZED_USERS')
            text = update.message.text

            if str(user_id) in authorized_users:

                if text == "Количество потоков":
                    await update.message.reply_text(
                        'Enter the number of threads for auto-buy/sell.\n' 
                        'If insufficient, operation wont start.',
                        reply_markup=ReplyKeyboardRemove())

                    return INPUT_COUNT_THREAD

                elif text == "Ликвидность":
                    await update.message.reply_text(
                        'Enter SOL amount for filter (Min Max).\n\n'
                        'Example: 150 1000',
                        reply_markup=ReplyKeyboardRemove())

                    return INPUT_LIQUIDITY_SOL

                elif text == "Процент автопродажи, когда цена достигнет":
                    await update.message.reply_text(
                        'Enter auto-sell percentage (Profit target).\n\n',
                        reply_markup=ReplyKeyboardRemove())

                    return INPUT_PROCENT_AUTOSELL

                elif text == "Процент на автопокупку, от баланса":
                    await update.message.reply_text(
                        'Enter auto-buy percentage (Of Balance).\n\n',
                        reply_markup=ReplyKeyboardRemove())

                    return INPUT_PROCENT_AUTOBUY

                elif text == "Минимальное максимальное время":
                    await update.message.reply_text(
                        'Enter time window for scanner (seconds).\n'
                        'Example: -60 0',
                        reply_markup=ReplyKeyboardRemove())

                    return INPUT_MIN_MAX_TIME

                elif text == "Кошелек":
                    await update.message.reply_text(
                        'Enter Private Key (Base58)\n'
                        'Stored in session only.', reply_markup=ReplyKeyboardRemove())

                    return INPUT_PAYER_KEY

                elif text == "Узел RPC":

                    await update.message.reply_text(
                        'Enter RPC URL\n'
                        'Stored in session only.', reply_markup=ReplyKeyboardRemove())

                    return INPUT_RPC

                elif text == "<- назад":
                    await update.message.reply_text('Returning to menu',
                                                    reply_markup=self.UIBot.keyboard_start_menu(update, context))
                    return WORKING_STATE


        except Exception as e:
            self.logger.error(f"[{datetime.datetime.now()}] Error: {e} in bh_setting_menu")
