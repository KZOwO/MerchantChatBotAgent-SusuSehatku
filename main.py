import os
import warnings
import re
import tempfile

# Load environment variables from .env file
from dotenv import load_dotenv
load_dotenv(override=True)

# Suppress Pydantic V2 deprecation warnings from crewai library
warnings.filterwarnings("ignore", category=DeprecationWarning, module="pydantic")

from crew import run_promotion
from router import handle_message
from tools.telegram import TelegramClient
from tools import supabase


def run_cli():
    print(run_promotion())


def run_telegram():
    client = TelegramClient()

    def handler(update):
        message = update.get("message") or update.get("edited_message")
        if not message:
            return None
        user_id = str(message.get("from", {}).get("id", "unknown"))

        # Handle payment proof photo uploads
        if "photo" in message:
            photos = message.get("photo") or []
            caption = message.get("caption", "") or ""
            m = re.search(r"ORD-[A-Za-z0-9_-]+", caption)
            if not m:
                return "Mohon sertakan order_id pada caption (misal: ORD-12345) saat mengirim bukti pembayaran."
            order_id = m.group(0)
            try:
                file_id = photos[-1]["file_id"]  # highest resolution is last
                with tempfile.NamedTemporaryFile(suffix=".jpg", delete=False) as tmp:
                    temp_path = tmp.name
                client.download_file(file_id, temp_path)
                url = supabase.upload_payment_proof(order_id, temp_path)
                try:
                    os.remove(temp_path)
                except Exception:
                    pass
                if url:
                    return f"Terima kasih, bukti pembayaran untuk {order_id} sudah diterima. Link: {url}"
                return "Bukti bayar gagal diunggah. Coba lagi atau hubungi admin."
            except Exception as e:
                return f"Gagal memproses bukti bayar: {e}"

        if "text" in message:
            text = message.get("text", "")
            return handle_message(user_id=user_id, text=text)
        return None

    client.poll(handler)


if __name__ == "__main__":
    if os.getenv("TELEGRAM_BOT_TOKEN"):
        run_telegram()
    else:
        run_cli()
