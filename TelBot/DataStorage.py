import os

from telegram import Update
from telegram.ext import ContextTypes
from dataclasses import dataclass

@dataclass
class DataStorages:
    pass

# Default password if not set in env (Recommended to change)
PASSWORD = 'A'

# Access Control List - REPLACE WITH YOUR TELEGRAM IDs
WHITE_LIST =[
    'YOUR_TELEGRAM_ID_HERE', 
    'ANOTHER_ID_HERE'
]

# Root/Admin List - REPLACE WITH YOUR TELEGRAM IDs
ROOT_LIST = [
    'YOUR_TELEGRAM_ID_HERE'
]

# Dialog States
PASS_STATE = 0                      
AUTH_STATE = 1                      
WORKING_STATE = 2                   
INPUT_BUY_TOKEN_STATE = 3           
BUY_TOKEN_STATE = 4                 
INPUT_SELL_TOKEN_STATE = 5          
INPUT_SELL_TOKEN_TRANS_STATE = 6    
SETTING_STATE = 7                   
INPUT_COUNT_THREAD = 8              
INPUT_LIQUIDITY_SOL = 9             
INPUT_PROCENT_AUTOSELL = 10         
INPUT_PROCENT_AUTOBUY = 11          
INPUT_MIN_MAX_TIME = 13             
INPUT_PAYER_KEY = 14                
INPUT_RPC = 15                      
