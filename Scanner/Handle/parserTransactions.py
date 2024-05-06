import json
import re
import datetime

RPC_ENDPOINT = 'https://api.mainnet-beta.solana.com'
RAYDIUM_POOL_V4_PROGRAM_ID = '675kPX9MHTjS2zt1qfr1NYHuzeLXfQM9H24wFSUt1Mp8'
SERUM_OPENBOOK_PROGRAM_ID = 'srmqPvymJeFKQ4zGQed1GFppgkRHL9kaELCbyksJtPX'
SOL_MINT = 'So11111111111111111111111111111111111111112'
SOL_DECIMALS = 9

def mainn():
    with open('../trans2.json', 'r') as file:
        data = json.load(file)
        return data

def find_base_mint(instructions, program_id):
    """
    Parses instructions to find public key data.
    :param instructions: List of transaction instructions.
    :param program_id: Program ID to filter by.
    :return: Dictionary with pool data or None.
    """
    try:
        # Search for the instruction where the token was created using the passed pool.
        for item in instructions:
            if ('programId' in item) and (item['programId'] == program_id):
                output = {
                    'poolId': item['accounts'][4],    # Pool ID
                    'baseMint': item['accounts'][8],  # Base Token Mint (Public Key)
                    'baseVault': item['accounts'][10],  # Base Token Vault (Public Key)
                    'quoteMint': item['accounts'][9],  # Quote Token Mint
                    'quoteVault': item['accounts'][11],  # Quote Token Vault
                    'lpMint': item['accounts'][7],  # Liquidity Provider Token Mint
                    'marketProgramId': item['accounts'][15],
                    'marketId': item['accounts'][16],
                    'marketVersion': 3,
                    'withdrawQueue': '11111111111111111111111111111111',
                    'programId': RAYDIUM_POOL_V4_PROGRAM_ID,
                    'version': 4,
                    'authority': item['accounts'][5],
                    'openOrders': item['accounts'][6],
                    'targetOrders': item['accounts'][13],

                }
                return output

        print(f'[{datetime.datetime.now()}] find_base_mint: Data not found, returning None!')
        return None

    except Exception as e:
        print(f'[{datetime.datetime.now()}] Error in find_base_mint: {e}')

def find_mint_inner_instructions_by_mintaddress(data, mint_address):
    """
    Finds mint initialization instructions.
    :param data: Transaction data.
    :param mint_address: Mint address to search for.
    :return: Dictionary with LP vault and reserve info, or None.
    """
    try:
        # Get metadata to find inner instructions
        meta = data['result']['meta']['innerInstructions'][0]['instructions']
        # Loop through data
        for item in meta:
            # Check for keys presence
            if('parsed' in item) and ('type' in item['parsed']) and ('info' in item['parsed']) and ('mint' in item['parsed']['info']):
                # Check if instruction matches mint address
                if (item['parsed']['type']=='mintTo') and (item['parsed']['info']['mint'] == mint_address):
                    # Return data
                    data = {
                        'lpVault': item['parsed']['info']['account'],
                        'lpReserve': item['parsed']['info']['amount']
                    }
                    return data

        print(f'[{datetime.datetime.now()}] find_mint_inner_instructions_by_mintaddress: Data not found, returning None!')
        return None

    except Exception as e:
        print(f'[{datetime.datetime.now()}] Error in find_mint_inner_instructions_by_mintaddress: {e}')

def find_initialize_mint_inner_instructions_by_mintaddress(data, mint_address):
    """
    Finds initializeMint instruction data.
    :param data: Transaction data.
    :param mint_address: Mint address.
    :return: Decimals value or None.
    """
    try:
        # Get metadata to find inner instructions
        meta = data['result']['meta']['innerInstructions'][0]['instructions']
        # Loop through data
        for item in meta:
            # Check for keys presence
            if('parsed' in item) and ('type' in item['parsed']) and ('info' in item['parsed']) and ('mint' in item['parsed']['info']):
                # Check if instruction matches mint address
                if (item['parsed']['type']=='initializeMint') and (item['parsed']['info']['mint'] == mint_address):
                    # Return decimals
                    return item['parsed']['info']['decimals']

        print(f'[{datetime.datetime.now()}] find_initialize_mint_inner_instructions_by_mintaddress: Data not found, returning None!')
        return None

    except Exception as e:
        print(f'[{datetime.datetime.now()}] Error in find_initialize_mint_inner_instructions_by_mintaddress: {e}')

