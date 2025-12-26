import os
import warnings

# Load environment variables from .env file
from dotenv import load_dotenv
load_dotenv()

# Suppress Pydantic V2 deprecation warnings from crewai library
warnings.filterwarnings("ignore", category=DeprecationWarning, module="pydantic")

from crew import run_promotion
from router import handle_message
from tools.telegram import TelegramClient


def run_cli():
    print(run_promotion())


def run_telegram():
    client = TelegramClient()

    def handler(update):
        message = update.get("message") or update.get("edited_message")
        if not message or "text" not in message:
            return None
        user_id = str(message.get("from", {}).get("id", "unknown"))
        text = message.get("text", "")
        return handle_message(user_id=user_id, text=text)

    client.poll(handler)


if __name__ == "__main__":
    if os.getenv("TELEGRAM_BOT_TOKEN"):
        run_telegram()
    else:
        run_cli()
