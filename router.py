import re
from typing import Optional, Tuple
from crew import run_promotion, run_order, run_status
from tools.guardrails import GuardRails
from tools.conditional_router import ConditionalRouter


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


def _parse_status(text: str) -> Optional[str]:
	# Examples: "status ORD-...", "status for ORD-..."
	m = re.search(r"status\s+(?:for\s+)?([A-Za-z0-9\-_:]+)", text, flags=re.I)
	return m.group(1) if m else None


def handle_message(user_id: str, text: str) -> str:
	# Input validation with guardrails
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
	if any(cmd in t for cmd in ["/start", "help", "/help"]):
		return (
			"Hi! Try commands: 'promo', 'order 2 latte', 'status' or 'status ORD-...'."
		)

	if "promo" in t or t.startswith("/promo"):
		return run_promotion(text=text, use_multi=use_multi)

	if "order" in t or t.startswith("/order"):
		parsed = _parse_order(text)
		if not parsed:
			return (
				"Please specify your order like 'order 2 latte' or 'order cappuccino x1'."
			)
		product, qty = parsed
		return run_order(user_id=user_id, product=product, qty=qty, text=text, use_multi=use_multi)

	if "status" in t or t.startswith("/status"):
		order_id = _parse_status(text)
		return run_status(user_id=user_id, order_id=order_id, text=text, use_multi=use_multi)

	return "I can help with 'promo', 'order <qty> <item>', or 'status'."
