import json
import logging
import os
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import requests
from telegram import Bot


ETHERSCAN_API_URL = "https://api.etherscan.io/api"


@dataclass
class Config:
    telegram_token: str
    telegram_chat_id: str
    etherscan_api_key: str
    contract_address: str
    poll_seconds: int = 30
    state_file: Path = Path("state.json")


def load_config() -> Config:
    required_vars = [
        "TELEGRAM_BOT_TOKEN",
        "TELEGRAM_CHAT_ID",
        "ETHERSCAN_API_KEY",
        "CONTRACT_ADDRESS",
    ]

    missing = [var for var in required_vars if not os.getenv(var)]
    if missing:
        raise RuntimeError(f"Missing required environment variables: {', '.join(missing)}")

    poll_seconds = int(os.getenv("POLL_SECONDS", "30"))
    state_file = Path(os.getenv("STATE_FILE", "state.json"))

    return Config(
        telegram_token=os.environ["TELEGRAM_BOT_TOKEN"],
        telegram_chat_id=os.environ["TELEGRAM_CHAT_ID"],
        etherscan_api_key=os.environ["ETHERSCAN_API_KEY"],
        contract_address=os.environ["CONTRACT_ADDRESS"],
        poll_seconds=poll_seconds,
        state_file=state_file,
    )


def fetch_contract_transactions(config: Config) -> list[dict[str, Any]]:
    params = {
        "module": "account",
        "action": "txlist",
        "address": config.contract_address,
        "startblock": 0,
        "endblock": 99999999,
        "sort": "asc",
        "apikey": config.etherscan_api_key,
    }

    response = requests.get(ETHERSCAN_API_URL, params=params, timeout=20)
    response.raise_for_status()
    payload = response.json()

    status = payload.get("status")
    message = payload.get("message")

    if status not in {"0", "1"}:
        raise RuntimeError(f"Unexpected Etherscan response: {payload}")

    if status == "0" and message != "No transactions found":
        raise RuntimeError(f"Etherscan error: {payload}")

    return payload.get("result", [])


def load_last_seen(state_file: Path) -> str | None:
    if not state_file.exists():
        return None

    with state_file.open("r", encoding="utf-8") as f:
        data = json.load(f)
    return data.get("last_seen_hash")


def save_last_seen(state_file: Path, tx_hash: str) -> None:
    state_file.parent.mkdir(parents=True, exist_ok=True)
    with state_file.open("w", encoding="utf-8") as f:
        json.dump({"last_seen_hash": tx_hash}, f)


def format_tx(tx: dict[str, Any]) -> str:
    tx_hash = tx.get("hash", "")
    from_addr = tx.get("from", "")
    to_addr = tx.get("to", "")
    value_wei = int(tx.get("value", "0"))
    value_eth = value_wei / 10**18
    gas_used = tx.get("gasUsed", "?")
    block_num = tx.get("blockNumber", "?")

    return (
        "🧾 New contract transaction\n"
        f"Hash: {tx_hash}\n"
        f"From: {from_addr}\n"
        f"To: {to_addr}\n"
        f"Value: {value_eth:.6f} ETH\n"
        f"Gas used: {gas_used}\n"
        f"Block: {block_num}\n"
        f"https://etherscan.io/tx/{tx_hash}"
    )


def get_new_transactions(transactions: list[dict[str, Any]], last_seen_hash: str | None) -> list[dict[str, Any]]:
    if not transactions:
        return []

    if not last_seen_hash:
        return [transactions[-1]]

    for index, tx in enumerate(transactions):
        if tx.get("hash") == last_seen_hash:
            return transactions[index + 1 :]

    return [transactions[-1]]


def main() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(message)s",
    )

    config = load_config()
    bot = Bot(token=config.telegram_token)

    last_seen_hash = load_last_seen(config.state_file)
    logging.info("Bot started. Monitoring contract: %s", config.contract_address)

    while True:
        try:
            transactions = fetch_contract_transactions(config)
            new_transactions = get_new_transactions(transactions, last_seen_hash)

            for tx in new_transactions:
                message = format_tx(tx)
                bot.send_message(chat_id=config.telegram_chat_id, text=message)
                last_seen_hash = tx["hash"]
                save_last_seen(config.state_file, last_seen_hash)
                logging.info("Sent transaction %s", last_seen_hash)

        except Exception as exc:
            logging.exception("Polling error: %s", exc)

        time.sleep(config.poll_seconds)


if __name__ == "__main__":
    main()
