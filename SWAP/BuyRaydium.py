import asyncio
import datetime
import time
import os
import base58

from solders.pubkey import Pubkey
from solders.keypair import Keypair
from solana.rpc.api import Client
from solana.rpc.commitment import Commitment
from solders.compute_budget import set_compute_unit_limit, set_compute_unit_price
from solders.system_program import TransferParams, transfer
from spl.token.core import _TokenCore
from spl.token.client import Token
from spl.token.instructions import CloseAccountParams, close_account

from Data.CONSTANT_OF_PROJECT import GAS_PRICE, GAS_LIMIT, LAMPORTS_PER_SOL, RPC_URL
from SWAP.Tools.HandlerSwap import get_pool_keys_for_trans, get_token_account, make_swap_instruction, \
    execute_tx, data_for_buy


async def buy_of_data(data):
    """
    Executes the buy transaction based on prepared data.
    :param data: Dictionary containing transaction data.
    :return: Transaction signature or error.
    """
    tx = await execute_tx(data['swap_tx'], data['payer'], data['Wsol_account_keyPair'], data['signers'])
    return tx


async def buy_of_raydium(ctx, pairs, payer, amount):
    """
    Function to buy tokens on Raydium.
    :param ctx: Solana RPC client.
    :param pairs: Token pair string (Pool ID).
    :param payer: Keypair of the payer.
    :param amount: Amount of SOL to spend.
    :return: Transaction signature.
    """
    global mint
    # Create Pubkey from string (Pool ID)
    pair_or_mint = Pubkey.from_string(pairs)

    # Get pool keys for swap
    pool_keys = await get_pool_keys_for_trans(rpc=RPC_URL, token=pair_or_mint)

    if pool_keys is None:
        print(f'[{datetime.datetime.now()}] Error in buy_of_raydium: pool_keys is None')
        return 'failed'
    else:
        if str(pool_keys['base_mint']) != "So11111111111111111111111111111111111111112":
            mint = pool_keys['base_mint']
        else:
            mint = pool_keys['quote_mint']

    # Convert SOL amount to Lamports
    amount_in = int(amount * LAMPORTS_PER_SOL)

    # 1. Get account info and extract program ID
    accountProgramId = ctx.get_account_info_json_parsed(mint)
    TOKEN_PROGRAM_ID = accountProgramId.value.owner

    # 2. Create/Get token account
    swap_associated_token_address, swap_token_account_Instructions = get_token_account(ctx, payer.pubkey(), mint)

    # 3. Get minimum rent balance
    balance_needed = Token.get_min_balance_rent_for_exempt_for_account(ctx)
    
    # Create Wrapped SOL account
    WSOL_token_account, swap_tx, payer, Wsol_account_keyPair, opts, = _TokenCore._create_wrapped_native_account_args(
        TOKEN_PROGRAM_ID, payer.pubkey(), payer, amount_in,
        False, balance_needed, Commitment("confirmed"))

    # 4. Create swap instruction
    instructions_swap = make_swap_instruction(
        amount_in,
        WSOL_token_account,
        swap_associated_token_address,
        pool_keys,
        mint,
        ctx,
        payer
    )

    # 5. Close account instruction (to return rent)
    params = CloseAccountParams(account=WSOL_token_account, dest=payer.pubkey(),
                                owner=payer.pubkey(), program_id=TOKEN_PROGRAM_ID)
    closeAcc = (close_account(params))

    # 6. Add instructions to transaction
    swap_tx.add(set_compute_unit_limit(GAS_LIMIT))
    swap_tx.add(set_compute_unit_price(GAS_PRICE))

    if swap_token_account_Instructions is not None:
        swap_tx.add(swap_token_account_Instructions)
    swap_tx.add(instructions_swap)
    swap_tx.add(closeAcc)

    # Jito Tip / Bribe (Optional)
    tip_from_pubkey = payer.pubkey()
    tip_to_pubkey = Pubkey.from_string("3AVi9Tg9Uo68tJfuvoKvqKNWKkC5wPdSSdeBnizKZ6jT") # Jito Tip Account
    tip_lamports = 1000 

    tip_transfer_instruction = transfer(TransferParams(from_pubkey=tip_from_pubkey, to_pubkey=tip_to_pubkey, lamports=tip_lamports))
    swap_tx.add(tip_transfer_instruction) 

    # 7. Execute transaction
    tx = await execute_tx(swap_tx, payer, Wsol_account_keyPair, None)
    return tx


if __name__ == '__main__':
    from dotenv import load_dotenv
    load_dotenv()

    async def mainn():
        # Load secret key from env
        s_key = os.getenv('PAYER_PRIVATE_KEY')
        if not s_key:
            print("Error: PAYER_PRIVATE_KEY not set")
            return

        # Prepare Keypair
        try:
            m_payer = Keypair.from_bytes(base58.b58decode(s_key))
        except Exception as e:
            print(f"Error decoding key: {e}")
            return

        # Create Client
        ctx = Client(RPC_URL, commitment=Commitment("confirmed"), timeout=50, blockhash_cache=True)

        # Example Pool ID (Change as needed)
        pool_id = 'FRhB8L7Y9Qq41qZXYLtC2nw8An1RJfLLxRF2x9RwLLMo'

        st = time.time()

        print(f'Preparing data...')
        data = await data_for_buy(ctx=ctx, pairs=pool_id, payer=m_payer, amount=0.007)
        
        print('Sending buy transaction...')
        if data:
            buy = await buy_of_data(data)
            print(f'Transaction Signature: {buy}')
        else:
            print("Failed to prepare buy data.")

        endt = time.time()
        print(f'Time taken: {endt-st}')

    asyncio.run(mainn())
