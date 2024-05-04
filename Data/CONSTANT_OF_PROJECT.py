import os
import base58
from solders.keypair import Keypair
from solders.pubkey import Pubkey
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# RPC Node Endpoints
"""
Backup Endpoints:
SOLANA(main)
'https://api.mainnet-beta.solana.com'
'wss://api.mainnet-beta.solana.com'
"""

RPC_URL = os.getenv('RPC_URL', 'https://api.mainnet-beta.solana.com')  # HTTP Connection
WS_RPC_URL = os.getenv('WS_RPC_URL', 'wss://api.mainnet-beta.solana.com')  # WebSocket Connection

# Lamports per SOL
LAMPORTS_PER_SOL = 1000000000

# Gas price in microlamports = 1000000
GAS_PRICE = 1000000

# Compute Unit Limit for transaction = 200000
GAS_LIMIT = 200000

# Raydium AMM Authority V4
RAY_AUTHORITY_V4 = Pubkey.from_string("5Q544fKrFoe6tsEbD7S8EmxGTJYAKtTVhAW5Q5pge4j1")

# OpenBook Program ID
SERUM_PROGRAM_ID = Pubkey.from_string('srmqPvymJeFKQ4zGQed1GFppgkRHL9kaELCbyksJtPX')

# Raydium V4 Program ID
RAY_V4 = Pubkey.from_string("675kPX9MHTjS2zt1qfr1NYHuzeLXfQM9H24wFSUt1Mp8")

# Payer Wallet Configuration
PAYER_STR = os.getenv('PAYER_PRIVATE_KEY')
if PAYER_STR:
    PAYER = Keypair.from_bytes(base58.b58decode(PAYER_STR))
else:
    # Fallback or raise error if critical
    print("WARNING: PAYER_PRIVATE_KEY not found in environment variables.")
    PAYER = None
