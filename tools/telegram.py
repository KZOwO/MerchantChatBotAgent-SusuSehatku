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

	def get_file_url(self, file_id: str) -> str:
		"""Get direct download URL for a file_id."""
		url = f"{self.base}/getFile"
		r = requests.get(url, params={"file_id": file_id}, timeout=30)
		r.raise_for_status()
		file_path = r.json()["result"]["file_path"]
		return f"https://api.telegram.org/file/bot{self.token}/{file_path}"

	def download_file(self, file_id: str, dest_path: str) -> str:
		"""Download file by file_id to dest_path."""
		file_url = self.get_file_url(file_id)
		r = requests.get(file_url, timeout=60)
		r.raise_for_status()
		with open(dest_path, "wb") as f:
			f.write(r.content)
		return dest_path

	def delete_webhook(self) -> None:
		"""Clear webhook so getUpdates works."""
		url = f"{self.base}/deleteWebhook"
		r = requests.post(url)
		r.raise_for_status()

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
		webhook_cleared = False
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
			except requests.HTTPError as e:
				status = getattr(e.response, "status_code", None)
				if status == 409 and not webhook_cleared:
					# Telegram returns 409 if a webhook is configured. Clear it once and retry.
					try:
						self.delete_webhook()
						webhook_cleared = True
						continue
					except Exception:
						pass
				import traceback
				print(f"[telegram] polling error: {e}")
				print(traceback.format_exc())
				time.sleep(2)
			except Exception as e:
				import traceback
				print(f"[telegram] polling error: {e}")
				print(traceback.format_exc())
				time.sleep(2)
