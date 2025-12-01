# FORT - Solana Trading Bot

[![Python 3.11+](https://img.shields.io/badge/python-3.11+-blue.svg)](https://www.python.org/downloads/)
[![Solana](https://img.shields.io/badge/Solana-Mainnet-green.svg)](https://solana.com/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

**FORT** is a specialized, high-performance trading bot for the Solana blockchain. It bypasses standard RPC polling by listening directly to the blockchain's event stream, allowing for millisecond-latency reactions to new Raydium pool creations.

[Русская версия](README_ru.md) | [English](README.md)

---

## ⚙️ Architecture & How It Works

Unlike slow bots that repeatedly ask "Is there a new pool?", FORT uses a push-based Event Driven architecture:

1.  **Log Subscription (WebSocket)**: The bot opens a secure WebSocket connection to the Solana RPC node and subscribes to `logsSubscribe` for the Raydium Liquidity Pool V4 program (`675k...`).
2.  **Regex Parsing**: Instead of decoding full blocks, it instantly parses incoming log strings for the `initialize2` instruction using optimized Regex patterns.
3.  **Instant Filtering**: Detected pools are immediately checked against your liquidity criteria (Min/Max SOL) and "Time Since Open" to avoid dead or fake pools.
4.  **Transaction Bundling (Jito + Priority)**:
    - **Priority Fees**: Dynamically adds Compute Unit Price (MicroLamports) to outbid other transactions.
    - **Jito Tips**: Automatically appends a transfer instruction to the **Jito Tip Account** within the same transaction. This incentivizes Jito validators to include your transaction in the next block, bypassing network congestion.

---

## 🚀 Key Features

- **⚡ Zero-Latency Sniping**: Reacts to pool creation in the same block it is announced.
- **🧵 Multithreaded Trading Core**: Every active trade runs in its own isolated thread. You can monitor 10 different tokens simultaneously while the UI remains responsive.
- **📱 Telegram Command Center**: Full control via Telegram. No need to touch the server console.
- **🛡️ Safety First**:
  - Private keys are **never** saved to disk (loaded from RAM/Env).
  - Whitelist system for Telegram users.

---

## 📦 Installation & Setup

### 1. Prerequisites
- Python 3.11 or higher.
- A fast Solana RPC Node (Helius, QuickNode, or similar) supporting WSS.

### 2. Setup
```bash
git clone https://github.com/yourusername/fort-solana-raydium-sniper.git
cd fort-solana-raydium-sniper
pip install -r requirements.txt
```

### 3. Configuration
Create a `.env` file:
```bash
cp .env.example .env
```

**Critical Settings (.env):**
```ini
# Your Wallet Private Key (Base58)
PAYER_PRIVATE_KEY=...

# Telegram Bot Token (from @BotFather)
TELEGRAM_BOT_TOKEN=...

# RPC Connection (HTTPS and WSS)
RPC_URL=https://mainnet.helius-rpc.com/?api-key=...
WS_RPC_URL=wss://mainnet.helius-rpc.com/?api-key=...
```

### 4. Access Control (Important!)
Edit `TelBot/DataStorage.py` to set your Telegram User ID. Otherwise, the bot will ignore you.
```python
# TelBot/DataStorage.py
WHITE_LIST = ['YOUR_TELEGRAM_ID']
ROOT_LIST = ['YOUR_TELEGRAM_ID'] # Admin rights
PASSWORD = 'YOUR_SECRET_PASSWORD'
```

### 5. Launch
```bash
python main.py
```

---

## 🎮 User Guide

1. **Start**: Send `/start` to the bot.
2. **Auth**: Enter the password configured in `DataStorage.py`.
3. **Menu Overview**:
   - **Start Scanner**: Activates the WebSocket listener. The bot will now watch for new pools and auto-buy if filters are met.
   - **Settings**:
     - **Liquidity**: Set Min/Max SOL (e.g., `50 1000` means buy only if pool has between 50 and 1000 SOL).
     - **Threads**: Max concurrent trades (default 3).
     - **Auto-Buy %**: What % of your wallet balance to use for each snipe.
     - **Auto-Sell %**: Profit target (e.g., 50%).
   - **Threads**: Shows active monitoring tasks. Each bought token gets a thread that watches price and sells at target.
   - **Manual Buy**: Paste a Pool ID (Pair Address) to buy immediately.

---

## ⚠️ Disclaimer

This tool interacts with the Solana blockchain using real funds. 
- **Jito Tips**: The bot sends tips to Jito validators. Ensure your wallet has enough SOL.
- **Risks**: Sniping new pairs is high-risk (rug pulls, honeypots). Use proper risk management.
- **Liability**: The developer is not responsible for any financial losses.

---

Made with ❤️ for the DeFi community
