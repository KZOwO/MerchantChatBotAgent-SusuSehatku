import json
import os
from pathlib import Path
from typing import Any, Dict, Optional, List
import time

# Load environment variables from .env file
from dotenv import load_dotenv
load_dotenv()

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


def _create_order_json(user_id: str, product: str, qty: int, price_each: int) -> Dict[str, Any]:
	"""Create order in local JSON file."""
	orders = _load_orders()
	order_id = f"ORD-{int(time.time())}-{len(orders)+1}"
	total = price_each * qty
	rec = {
		"id": order_id,
		"user_id": user_id,
		"product": product,
		"qty": qty,
		"price_each": price_each,
		"total": total,
		"status": "created",
		"created_at": int(time.time()),
	}
	orders.append(rec)
	_save_orders(orders)
	return rec


def _get_order_json(order_id: str) -> Optional[Dict[str, Any]]:
	"""Get order from local JSON file."""
	orders = _load_orders()
	for o in orders:
		if o["id"] == order_id:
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

def _create_order_supabase(user_id: str, product: str, qty: int, price_each: int) -> Dict[str, Any]:
	"""Create order in Supabase."""
	order_id = f"ORD-{int(time.time())}-{len(user_id)}"
	total = price_each * qty
	rec = {
		"id": order_id,
		"user_id": user_id,
		"product": product,
		"qty": qty,
		"price_each": price_each,
		"total": total,
		"status": "created",
		"created_at": int(time.time()),
	}
	
	result = _supabase_client.table("orders").insert(rec).execute()
	return result.data[0] if result.data else rec


def _get_order_supabase(order_id: str) -> Optional[Dict[str, Any]]:
	"""Get order from Supabase."""
	result = _supabase_client.table("orders").select("*").eq("id", order_id).execute()
	return result.data[0] if result.data else None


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


# ==================== Public API with Fallback ====================

def create_order(user_id: str, product: str, qty: int, price_each: int) -> Dict[str, Any]:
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
			return _create_order_supabase(user_id, product, qty, price_each)
	except Exception as e:
		print(f"Warning: Supabase create failed, using fallback: {e}")
	
	return _create_order_json(user_id, product, qty, price_each)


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
			return _get_order_supabase(order_id)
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
