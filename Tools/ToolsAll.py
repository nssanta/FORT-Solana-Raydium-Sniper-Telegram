import asyncio
import datetime
import decimal
import json
import logging
import threading

import async_timeout
import time
from solana.rpc.async_api import AsyncClient
from solana.rpc.commitment import Commitment
from solders.pubkey import Pubkey
from Data.CONSTANT_OF_PROJECT import LAMPORTS_PER_SOL, PAYER

import Data.CONSTANT_OF_PROJECT as CONST

from solana.rpc.api import Client
import httpx

from SWAP.Tools.HandlerSwap import HandleSwap


class ToolsAll():

    def __init__(self):

        # LOGGING
        self.log_file = 'ToolsAll.log'
        self.logger = logging.getLogger('ToolsAll')
        self.logger.setLevel(logging.ERROR)

        # Client for requests
        self.ctx_n_a = Client(CONST.RPC_URL, commitment=Commitment("finalized"), timeout=80)
        self.ctx = AsyncClient(endpoint=CONST.RPC_URL, commitment=Commitment("finalized"), timeout=80)

        self.HandleSwap = HandleSwap()

        # Create file if it doesn't exist
        open(self.log_file, 'a').close()

        # Check if file handler is already added
        if not self.logger.handlers:
            file_handler = logging.FileHandler(self.log_file, encoding='utf-8')
            file_handler.setLevel(logging.ERROR)
            formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
            file_handler.setFormatter(formatter)
            self.logger.addHandler(file_handler)

            # Add stream handler for console
            stream_handler = logging.StreamHandler()
            stream_handler.setLevel(logging.ERROR)
            stream_handler.setFormatter(formatter)
            self.logger.addHandler(stream_handler)

    async def get_transaction(self, transaction_signature):
        '''
        Function to get transaction
        :param transaction_signature:
        :return:
        '''
        headers = {"Content-Type": "application/json"}
        data = {
            "jsonrpc": "2.0",
            "id": 0,
            "method": "getTransaction",
            "params": [
                str(transaction_signature),
                {
                    "encoding": "jsonParsed",
                    "commitment": "confirmed",
                    "maxSupportedTransactionVersion": 0
                }
            ]
        }
        try:
            async with httpx.AsyncClient() as client:
                response = await client.post(CONST.RPC_URL, headers=headers, json=data)
                # response.raise_for_status()

                data_res = response.json()

            return data_res

        except Exception as e:
            self.logger.error(f'[{datetime.datetime.now()}] Error in get_transaction: {e}')
            return None

    def round_decimal_of_sol(self, number, precision=100000.000000001):
        '''
        Function rounds number to required decimal places.
        :param number:
        :param precision:
        :return:
        '''

        try:
            if number == None:
                self.logger.error(f'[{datetime.datetime.now()}] Error in round_decimal_of_sol: number = None')
                return None
            # Convert to Decimal, round and return Float
            num_dec = decimal.Decimal(str(number))
            precision = decimal.Decimal(str(precision))
            # Round number
            round_numb = num_dec.quantize(precision, decimal.ROUND_DOWN)

            return float(round_numb)

        except Exception as e:
            self.logger.error(f'[{datetime.datetime.now()}] Error in round_decimal_of_sol: {e}')
            return None

    def check_and_get_amounts(self, data, payer):
        '''
        Function gets amounts of SOL spent and tokens received
        :param data: Transaction data.
        :return:
        '''
        try:
            # Check if 'result' key exists
            if "result" not in data:
                return None, None

            result = data["result"]
            amounts = {"sol": None, "token": None}

            # Check 'meta' in 'result'
            if "meta" in result:
                meta = result["meta"]
                # Check 'innerInstructions' in 'meta'
                if "innerInstructions" in meta:
                    inner_instructions = meta["innerInstructions"]
                    for instruction in inner_instructions:
                        # Check instructions presence
                        if "instructions" in instruction and isinstance(instruction["index"], int):
                            instructions = instruction["instructions"]
                            for instr in instructions:
                                # Check 'parsed' in instruction
                                if "parsed" in instr:
                                    parsed = instr["parsed"]
                                    # Check 'info' in 'parsed'
                                    if "info" in parsed:
                                        info = parsed["info"]
                                        # Check 'amount' and 'authority' in 'info'
                                        if "amount" in info and "authority" in info:
                                            amount = info["amount"]
                                            authority = info["authority"]
                                            # Check 'authority' value
                                            if authority == str(payer.pubkey()):
                                                amounts["sol"] = int(amount)
                                            elif authority == "5Q544fKrFoe6tsEbD7S8EmxGTJYAKtTVhAW5Q5pge4j1":
                                                amounts["token"] = int(amount)

            return amounts["sol"], amounts["token"]
        except Exception as e:
            self.logger.error(f'[{datetime.datetime.now()}] Error in check_and_get_amounts: {e}')
            return None, None

    def check_and_get_decimals(self, data):
        '''
        Function gets transaction data and returns decimals for SOL and second token.
        :param data: Transaction data.
        :return: Decimals for SOL and second token.
        '''
        try:
            if "result" not in data:
                return None, None

            instructions = data['result']['transaction']['message']['instructions']
            pool_id = None
            # Find Pool ID
            for y in instructions:
                if 'accounts' in y:
                    acc = y['accounts']
                    if len(acc) == 18:
                        pool_id = acc[1]

            # Get decimals data
            result = data["result"]['meta']
            pre_token_balances = result.get("preTokenBalances", [])
            sol_decimals = None
            second_token_decimals = None
            for balance in pre_token_balances:
                if balance["mint"] == "So11111111111111111111111111111111111111112":
                    sol_decimals = balance["uiTokenAmount"]["decimals"]
                elif balance["mint"] != "So11111111111111111111111111111111111111112":
                    second_token_decimals = balance["uiTokenAmount"]["decimals"]

            return sol_decimals, second_token_decimals, pool_id

        except Exception as e:
            if self.logger:
                self.logger.error(f'[{datetime.datetime.now()}] Error in check_and_get_decimals: {e}')
            return None, None

    async def get_price_for_buy(self, hash_trans, payer):
        '''
        Function calculates purchase price based on data.
        :param hash_trans: purchase transaction hash
        :return:
        '''
        try:
            # Get transaction data
            while True:
                data_of_trans = await self.get_transaction(hash_trans)

                if data_of_trans != None:
                    break
            # Get how much SOL received
            sol_amount, token_amount = self.check_and_get_amounts(data_of_trans, payer=payer)

            # Get token decimals and pool id
            sol_decimal, token_decimal, pool_id = self.check_and_get_decimals(data_of_trans)

            if (sol_amount is not None) and (token_amount is not None):

                # Calculate number by decimals
                sol_math = sol_amount / (10 ** sol_decimal)
                token_math = token_amount / (10 ** token_decimal)

                # Get price and round number
                price = sol_math / token_math
                price = self.round_decimal_of_sol(price)

                output = {
                    'price': price,
                    'sol': sol_math,
                    'token': token_math,
                    'pool_id': pool_id,
                }
                return output

        except Exception as e:
            self.logger.error(f'[{datetime.datetime.now()}] Error in get_price_for_buy: {e}')
            return None

    async def get_balance(self, payer):
        '''
        Request wallet balance (SOL)
        :return:
        '''

        def format_balance(balance_value):
            '''
            Formats number to required format
            :return:
            '''
            number_balance = decimal.Decimal(balance_value / LAMPORTS_PER_SOL)
            accuracy = decimal.Decimal('1000.00001')
            round_balance = number_balance.quantize(accuracy, decimal.ROUND_DOWN)
            return float(round_balance)
        try:
            pub_key = payer.pubkey()
            # print(f'{CONST.RPC_URL}')
            balance = await self.ctx.get_balance(pub_key)
            balance_info = balance.to_json()
            balance_info_dict = json.loads(balance_info)
            balance_value = balance_info_dict['result']['value']
            output_balance = float(format_balance(balance_value))

            return output_balance
        except Exception as e:
            self.logger.error(f'[{datetime.datetime.now()}] Error in get_balance: {e}')
            return None

    def get_token_price(self, token: str) -> dict:
        """
        Function to get token info via dexscreener API.
        :param token: Token symbol/address
        :return: Dictionary with token data
        """
        url = f"https://api.dexscreener.com/latest/dex/tokens/{token}"
        try:
            response = httpx.get(url)
            response.raise_for_status()

            data = response.json()

            if data['pairs'] is None:
                return None
            
            for item in data['pairs']:
                if item['dexId'] == 'raydium':
                    dict_p = {
                        'sol_price':item['priceNative'],
                        'usd_price':item['priceUsd']
                    }
                    return dict_p

            return None

        except httpx.HTTPError as e:
            self.logger.error(f'[{datetime.datetime.now()}] Error in get_token_price: {e}')
            return None

    async def get_sol_of_pool(self, data):
        '''
        Function checks remaining SOL in pool
        :param data:
        :return:
        '''
        try:
            ctx = AsyncClient(CONST.RPC_URL)

            base_mint = data['baseMint']
            quote_mint = data['quoteMint']

            # Check which token is SOL
            if base_mint == 'So11111111111111111111111111111111111111112':
                sol_vault = data['baseVault']
            elif (quote_mint == 'So11111111111111111111111111111111111111112'):
                sol_vault = data['quoteVault']

            sol_key = Pubkey.from_string(sol_vault)

            get_info = await ctx.get_token_account_balance(sol_key)
            sol_of_pool = get_info.value.ui_amount

            return sol_of_pool

        except Exception as e:
            self.logger.error(f'[{datetime.datetime.now()}] Error in get_sol_of_pool: {e}')
            return None

    async def get_price_of_data(self, data):
        '''
        Function gets pool price based on passed data package
        :param data:
        :return:
        '''
        try:
            ctx = AsyncClient(CONST.RPC_URL)

            base_mint = data['baseMint']
            quote_mint = data['quoteMint']

            if base_mint == 'So11111111111111111111111111111111111111112':
                price = await self.price_calculate_of_pool(ctx=ctx, sol_vault=data['baseVault'], token_vault=data['quoteVault'])
            elif (quote_mint == 'So11111111111111111111111111111111111111112'):
                price = await self.price_calculate_of_pool(ctx=ctx, sol_vault=data['quoteVault'], token_vault=data['baseVault'])

            return price

        except Exception as e:
            self.logger.error(f'[{datetime.datetime.now()}] Error in get_price_of_data: {e}')
            return None

    async def price_calculate_of_pool(self, ctx, sol_vault, token_vault):
        '''
        Function forms token price by dividing tokens from pool
        :param ctx:
        :param sol_vault:
        :param token_vault:
        :return:
        '''
        try:
            sol_key = Pubkey.from_string(sol_vault)
            tok_key = Pubkey.from_string(token_vault)
            
            a_task = ctx.get_token_account_balance(sol_key)
            b_task = ctx.get_token_account_balance(tok_key)
            sol_balance, tok_balance = await asyncio.gather(a_task, b_task)

            return sol_balance.value.ui_amount / tok_balance.value.ui_amount

        except Exception as e:
            print(f'[{datetime.datetime.now()}] Error in price_calculate_of_pool: {e}')
            return None

    async def monitoring_price(self, data, start_price, procent):
        '''
        Function monitors price in loop and returns when target percentage reached
        :param data: Pool data
        :param start_price: base price
        :param procent: target percentage
        :return:
        '''
        run_monitor = True
        check_pool_count = 0
        sol = 0
        try:
            while run_monitor:
                try:
                    # 7 seconds timeout
                    async with async_timeout.timeout(7):

                        # Check pool every 10 iterations (~10 sec)
                        if check_pool_count >= 10:

                            sol = await self.get_sol_of_pool(data)
                            if sol is not None:
                                if sol <= 2:  # If SOL <= 2
                                    check_pool_count = 0
                                    return None, None, True

                        price = await self.get_price_of_data(data)

                        if price == None:
                            continue

                        # Calculate percentage change
                        percent_change = round(((price - start_price) / start_price) * 100, 4)

                        if percent_change >= procent:
                            run_monitor = False
                            return percent_change, price, False

                except asyncio.TimeoutError as ae:
                    self.logger.error(
                        f'[{datetime.datetime.now()}] Error in monitoring_price(asyncio.TimeoutError) : {ae}')

                await asyncio.sleep(0.1)
                check_pool_count += 1

        except Exception as e:
            self.logger.error(f'[{datetime.datetime.now()}] Error in monitoring_price : {e}')
            return None, None, None

    async def get_price_for_buy_2(self, data, hash_trans):
        '''
        Function gets data and calculates purchase price.
        :param data: coin data
        :param hash_trans: purchase transaction hash
        :return:
        '''
        try:
            while True:
                data_of_trans = await self.get_transaction(hash_trans)

                if data_of_trans != None:
                    break

            sol_amount, token_amount = self.check_and_get_amounts(data_of_trans, payer=PAYER)

            if (sol_amount is not None) and (token_amount is not None):

                if data['baseMint'] == 'So11111111111111111111111111111111111111112':
                    base_dec = data['baseDecimals']
                    quote_dec = data['quoteDecimals']
                elif data['quoteMint'] == 'So11111111111111111111111111111111111111112':
                    base_dec = data['quoteDecimals']
                    quote_dec = data['baseDecimals']
                else:
                    return None
                
                sol_math = sol_amount / (10 ** base_dec)
                token_math = token_amount / (10 ** quote_dec)

                price = sol_math / token_math
                price = self.round_decimal_of_sol(price)

                output = {
                    'price': price,
                    'sol': sol_math,
                    'token': token_math
                }
                return output

        except Exception as e:
            self.logger.error(f'[{datetime.datetime.now()}] Error in get_price_for_buy_2 : {e}')
            return None


if __name__ == '__main__':
    async def main():
        clas = ToolsAll()
        ss = await clas.get_price_for_buy('3mRxsVJ1ALDAQkCxTq3j3CKmjKV4PwD9RwPqUX1AQm22UPt54d5SE3PGXkif96KfPmDDYgahgiKsJcNgUrVMqNTh',payer=PAYER)
        print(ss)

    asyncio.run(main())