def find_transfer_tnstruction_ininner_instructions_by_destination(data, account, program_id):
    """
    Finds token transfer instruction.
    :param data: Transaction data.
    :param account: Destination account.
    :param program_id: Program ID to filter (optional).
    :return: Amount transferred or None.
    """
    try:
        meta = data['result']['meta']['innerInstructions'][0]['instructions']
        # Loop through data
        for item in meta:
        # Check for keys presence
            if ('parsed' in item) and ('type' in item['parsed']) and ('info' in item['parsed']) and ('destination' in item['parsed']['info']):
                # Check condition
                if (item['parsed']['type'] == 'transfer') and (item['parsed']['info']['destination'] == account):
                    if program_id != None:
                        if item['programId'] == program_id:
                            if 'amount' in item['parsed']['info']:
                                return item['parsed']['info']['amount']
                    else:
                        if 'amount' in item['parsed']['info']:
                            return item['parsed']['info']['amount']

        print(f'[{datetime.datetime.now()}] find_transfer_tnstruction_ininner_instructions_by_destination: Data not found, returning None!')
        return None

    except Exception as e:
        print(f'[{datetime.datetime.now()}] Error in find_transfer_tnstruction_ininner_instructions_by_destination: {e}')

def extract_lp_initialization_log_entry_info_from_log_entry(data, first_string = 'Program log: initialize2: InitializeInstruction2'):
    """
    Extracts initialization data from logs.
    :param data: Transaction data.
    :param first_string: Log string to search for.
    :return: Dictionary with extracted data or None.
    """
    try:
        # Get all logs (list)
        log_info = data['result']['meta']['logMessages']
        # Search list for start string
        for item in log_info:
            if item.startswith(first_string):

                # Use regex to extract data inside curly braces
                data_string = re.search(r'{(.+?)}', item).group(1)
                # Remove extra whitespace
                data_string = data_string.strip()
                # Split by comma and create key-value pairs
                key_value_pairs = [pair.strip().split(':') for pair in data_string.split(',')]
                # Create dictionary from pairs
                data_dict = {key.strip(): eval(value.strip()) for key, value in key_value_pairs}
                # Return extracted dictionary
                return data_dict

        print(f'[{datetime.datetime.now()}] extract_lp_initialization_log_entry_info_from_log_entry: Data not found, returning None!')
        return None

    except Exception as e:
        print(f'[{datetime.datetime.now()}] Error in extract_lp_initialization_log_entry_info_from_log_entry: {e}')

def find_pre_balance_token(data, coin):
    """
    Finds pre-transaction token balance.
    :param data: Transaction data.
    :param coin: Token mint address.
    :return: UI token amount or None.
    """
    try:
        meta = data['result']['meta']['preTokenBalances']
        # Loop through data
        for item in meta:
            # Check keys
            if item['mint'] == coin:
                if 'uiTokenAmount' in item:
                    ui_token = item['uiTokenAmount']

                    return ui_token

        print(f'[{datetime.datetime.now()}] find_pre_balance_token: Data not found, returning None!')
        return None

    except Exception as e:
        print(f'[{datetime.datetime.now()}] Error in find_pre_balance_token: {e}')

def find_instructio_by_programId(data, program_id ='675kPX9MHTjS2zt1qfr1NYHuzeLXfQM9H24wFSUt1Mp8'):
    """
    Finds data for a token that was listed.
    :param data: Transaction data.
    :param program_id: ID of the program/pool where it should appear.
    :return: Dictionary containing all pool and token info.
    """
    try:
        # Data to return
        output = {}
        # Instructions to iterate
        instructions = data['result']['transaction']['message']['instructions']
        # Get public key data
        output = find_base_mint(instructions, program_id)

        # Get and add decimals
        inner = find_initialize_mint_inner_instructions_by_mintaddress(data, output['lpMint'])
        if inner!=None:
            output['lpDecimals'] = inner

        # Get and add LP pool info
        mint = find_mint_inner_instructions_by_mintaddress(data, output['lpMint'])
        if mint!=None:
            output.update(mint)

        # Get and add transfer data
        base_transfer_instruction = find_transfer_tnstruction_ininner_instructions_by_destination(data, output['baseVault'], None)
        quote_transfer_instruction = find_transfer_tnstruction_ininner_instructions_by_destination(data, output['quoteVault'], None)
        if base_transfer_instruction != None:
            output['baseReserve'] = base_transfer_instruction
        if quote_transfer_instruction != None:
            output['quoteReserve'] = quote_transfer_instruction

        # Get log data (time, etc.)
        extract = extract_lp_initialization_log_entry_info_from_log_entry(data=data)
        if extract != None and 'open_time' in extract:
            data_time = datetime.datetime.fromtimestamp(int(extract['open_time']))
            str_time = data_time.strftime("%Y-%m-%d %H:%M:%S")
            output['openTime'] = str_time

        # Get base token pre-balance (decimals)
        pre_balance_all = find_pre_balance_token(data, output['baseMint'])
        pre_balance = pre_balance_all['decimals']


        # Determine decimals for base and quote tokens
        base_and_quote = output['baseMint'] == SOL_MINT
        base_decimals = SOL_DECIMALS if base_and_quote else pre_balance
        quote_decimals = pre_balance if base_and_quote else SOL_DECIMALS
        output['baseDecimals'] = base_decimals
        output['quoteDecimals'] = quote_decimals

        return output
    except Exception as e:
        print(f'[{datetime.datetime.now()}] Error in find_instructio_by_programId: {e}')


if __name__ == '__main__':
    a = mainn()
    aa = find_instructio_by_programId(data=a)
    print(aa)
