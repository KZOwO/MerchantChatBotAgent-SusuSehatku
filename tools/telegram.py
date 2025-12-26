import os
import time
from typing import Callable, Dict, Any, Optional
import requests


class TelegramClient:
	def __init__(self, token: Optional[str] = None):
		self.token = token or os.getenv("TELEGRAM_BOT_TOKEN")
		if not self.token:
			raise RuntimeError("TELEGRAM_BOT_TOKEN is required in environment")
		self.base = f"https://api.telegram.org/bot{self.token}"

	def send_message(self, chat_id: int, text: str) -> Dict[str, Any]:
		url = f"{self.base}/sendMessage"
		r = requests.post(url, json={"chat_id": chat_id, "text": text})
		r.raise_for_status()
		return r.json()

	def get_updates(self, offset: Optional[int] = None, timeout: int = 25) -> Dict[str, Any]:
		url = f"{self.base}/getUpdates"
		params = {"timeout": timeout}
		if offset is not None:
			params["offset"] = offset
		r = requests.get(url, params=params, timeout=timeout + 5)
		r.raise_for_status()
		return r.json()

	def poll(self, handler: Callable[[Dict[str, Any]], Optional[str]]):
		offset = None
		while True:
			try:
				data = self.get_updates(offset=offset)
				for update in data.get("result", []):
					offset = update["update_id"] + 1
					reply = handler(update)
					if reply:
						message = update.get("message") or update.get("edited_message")
						if message and "chat" in message:
							self.send_message(message["chat"]["id"], reply)
			except Exception as e:
				# Brief backoff on error
				time.sleep(2)
