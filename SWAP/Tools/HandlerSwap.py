import asyncio
import datetime
import decimal
import json
import logging
import time

from solana.rpc.async_api import AsyncClient
from solders.pubkey import Pubkey
from solana.rpc.types import TokenAccountOpts
from spl.token.instructions import get_associated_token_address, create_associated_token_account, CloseAccountParams, close_account
from solana.transaction import AccountMeta
from solders.instruction import Instruction
from solana.rpc.commitment import Commitment
from solana.rpc.api import RPCException, Client
from solana.transaction import Transaction
from solders.compute_budget import set_compute_unit_limit, set_compute_unit_price
from spl.token.core import _TokenCore
from spl.token.client import Token
import async_timeout


from SWAP.Tools.layouts import AMM_INFO_LAYOUT_V4_1, MARKET_LAYOUT, SWAP_LAYOUT
from Data.CONSTANT_OF_PROJECT import RAY_AUTHORITY_V4, SERUM_PROGRAM_ID, RAY_V4, LAMPORTS_PER_SOL, GAS_LIMIT, \
    GAS_PRICE

import Data.CONSTANT_OF_PROJECT as CONST



class HandleSwap:
    def __init__(self):
        #           LOGGING
        self.log_file = 'HandleSwap.log'
        self.logger = logging.getLogger('HandleSwap')
        self.logger.setLevel(logging.ERROR)

        # Client for requests.
        self.ctx_n_a = Client(CONST.RPC_URL, commitment=Commitment("finalized"), timeout=120)
        # Async client for requests
        self.ctx = AsyncClient(endpoint=CONST.RPC_URL, commitment=Commitment("finalized"), timeout=80)

        # Create file if it doesn't exist
        open(self.log_file, 'a').close()

        # Check if file handler is already added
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
        '''
            Method disables console logging
        '''
        for handler in self.logger.handlers:
            if isinstance(handler, logging.StreamHandler):
                self.logger.removeHandler(handler)
    async def get_pool_keys_for_trans(self, rpc = CONST.RPC_URL, token="2Hg4gsSQdadGYm1TprKrRTdCJXvAFHediogf8yH8wMhp"):
        '''
        Function gets keys needed for swap.
        :param rpc: Node for request
        :param token: token pair pool id
        :return:
        '''

        try:
            ctx = AsyncClient(rpc, commitment=Commitment("confirmed"))  # Initialize async client for RPC interaction
            amm_id = Pubkey.from_string(str(token))  # Get public key of token pair pool
            amm_data = (await ctx.get_account_info_json_parsed(amm_id)).value.data  # Get AMM pool info
            amm_data_decoded = AMM_INFO_LAYOUT_V4_1.parse(amm_data)  # Decode AMM pool info

            OPEN_BOOK_PROGRAM = Pubkey.from_bytes(amm_data_decoded.serumProgramId)  # Serum program key
            marketId = Pubkey.from_bytes(amm_data_decoded.serumMarket)  # Market ID

            marketInfo = (await ctx.get_account_info_json_parsed(marketId)).value.data  # Get market info
            market_decoded = MARKET_LAYOUT.parse(marketInfo)  # Decode market info

            # Form dictionary with keys for swap
            pool_keys = {
                "amm_id": amm_id,
                "authority": RAY_AUTHORITY_V4,
                "base_mint": Pubkey.from_bytes(market_decoded.base_mint),
                "base_decimals": amm_data_decoded.coinDecimals,
                "quote_mint": Pubkey.from_bytes(market_decoded.quote_mint),
                "quote_decimals": amm_data_decoded.pcDecimals,
                "lp_mint": Pubkey.from_bytes(amm_data_decoded.lpMintAddress),
                "open_orders": Pubkey.from_bytes(amm_data_decoded.ammOpenOrders),
                "target_orders": Pubkey.from_bytes(amm_data_decoded.ammTargetOrders),
                "base_vault": Pubkey.from_bytes(amm_data_decoded.poolCoinTokenAccount),
                "quote_vault": Pubkey.from_bytes(amm_data_decoded.poolPcTokenAccount),
                "market_id": marketId,
                "market_base_vault": Pubkey.from_bytes(market_decoded.base_vault),
                "market_quote_vault": Pubkey.from_bytes(market_decoded.quote_vault),
                "market_authority": Pubkey.create_program_address(
                    [bytes(marketId)]
                    + [bytes([market_decoded.vault_signer_nonce])]
                    + [bytes(7)],
                    OPEN_BOOK_PROGRAM,
                ),
                "bids": Pubkey.from_bytes(market_decoded.bids),
                "asks": Pubkey.from_bytes(market_decoded.asks),
                "event_queue": Pubkey.from_bytes(market_decoded.event_queue),
                "pool_open_time": amm_data_decoded.poolOpenTime,
            }

            return pool_keys  # Return dictionary with swap keys

        except Exception as e:
            self.logger.error(f'[{datetime.datetime.now()}]Error in get_pool_keys_for_trans function {e}')  # Log error
            return None  # Return None on error
    async def get_pool_keys_for_trans_string(self, rpc=CONST.RPC_URL, token="2Hg4gsSQdadGYm1TprKrRTdCJXvAFHediogf8yH8wMhp"):
        '''
        Function gets keys needed for swap (string format).
        :param rpc: Node for request
        :param token: token pair pool id
        :return:
        '''

        try:
            ctx = AsyncClient(rpc, commitment=Commitment(
                "confirmed"))  # Initialize async client for RPC interaction
            amm_id = Pubkey.from_string(str(token))  # Get public key of token pair pool
            amm_data = (
                await ctx.get_account_info_json_parsed(amm_id)).value.data  # Get AMM pool info
            amm_data_decoded = AMM_INFO_LAYOUT_V4_1.parse(amm_data)  # Decode AMM pool info

            OPEN_BOOK_PROGRAM = Pubkey.from_bytes(
                amm_data_decoded.serumProgramId)  # Serum program key
            marketId = Pubkey.from_bytes(amm_data_decoded.serumMarket)  # Market ID

            marketInfo = (
                await ctx.get_account_info_json_parsed(marketId)).value.data  # Get market info
            market_decoded = MARKET_LAYOUT.parse(marketInfo)  # Decode market info

            # Form dictionary with keys for swap
            pool_keys = {
                "poolId": str(amm_id),
                "authority": str(RAY_AUTHORITY_V4),
                "baseMint": str(Pubkey.from_bytes(market_decoded.base_mint)),
                "baseDecimals": amm_data_decoded.coinDecimals,
                "quoteMint": str(Pubkey.from_bytes(market_decoded.quote_mint)),
                "quoteDecimals": amm_data_decoded.pcDecimals,
                "lpMint": str(Pubkey.from_bytes(amm_data_decoded.lpMintAddress)),
                "openOrders": str(Pubkey.from_bytes(amm_data_decoded.ammOpenOrders)),
                "targetOrders": str(Pubkey.from_bytes(amm_data_decoded.ammTargetOrders)),
                "baseVault": str(Pubkey.from_bytes(amm_data_decoded.poolCoinTokenAccount)),
                "quoteVault": str(Pubkey.from_bytes(amm_data_decoded.poolPcTokenAccount)),
                "marketId": str(marketId),
                "marketBaseVault": str(Pubkey.from_bytes(market_decoded.base_vault)),
                "marketQuoteVault": str(Pubkey.from_bytes(market_decoded.quote_vault)),
                "marketAuthority": str(Pubkey.create_program_address(
                    [bytes(marketId)]
                    + [bytes([market_decoded.vault_signer_nonce])]
                    + [bytes(7)],
                    OPEN_BOOK_PROGRAM,
                )),
                "bids": str(Pubkey.from_bytes(market_decoded.bids)),
                "asks": str(Pubkey.from_bytes(market_decoded.asks)),
                "eventQueue": str(Pubkey.from_bytes(market_decoded.event_queue)),
                "poolOpenTime": amm_data_decoded.poolOpenTime,
            }

            return pool_keys  # Return dictionary with swap keys

        except Exception as e:
            self.logger.error(
                f'[{datetime.datetime.now()}]Error in get_pool_keys_for_trans_string function {e}')  # Log error
            return None  # Return None on error
    def make_swap_instruction(self, amount_in: int, token_account_in: Pubkey.from_string, token_account_out: Pubkey.from_string,
                              accounts: dict, mint, ctx, owner) -> Instruction:
        '''
        Function to create swap instruction on DEX.
    
        :param amount_in: Amount of tokens to swap.
        :param token_account_in: Public key of token account to swap from.
        :param token_account_out: Public key of token account to swap to.
        :param accounts: Dictionary containing various account info needed for swap.
        :param mint: Mint of token being swapped.
        :param ctx: Context object providing necessary functionalities.
        :param owner: Public key of owner of accounts involved in swap.
        :return: Instruction object representing swap instruction.
        '''
        try:
            # Extract necessary info from context
            tokenPk = mint
            accountProgramId = ctx.get_account_info_json_parsed(tokenPk)
            TOKEN_PROGRAM_ID = accountProgramId.value.owner
        
            # Define account metadata needed for swap instruction
            keys = [
                AccountMeta(pubkey=TOKEN_PROGRAM_ID, is_signer=False, is_writable=False),
                AccountMeta(pubkey=accounts["amm_id"], is_signer=False, is_writable=True),
                AccountMeta(pubkey=accounts["authority"], is_signer=False, is_writable=False),
                AccountMeta(pubkey=accounts["open_orders"], is_signer=False, is_writable=True),
                AccountMeta(pubkey=accounts["target_orders"], is_signer=False, is_writable=True),
                AccountMeta(pubkey=accounts["base_vault"], is_signer=False, is_writable=True),
                AccountMeta(pubkey=accounts["quote_vault"], is_signer=False, is_writable=True),
                AccountMeta(pubkey=SERUM_PROGRAM_ID, is_signer=False, is_writable=False),
                AccountMeta(pubkey=accounts["market_id"], is_signer=False, is_writable=True),
                AccountMeta(pubkey=accounts["bids"], is_signer=False, is_writable=True),
                AccountMeta(pubkey=accounts["asks"], is_signer=False, is_writable=True),
                AccountMeta(pubkey=accounts["event_queue"], is_signer=False, is_writable=True),
                AccountMeta(pubkey=accounts["market_base_vault"], is_signer=False, is_writable=True),
                AccountMeta(pubkey=accounts["market_quote_vault"], is_signer=False, is_writable=True),
                AccountMeta(pubkey=accounts["market_authority"], is_signer=False, is_writable=False),
                AccountMeta(pubkey=token_account_in, is_signer=False, is_writable=True),  # UserSourceTokenAccount
                AccountMeta(pubkey=token_account_out, is_signer=False, is_writable=True),  # UserDestTokenAccount
                AccountMeta(pubkey=owner.pubkey(), is_signer=True, is_writable=False)  # UserOwner
            ]
        
            # Create data for swap instruction
            data = SWAP_LAYOUT.build(
                dict(
                    instruction=9,
                    amount_in=int(amount_in),
                    min_amount_out=0
                )
            )
            return Instruction(RAY_V4, data, keys)
        
        except Exception as e:
            self.logger.error(f'[{datetime.datetime.now()}]Error in make_swap_instruction function {e}')  # Log error
            return None  # Return None on error
    async def execute_tx(self, swap_tx, payer, Wsol_account_keyPair, signers, timeout_sec=80):
        '''
        Function sends transaction to the network in a loop.
        :param swap_tx: Swap transaction to execute.
        :param payer: Account paying transaction fee.
        :param Wsol_account_keyPair: Wsol account keypair (if any) used for transaction.
        :param signers: Transaction signers (if Wsol keypair not used).
        :param timeout_sec: Timeout for sending and confirming transaction.
        :return: Returns transaction ID on success, otherwise "failed".
        '''
        solana_client = AsyncClient(CONST.RPC_URL, commitment=Commitment("finalized"))

        try:
            async with async_timeout.timeout(timeout_sec):
                if Wsol_account_keyPair is not None:
                    txn = await solana_client.send_transaction(swap_tx, payer, Wsol_account_keyPair)
                else:
                    txn = await solana_client.send_transaction(swap_tx, *signers)

                txid_string_sig = txn.value
                # print(f"Trans = https://solscan.io/tx/{txid_string_sig}")

                # Flag for transaction status check
                checkTxn = True
                # Loop waiting for transaction confirmation
                while checkTxn:
                    try:
                        # Get transaction status
                        status = await solana_client.get_transaction(txid_string_sig, "json")
                        print(f'handle status = {status}')
                        # Check successful transaction execution
                        #if status.value.transaction.meta.err == None:
                        if status is not None and status.value is not None and status.value.transaction is not None:
                            if status.value.transaction.meta.err == None:
                                # If transaction executed successfully
                                #print(f"[{datetime.datetime.now()}][TXN] Transaction Success", txn.value)
                                return txid_string_sig  # Return transaction ID

                            else:
                                # If transaction failed
                                #print(f"[{datetime.datetime.now()}] Transaction Failed")
                                checkTxn = False

                    except Exception as e:
                        self.logger.error(f"[{datetime.datetime.now()}] Error confirming transaction: ", e)  # Log error for debugging
                        return None

        except RPCException as rpc:
            self.logger.error(f'[{datetime.datetime.now()}]Error in execute_tx (RPCException) {rpc}')
            return f'Error in execute_tx (RPCException) {rpc}'
        except asyncio.TimeoutError as ae:
            self.logger.error(f'[{datetime.datetime.now()}]Error in execute_tx (asyncio.TimeoutError) {ae}')
            return f'Error in execute_tx (asyncio.TimeoutError) {ae}'
        except Exception as e:
            self.logger.error(f'[{datetime.datetime.now()}]Error in execute_tx {e}')
            return f'Error in execute_tx {e}'

    def sell_get_token_account(self, ctx, owner: Pubkey.from_string, mint: Pubkey.from_string):
        '''
        Get public key of token account belonging to specified owner and associated with specified mint
        :param ctx:
        :param owner:
        :param mint:
        :return:
        '''
        try:
            account_data = ctx.get_token_accounts_by_owner(owner, TokenAccountOpts(mint))
            return account_data.value[0].pubkey
        except:
            self.logger.error(f"[{datetime.datetime.now()}] Error in sell_get_token_account")
            return None
    def get_token_account(self, ctx, owner: Pubkey.from_string,mint: Pubkey.from_string):
        try:
            account_data = ctx.get_token_accounts_by_owner(owner, TokenAccountOpts(mint))
            return account_data.value[0].pubkey, None
        except:
            swap_associated_token_address = get_associated_token_address(owner, mint)
            swap_token_account_Instructions = create_associated_token_account(owner, owner, mint)
            return swap_associated_token_address, swap_token_account_Instructions
    async def get_count_token(self, pool_keys, ctx, payer):

        amount_in = 0

        # Get token key
        if str(pool_keys['base_mint']) != "So11111111111111111111111111111111111111112":
            mint = pool_keys['base_mint']
        else:
            mint = pool_keys['quote_mint']

        # Get data
        tokenPk = mint
        accountProgramId = ctx.get_account_info_json_parsed(tokenPk)
        programid_of_token = accountProgramId.value.owner

        accounts = ctx.get_token_accounts_by_owner_json_parsed(payer.pubkey(),
                                                               TokenAccountOpts(
                                                                   program_id=programid_of_token)).value
        for account in accounts:
            mint_in_acc = account.account.data.parsed['info']['mint']
            if mint_in_acc == str(mint):
                amount_in = int(account.account.data.parsed['info']['tokenAmount']['amount'])
                # print("3.1 Token Balance [Lamports]: ", amount_in)

        return amount_in

    async def data_for_sell(self, ctx, token_swap, payer, amount=0):
        '''
        Function prepares data for sale (to send sell transaction)
        :param ctx:
        :param payer:
        :param amount:
        :return:
        '''
        try:
            # Create mint and sol key object
            mint1 = Pubkey.from_string(token_swap)
            sol = Pubkey.from_string("So11111111111111111111111111111111111111112")

            # 1. Get pool keys
            # Get keys for swap
            pool_keys = await self.get_pool_keys_for_trans(rpc=CONST.RPC_URL, token=mint1)

            # If data exists, take quote coin
            if pool_keys == None:
                self.logger.error(f'[{datetime.datetime.now()}] Error in data_for_sell, pool_keys IS None')
                return None

            if str(pool_keys['base_mint']) != "So11111111111111111111111111111111111111112":
                mint = pool_keys['base_mint']
            else:
                mint = pool_keys['quote_mint']

            # Get program address
            TOKEN_PROGRAM_ID = (ctx.get_account_info_json_parsed(mint)).value.owner

            # 2. Get token balance from wallet
            balanceBool = True
            while balanceBool:
                tokenPk = mint
                accountProgramId = ctx.get_account_info_json_parsed(tokenPk)
                programid_of_token = accountProgramId.value.owner

                accounts = ctx.get_token_accounts_by_owner_json_parsed(payer.pubkey(),
                                                                       TokenAccountOpts(program_id=programid_of_token)).value
                for account in accounts:
                    mint_in_acc = account.account.data.parsed['info']['mint']
                    if mint_in_acc == str(mint):
                        amount_in = int(account.account.data.parsed['info']['tokenAmount']['amount'])
                        # print("3.1 Token Balance [Lamports]: ", amount_in)
                        break
                if int(amount_in) > 0:
                    balanceBool = False
                else:
                    print("Balance not received restarting>")
                    time.sleep(2)

            # 3. Get token account info
            swap_token_account = self.sell_get_token_account(ctx, payer.pubkey(), mint)
            WSOL_token_account, WSOL_token_account_Instructions = self.get_token_account(ctx, payer.pubkey(), sol)

            # 4. Create swap instruction
            if swap_token_account == None:
                print("swap_token_account - Not found!")
                return None
            else:
                # print("5. Create Swap Instructions...")
                instructions_swap = self.make_swap_instruction(amount_in,
                                                          swap_token_account,
                                                          WSOL_token_account,
                                                          pool_keys,
                                                          mint,
                                                          ctx,
                                                          payer
                                                          )

            # 5. Close account (coin amount)
            params = CloseAccountParams(account=WSOL_token_account, dest=payer.pubkey(), owner=payer.pubkey(),
                                        program_id=TOKEN_PROGRAM_ID)
            closeAcc = (close_account(params))

            # 6. Add instructions to transaction
            swap_tx = Transaction(fee_payer=payer.pubkey())
            signers = [payer]
            swap_tx.add(set_compute_unit_limit(GAS_LIMIT))  # my default limit
            swap_tx.add(set_compute_unit_price(GAS_PRICE))
            if WSOL_token_account_Instructions != None:
                swap_tx.add(WSOL_token_account_Instructions)
            swap_tx.add(instructions_swap)
            swap_tx.add(closeAcc)

            #print(f'[*******]  {(ctx.get_fee_for_message(swap_tx.compile_message()))}')
            output = {
                'swap_tx': swap_tx,
                'payer': payer,
                'Wsol_account_keyPair': None,
                'signers': signers
            }
            return output

        except Exception as e:
            self.logger.error(f'[{datetime.datetime.now()}] Error in data_for_sell function {e}')  # Log error
            return None  # Return None on error
    async def data_for_buy(self, ctx, pairs, payer, amount):
        '''
            Function prepares data for buy (to send buy transaction)
            :param pairs: Token pair to buy
            :param amount: SOL amount to buy
            :param payer: wallet object with signing keys
            :return:
            '''
        try:
            # Make mint variable visible globally.
            global mint
            #  Create public key from string (pool id string)
            pair_or_mint = Pubkey.from_string(pairs)

            # Get keys for swap
            pool_keys = await self.get_pool_keys_for_trans(rpc=CONST.RPC_URL, token=pair_or_mint)  # (token=str(pair_or_mint))

            # If data exists, take quote coin
            if pool_keys == None:
                self.logger.error(f'[{datetime.datetime.now()}]Error in buy_of_raydium, pool_keys IS None')
                return None
            else:
                if str(pool_keys['base_mint']) != "So11111111111111111111111111111111111111112":
                    mint = pool_keys['base_mint']
                else:
                    mint = pool_keys['quote_mint']

            # Convert SOL amount to required format
            amount_in = int(amount * LAMPORTS_PER_SOL)

            # 1. Get account info and extract program ID
            accountProgramId = ctx.get_account_info_json_parsed(mint)
            TOKEN_PROGRAM_ID = accountProgramId.value.owner

            # 2. Create token account
            swap_associated_token_address, swap_token_account_Instructions = self.get_token_account(ctx, payer.pubkey(),
                                                                                               mint)
            # 3.
            # Get minimum rent amount
            balance_needed = Token.get_min_balance_rent_for_exempt_for_account(ctx)
            # Create Wrapped SOL
            WSOL_token_account, swap_tx, payer, Wsol_account_keyPair, opts, = _TokenCore._create_wrapped_native_account_args(
                TOKEN_PROGRAM_ID, payer.
                pubkey(), payer, amount_in,
                False, balance_needed, Commitment("confirmed"))

            # 4. Create swap instruction
            instructions_swap = self.make_swap_instruction(amount_in,
                                                      WSOL_token_account,
                                                      swap_associated_token_address,
                                                      pool_keys,
                                                      mint,
                                                      ctx,  # SOLANA_CLIENT,
                                                      payer
                                                      )


            # 5. Close account before transferring tokens
            params = CloseAccountParams(account=WSOL_token_account, dest=payer.pubkey(),
                                        owner=payer.pubkey(), program_id=TOKEN_PROGRAM_ID)
            closeAcc = (close_account(params))

            # 6. Add instructions to transaction.
            swap_tx.add(set_compute_unit_limit(GAS_LIMIT))
            swap_tx.add(set_compute_unit_price(GAS_PRICE))

            if swap_token_account_Instructions != None:
                swap_tx.add(swap_token_account_Instructions)
            swap_tx.add(instructions_swap)
            swap_tx.add(closeAcc)

            output = {
                'swap_tx': swap_tx,
                'payer': payer,
                'Wsol_account_keyPair': Wsol_account_keyPair,
                'signers': None,
                'pool_keys': pool_keys,
            }

            return output

        except Exception as ee:
            self.logger.error(f'[{datetime.datetime.now()}] Error in data_for_buy function : {ee}')
            return None
    async def buy_of_data(self, data, number_of_sampl, time_sec=60):
        '''
        Function for buying
        :param data:
        :return:
        '''
        try:
            # Request client
            ctx = Client(CONST.RPC_URL, commitment=Commitment(
                "finalized"))  # Initialize async client for RPC interaction
            # Temporary result storage
            temp = ''
            # Loop will make needed number of attempts
            for i in range(number_of_sampl):

                tx = await self.execute_tx(swap_tx=data['swap_tx'], payer=data['payer'], Wsol_account_keyPair=data['Wsol_account_keyPair'], signers=data['signers'], timeout_sec=time_sec)
                if str(tx).startswith('Error') or tx == None:
                    if i == (number_of_sampl-1):
                        temp = tx
                        break
                else:
                    temp = tx
                    break

            # Get token count if available.
            coins = await self.get_count_token(pool_keys=data['pool_keys'], ctx=ctx, payer=data['payer'])

            return temp, coins

        except Exception as e:
            self.logger.error(f'[{datetime.datetime.now()}] Error in buy_of_data function : {e}')
            return None, None
    async def sell_of_data(self, data, number_of_sampl, time_sec=60):
        '''
        Function for selling
        :param data:
        :return:
        '''
        try:
            # Loop will make needed number of attempts
            for i in range(number_of_sampl):

                tx = await self.execute_tx(swap_tx=data['swap_tx'], payer=data['payer'], Wsol_account_keyPair=data['Wsol_account_keyPair'], signers=data['signers'], timeout_sec=time_sec)
                if str(tx).startswith('Error'):
                    if i == (number_of_sampl-1):
                        return tx
                else:
                    return tx

        except Exception as e:
            self.logger.error(f'[{datetime.datetime.now()}] Error in buy_of_data function : {e}')
            return None

    async def buy_token(self, pair, balance, payer):
        '''
        Function performs several attempts to buy token
        :param balance:
        :param pair: buy pair hash
        :return:
        '''
        try:
            data = await self.data_for_buy(ctx=self.ctx_n_a, pairs=pair, payer=payer, amount=balance)
            if data == None:
                return None
            print(f'data = {data}\n\n')
            # Try to execute purchase
            buy, coins = await self.buy_of_data(data=data, number_of_sampl=5, time_sec=120)
            #print(f'\nbuy = {buy} \n')
            return buy, coins

        except Exception as e:
            self.logger.error(f'[{datetime.datetime.now()}] Error in buy_token function : {e}')
            return None, None
    def calculate_balance_for_buy(self, balance, procent_of_buy):
        '''
        Function calculates amount to buy, considering fees on both sides.
        :param balance:
        :return:
        '''
        try:
            # Calculate how much commission is needed for buy and sell.
            commissions = (((GAS_LIMIT * 2) + (GAS_PRICE * 2)) / LAMPORTS_PER_SOL)
            # Calculate how much we can buy, leaving 10% of amount in wallet
            summ = (balance - commissions) * (procent_of_buy/100)
            # Form output
            output = self.round_decimal_of_sol(summ)

            return output

        except Exception as e:
            self.logger.error(f'[{datetime.datetime.now()}] Error in calculate_balance_for_buy function : {e}')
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
                self.logger.error(f'[{datetime.datetime.now()}] Error in round_decimal_of_sol function : number = None')
                return None
            # Convert to Decimal, round and return Float
            num_dec = decimal.Decimal(str(number))
            precision = decimal.Decimal(str(precision))
            # Round number
            round_numb = num_dec.quantize(precision, decimal.ROUND_DOWN)

            return float(round_numb)

        except Exception as e:
            self.logger.error(f'[{datetime.datetime.now()}] Error in round_decimal_of_sol function : {e}')
            return None


if __name__ == '__main__':

    async def main():
        hh = HandleSwap()
        pair_or_mint = Pubkey.from_string('G8e2vHcb1QXXFxvoKzDKgB3R2UCyqGduoPL6JpYTHFg6')

        # Get keys for swap
        pool_keys = await hh.get_pool_keys_for_trans_string(rpc=CONST.RPC_URL, token=pair_or_mint)
        print(pool_keys)

    asyncio.run(main())

