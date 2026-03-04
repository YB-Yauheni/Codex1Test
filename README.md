# Telegram bot for contract transactions (Etherscan)

This bot polls Etherscan for transactions of a specific contract address and sends each new transaction to your Telegram chat.

## 1) Create Telegram bot

1. Open **@BotFather** in Telegram.
2. Run `/newbot` and follow steps.
3. Save the bot token.

## 2) Get your Telegram chat ID

- Send a message to your bot.
- Open:
  `https://api.telegram.org/bot<YOUR_BOT_TOKEN>/getUpdates`
- Find `chat.id` in the response.

## 3) Get Etherscan API key

- Create account on Etherscan and generate API key.

## 4) Configure environment variables

```bash
export TELEGRAM_BOT_TOKEN="your_bot_token"
export TELEGRAM_CHAT_ID="your_chat_id"
export ETHERSCAN_API_KEY="your_etherscan_api_key"
export CONTRACT_ADDRESS="0xYourContractAddress"

# Optional
export POLL_SECONDS="30"
export STATE_FILE="state.json"
```

## 5) Install and run

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python bot.py
```

## How it works

- Uses Etherscan `account/txlist` endpoint.
- Checks transaction list every `POLL_SECONDS` seconds.
- Sends only new transactions after the last seen hash.
- Stores last seen transaction hash in `state.json`.

## Notes

- Contract must have verified transaction history on Etherscan.
- If bot is just started and no state exists, it sends only the latest transaction to avoid flooding.
