import re
from typing import Optional, Tuple
from crew import run_promotion, run_order, run_status
from tools.guardrails import GuardRails
from tools.conditional_router import ConditionalRouter
from tools import supabase

# Simple in-memory state for pending order forms per user
PENDING_ORDERS = {}

ORDER_FORM_PROMPT = (
	"Silakan lengkapi form pemesanan berikut:\n"
	"1) Nama lengkap:\n"
	"2) Produk yang dipesan:\n"
	"3) Jumlah (integer >= 1):\n"
	"4) Alamat pengiriman lengkap:\n"
	"5) Catatan (opsional):"
)

def _parse_order(text: str) -> Optional[Tuple[str, int]]:
	t = text.lower().strip()
	# Examples: "order 2 latte", "order latte x2", "order cappuccino 1"
	m = re.search(r"order\s+(\d+)\s+([a-z ]+)", t)
	if m:
		qty = int(m.group(1))
		product = m.group(2).strip()
		return product, max(1, qty)

	m = re.search(r"order\s+([a-z ]+)\s*x\s*(\d+)", t)
	if m:
		product = m.group(1).strip()
		qty = int(m.group(2))
		return product, max(1, qty)

	# Fallback: "order latte"
	m = re.search(r"order\s+([a-z ]+)$", t)
	if m:
		return m.group(1).strip(), 1

	return None


def _parse_status(text: str) -> Tuple[Optional[str], Optional[str]]:
	"""
	Extract order_id or customer name from status request.
	Examples supported:
	- "status ORD-123"
	- "status order id ORD-123"
	- "status order atas nama Budi"
	"""
	order_id = None
	name = None

	# Find explicit order_id (ORD-...); require dash to avoid matching word "order"
	m_id = re.search(r"\bORD-[A-Za-z0-9_-]+", text, flags=re.I)
	if m_id:
		order_id = m_id.group(0)
	else:
		# Fallback: after 'order id' phrase
		m_id2 = re.search(r"order\s+id\s+([A-Za-z0-9\-_:]+)", text, flags=re.I)
		if m_id2:
			order_id = m_id2.group(1)

	# Find name after 'atas nama ...'
	m_name = re.search(r"atas nama\s+([A-Za-z0-9 .'-]+)", text, flags=re.I)
	if m_name:
		name = m_name.group(1).strip()

	return order_id, name


def _parse_order_form(text: str) -> Tuple[Optional[dict], list]:
	lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
	data = {
		"customer_name": "",
		"product": "",
		"quantity": 0,
		"address": "",
		"notes": "",
		"telegram_username": "",
	}
	for ln in lines:
		lw = ln.lower()
		if "nama" in lw:
			val = re.sub(r"^\d+\)?\.?\s*nama[^:]*:\s*", "", ln, flags=re.I)
			data["customer_name"] = val.strip() or data["customer_name"]
		elif "produk" in lw:
			val = re.sub(r"^\d+\)?\.?\s*produk[^:]*:\s*", "", ln, flags=re.I)
			data["product"] = val.strip() or data["product"]
		elif "jumlah" in lw or "qty" in lw or "kuantitas" in lw:
			val = re.sub(r"^\d+\)?\.?\s*(jumlah|qty|kuantitas)[^:]*:\s*", "", ln, flags=re.I)
			try:
				data["quantity"] = max(1, int(val.strip()))
			except Exception:
				pass
		elif "alamat" in lw:
			val = re.sub(r"^\d+\)?\.?\s*alamat[^:]*:\s*", "", ln, flags=re.I)
			data["address"] = val.strip() or data["address"]
		elif "catatan" in lw or "note" in lw:
			val = re.sub(r"^\d+\)?\.?\s*catatan[^:]*:\s*", "", ln, flags=re.I)
			data["notes"] = val.strip() or data["notes"]

	# Fallback: try positional if lines are 5 entries without labels
	if len(lines) >= 4 and not data["customer_name"] and not data["product"] and data["quantity"] == 0 and not data["address"]:
		data["customer_name"] = lines[0]
		data["product"] = lines[1]
		try:
			data["quantity"] = max(1, int(lines[2]))
		except Exception:
			data["quantity"] = 0
		data["address"] = lines[3]
		if len(lines) > 4:
			data["notes"] = lines[4]

	missing = []
	for key, label in [
		("customer_name", "nama lengkap"),
		("product", "produk"),
		("quantity", "jumlah"),
		("address", "alamat"),
	]:
		if not data[key] or (key == "quantity" and data[key] <= 0):
			missing.append(label)

	if missing:
		return None, missing

	return data, []


def handle_message(user_id: str, text: str) -> str:
	# Input validation with guardrails
	raw_text = text
	validation = GuardRails.validate_input(text)
	if not validation["valid"]:
		return f"Invalid input: {validation['reason']}"
	
	# Use sanitized input
	text = validation["sanitized"]
	
	# Check rate limit
	if not GuardRails.check_rate_limit(user_id):
		return "Too many requests. Please wait a moment."
	
	# Analyze message for routing
	routing_info = ConditionalRouter.analyze_message(text)
	use_multi = routing_info.get("use_multi_model", False)
	
	t = text.lower().strip()
	# If user is filling an order form
	if user_id in PENDING_ORDERS:
		# Use raw text to preserve line breaks for parsing
		form_data, missing = _parse_order_form(raw_text)
		if missing or not form_data:
			return "Data belum lengkap. Mohon lengkapi: " + ", ".join(missing or ["nama", "produk", "jumlah", "alamat"]) + ".\n\n" + ORDER_FORM_PROMPT
		# Clear pending state
		PENDING_ORDERS.pop(user_id, None)
		return run_order(
			user_id=user_id,
			product=form_data["product"],
			qty=form_data["quantity"],
			text=text,
			customer_name=form_data.get("customer_name", ""),
			address=form_data.get("address", ""),
			notes=form_data.get("notes", ""),
			chat_id=str(user_id),
			telegram_username=form_data.get("telegram_username", ""),
		)

	if any(cmd in t for cmd in ["/start", "help", "/help"]):
		return (
			"Hi! Try commands: 'promo', 'order 2 latte', 'status' or 'status ORD-...'."
		)

	if "promo" in t or t.startswith("/promo"):
		return run_promotion(text=text, use_multi=use_multi)

	if "status" in t or t.startswith("/status"):
		order_id, name = _parse_status(text)
		if name and not order_id:
			ord_rec = supabase.get_latest_order_by_customer_name(name)
			if not ord_rec:
				return f"Saya belum menemukan pesanan atas nama {name}."
			return run_status(user_id=user_id, order_id=ord_rec.get("order_id"), text=text, use_multi=use_multi)
		return run_status(user_id=user_id, order_id=order_id, text=text, use_multi=use_multi)

	if "order" in t or t.startswith("/order"):
		parsed = _parse_order(text)
		if not parsed:
			# Start form flow
			PENDING_ORDERS[user_id] = True
			return ORDER_FORM_PROMPT
		product, qty = parsed
		return run_order(user_id=user_id, product=product, qty=qty, text=text, use_multi=use_multi)

	# Indonesian order intent keywords
	if any(kw in t for kw in ["pesan", "memesan", "beli"]):
		PENDING_ORDERS[user_id] = True
		return ORDER_FORM_PROMPT

	# Default: arahkan ke agen promo (bahasa Indonesia)
	return run_promotion(text=text, use_multi=use_multi)
