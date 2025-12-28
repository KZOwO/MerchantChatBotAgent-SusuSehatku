import json
import os
from pathlib import Path
from typing import Any, Dict, Optional, List
import time

# Load environment variables from .env file
from dotenv import load_dotenv
load_dotenv(override=True)

# Supabase imports (optional - graceful degradation)
try:
	from supabase import create_client, Client
	SUPABASE_AVAILABLE = True
except ImportError:
	SUPABASE_AVAILABLE = False
	Client = None  # Define Client as None if import fails

_ORDERS_FILE = Path(__file__).resolve().parent.parent / "data" / "orders.json"

# Supabase configuration
SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_KEY = os.getenv("SUPABASE_KEY")  # Use service_role key for full access
PAYMENT_PROOF_BUCKET = os.getenv("PAYMENT_PROOF_BUCKET", "payment-proofs")

# Initialize Supabase client if credentials available
_supabase_client = None
if SUPABASE_AVAILABLE and SUPABASE_URL and SUPABASE_KEY:
	try:
		_supabase_client = create_client(SUPABASE_URL, SUPABASE_KEY)
		print("✓ Supabase client initialized")
	except Exception as e:
		print(f"Warning: Failed to initialize Supabase: {e}")
		_supabase_client = None


def _is_supabase_enabled() -> bool:
	"""Check if Supabase is configured and available."""
	return _supabase_client is not None


# ==================== JSON Fallback Functions ====================

def _ensure_store():
	if _ORDERS_FILE.exists():
		return
	_ORDERS_FILE.parent.mkdir(parents=True, exist_ok=True)
	_ORDERS_FILE.write_text(json.dumps([], indent=2), encoding="utf-8")


def _load_orders():
	_ensure_store()
	return json.loads(_ORDERS_FILE.read_text(encoding="utf-8"))


def _save_orders(items):
	_ORDERS_FILE.write_text(json.dumps(items, indent=2), encoding="utf-8")


