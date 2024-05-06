import asyncio
import datetime
import time

import httpx

import Data.CONSTANT_OF_PROJECT as CONST
from Scanner.Handle.parserTransactions import find_instructio_by_programId

def merge_data(trans_data, program_data):
    '''
    Function merges data and returns combined data
    :param trans_data: Transaction data
    :param program_data: Program data
    :return:
    '''
    try:
        # Add data to the first dictionary where there is more data
        trans_data['marketBaseVault'] = program_data['base_vault']
        trans_data['marketQuoteVault'] = program_data['quote_vault']
        trans_data['marketBids'] = program_data['bids_']
        trans_data['marketAsks'] = program_data['asks_']
        trans_data['marketEventQueue'] = program_data['event_queue']
        # Return data
        return trans_data
    except Exception as e:
        print(f'[{datetime.datetime.now()}] Error in merge_data function : {e}')
        return None


async def get_transaction(transaction_signature: str, rpc_url: str ) -> dict:
    '''
    Function to get transaction
    :param transaction_signature:
    :param rpc_url:
    :return:
    '''

    headers = {"Content-Type": "application/json"}
    data = {
    "jsonrpc": "2.0",
    "id": 0,
    "method": "getTransaction",
    "params": [
      transaction_signature,
      {
        "encoding": "jsonParsed",
        "commitment": "confirmed",
        "maxSupportedTransactionVersion": 0
      }
    ]
    }
    try:
        async with httpx.AsyncClient() as client:
            response = await client.post(rpc_url, headers=headers, json=data)
            response.raise_for_status()

            data_res = response.json()

        return data_res

    except Exception as e:
        print(f'[{datetime.datetime.now()}] Error in get_transaction function : {e}')

async def do_get_all_data(data_sign,rpc=CONST.RPC_URL):
    '''
    Function performs a set of procedures and gets all pool initialization data
    :param data_sign:
    :return:
    '''
    try:
        ll = True

        while ll:

            print(f'[{datetime.datetime.now()}] Requesting transaction! (do_get_all_data)')
            # Get transaction data
            transaction_data = await get_transaction(data_sign,rpc)
            if transaction_data['result'] != 'null' and transaction_data['result'] != None :
                ll = False
                break

        # Get info from transaction
        data_of_trans = find_instructio_by_programId(transaction_data)

        all_data = data_of_trans
        #print(f'[{datetime.datetime.now()}] {data_of_trans}')

        # Get program data
        # prog_data = await get_programm_data(data_of_trans['marketId'])
        # # Merge data
        # all_data = merge_data(trans_data= data_of_trans, program_data=prog_data)

        return all_data

    except Exception as e:
        print(f'[{datetime.datetime.now()}] Error in do_get_all_data function : {e}')
        return None


if __name__ == '__main__':
    pass