def _create_order_json(user_id: str, product: str, qty: int, price_each: int, extra: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
	"""Create order in local JSON file."""
	orders = _load_orders()
	order_id = f"ORD-{int(time.time())}-{len(orders)+1}"
	total = price_each * qty
	rec = {
		"order_id": order_id,
		"user_id": user_id,
		"product": product,
		"qty": qty,
		"quantity": qty,
		"price_each": price_each,
		"total": total,
		"total_price": total,
		"status": "created",
		"payment_status": "waiting_verification",
		"delivery_status": "waiting",
		"created_at": int(time.time()),
		"updated_at": int(time.time()),
	}
	if extra:
		rec.update(extra)
	orders.append(rec)
	_save_orders(orders)
	return rec


def _get_order_json(order_id: str) -> Optional[Dict[str, Any]]:
	"""Get order from local JSON file."""
	orders = _load_orders()
	for o in orders:
		if o.get("order_id") == order_id or o.get("id") == order_id:
			return o
	return None


def _get_latest_order_json(user_id: str) -> Optional[Dict[str, Any]]:
	"""Get latest order for user from local JSON file."""
	orders = _load_orders()
	latest = None
	for o in orders:
		if o.get("user_id") == user_id:
			if latest is None or o.get("created_at", 0) > latest.get("created_at", 0):
				latest = o
	return latest


# ==================== Supabase Functions ====================

def _create_order_supabase(user_id: str, product: str, qty: int, price_each: int, extra: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
	"""Create order in Supabase (new schema)."""
	order_id = f"ORD-{int(time.time())}-{len(user_id)}"
	total = price_each * qty
	extra = extra or {}

	payload = {
		"order_id": order_id,
		"customer_name": extra.get("customer_name", ""),
		"telegram_username": extra.get("telegram_username", ""),
		"address": extra.get("address", ""),
		"product": product,
		"product_id": extra.get("product_id"),
		"quantity": qty,
		"total_price": total,
		"payment_status": extra.get("payment_status", "waiting_verification"),
		"delivery_status": extra.get("delivery_status", "waiting"),
		"delivery_date": extra.get("delivery_date"),
		"delivery_time": extra.get("delivery_time"),
		"notes": extra.get("notes", ""),
		"payment_proof_url": extra.get("payment_proof_url"),
		"chat_id": extra.get("chat_id", ""),
		"customer_id": extra.get("customer_id"),
	}

	result = _supabase_client.table("orders").insert(payload).execute()
	inserted = result.data[0] if result.data else payload
	# Enrich response with calculation fields for downstream use
	inserted["price_each"] = price_each
	inserted["product"] = product
	inserted["qty"] = qty
	inserted.setdefault("order_id", order_id)
	return inserted


def upload_payment_proof(order_id: str, file_path: str) -> Optional[str]:
	"""
	Upload a payment proof image to Supabase storage and update the order record.
	Returns the public URL if successful.
	"""
	if not _is_supabase_enabled():
		print("Supabase belum dikonfigurasi; tidak bisa mengunggah bukti bayar.")
		return None
	try:
		from pathlib import Path
		import mimetypes
		path = Path(file_path)
		if not path.exists():
			raise FileNotFoundError(f"File not found: {file_path}")

		bucket = PAYMENT_PROOF_BUCKET
		object_name = f"{order_id}/{path.name}"  # keep files under order_id folder
		content_type, _ = mimetypes.guess_type(path.name)
		# Upload to storage (supabase-py expects file=Path/bytes and path=object name)
		_supabase_client.storage.from_(bucket).upload(
			path=object_name,
			file=path.read_bytes(),
			file_options={
				"content-type": content_type or "application/octet-stream",
				"cache-control": "3600",
				"upsert": "true",
			},
		)
		# URL format aligned with n8n example (no '/public' segment)
		public_url = f"{SUPABASE_URL}/storage/v1/object/{bucket}/{object_name}"

		# Update order record
		_supabase_client.table("orders").update({"payment_proof_url": public_url}).eq("order_id", order_id).execute()
		print(f"[order] Bukti bayar terunggah untuk {order_id}: {public_url}")
		return public_url
	except Exception as e:
		import traceback
		print(f"Peringatan: gagal unggah bukti bayar: {e}")
		traceback.print_exc()
		return None


def _get_order_supabase(order_id: str) -> Optional[Dict[str, Any]]:
	"""Get order from Supabase."""
	try:
		result = _supabase_client.table("orders").select("*").eq("order_id", order_id).limit(1).execute()
		if result.data:
			return result.data[0]
		print(f"[order] Supabase: order_id {order_id} tidak ditemukan (0 row).")
		return None
	except Exception as e:
		print(f"Peringatan: Supabase get order_id {order_id} gagal: {e}")
		return None


def _get_latest_order_supabase(user_id: str) -> Optional[Dict[str, Any]]:
	"""Get latest order for user from Supabase."""
	result = (
		_supabase_client.table("orders")
		.select("*")
		.eq("user_id", user_id)
		.order("created_at", desc=True)
		.limit(1)
		.execute()
	)
	return result.data[0] if result.data else None


def _get_latest_order_by_name_supabase(customer_name: str) -> Optional[Dict[str, Any]]:
	"""Get latest order by customer name from Supabase (case-insensitive match)."""
	try:
		result = (
			_supabase_client.table("orders")
			.select("*")
			.ilike("customer_name", f"%{customer_name}%")
			.order("created_at", desc=True)
			.limit(1)
			.execute()
		)
		if result.data:
			return result.data[0]
		print(f"[order] Supabase: tidak ada order untuk nama mengandung '{customer_name}'.")
		return None
	except Exception as e:
		print(f"Peringatan: Supabase get by name '{customer_name}' gagal: {e}")
		return None


# ==================== Public API with Fallback ====================

def create_order(user_id: str, product: str, qty: int, price_each: int, extra: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
	"""
	Create an order. Uses Supabase if configured, falls back to local JSON.
	
	Args:
		user_id: User identifier
		product: Product name
		qty: Quantity
		price_each: Price per item in IDR
		
	Returns:
		Created order record
	"""
	try:
		if _is_supabase_enabled():
			rec = _create_order_supabase(user_id, product, qty, price_each, extra)
			print(f"[order] Tersimpan di Supabase: {rec.get('order_id', rec.get('id'))} ({rec.get('product')}) x{rec.get('quantity', rec.get('qty'))}")
			return rec
	except Exception as e:
		print(f"Peringatan: Gagal simpan ke Supabase, pakai fallback JSON: {e}")
	
	rec = _create_order_json(user_id, product, qty, price_each, extra)
	print(f"[order] Tersimpan di JSON lokal: {rec.get('order_id', rec.get('id'))} ({rec.get('product')}) x{rec.get('quantity', rec.get('qty'))}")
	return rec


def get_order(order_id: str) -> Optional[Dict[str, Any]]:
	"""
	Get order by ID. Uses Supabase if configured, falls back to local JSON.
	
	Args:
		order_id: Order identifier
		
	Returns:
		Order record or None if not found
	"""
	try:
		if _is_supabase_enabled():
			rec = _get_order_supabase(order_id)
			if rec is None:
				print(f"[order] Supabase lookup gagal untuk {order_id}, coba fallback JSON.")
			else:
				return rec
	except Exception as e:
		print(f"Warning: Supabase get failed, using fallback: {e}")
	
	return _get_order_json(order_id)


def get_latest_order_for_user(user_id: str) -> Optional[Dict[str, Any]]:
	"""
	Get latest order for user. Uses Supabase if configured, falls back to local JSON.
	
	Args:
		user_id: User identifier
		
	Returns:
		Latest order record or None if no orders found
	"""
	try:
		if _is_supabase_enabled():
			return _get_latest_order_supabase(user_id)
	except Exception as e:
		print(f"Warning: Supabase get latest failed, using fallback: {e}")
	
	return _get_latest_order_json(user_id)


def get_latest_order_by_customer_name(customer_name: str) -> Optional[Dict[str, Any]]:
	"""
	Get latest order by customer name. Uses Supabase if configured, falls back to local JSON.
	"""
	name_l = (customer_name or "").strip().lower()
	if not name_l:
		return None
	try:
		if _is_supabase_enabled():
			return _get_latest_order_by_name_supabase(name_l)
	except Exception as e:
		print(f"Peringatan: Supabase get by name failed, using fallback: {e}")
	# JSON fallback
	orders = _load_orders()
	best = None
	for o in orders:
		n = (o.get("customer_name", "") or "").lower()
		if name_l in n:
			if best is None or o.get("created_at", 0) > best.get("created_at", 0):
				best = o
	return best


def get_all_orders_for_user(user_id: str) -> List[Dict[str, Any]]:
	"""
	Get all orders for user. Uses Supabase if configured, falls back to local JSON.
	
	Args:
		user_id: User identifier
		
	Returns:
		List of order records
	"""
	try:
		if _is_supabase_enabled():
			result = (
				_supabase_client.table("orders")
				.select("*")
				.eq("user_id", user_id)
				.order("created_at", desc=True)
				.execute()
			)
			return result.data if result.data else []
	except Exception as e:
		print(f"Warning: Supabase get all failed, using fallback: {e}")
	
	# JSON fallback
	orders = _load_orders()
	return [o for o in orders if o.get("user_id") == user_id]


def update_order_status(order_id: str, status: str) -> bool:
	"""
	Update order status. Uses Supabase if configured, falls back to local JSON.
	
	Args:
		order_id: Order identifier
		status: New status value
		
	Returns:
		True if update successful
	"""
	try:
		if _is_supabase_enabled():
			result = (
				_supabase_client.table("orders")
				.update({"status": status})
				.eq("id", order_id)
				.execute()
			)
			return bool(result.data)
	except Exception as e:
		print(f"Warning: Supabase update failed, using fallback: {e}")
	
	# JSON fallback
	orders = _load_orders()
	for o in orders:
		if o["id"] == order_id:
			o["status"] = status
			_save_orders(orders)
			return True
	return False
