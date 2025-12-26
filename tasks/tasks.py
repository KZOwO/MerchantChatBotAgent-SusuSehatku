from typing import Dict, Any
from crewai import Task


def promotion_task(agent, promo_text: str, products: Dict[str, int]) -> Task:
	menu_lines = "\n".join([f"- {k.title()}: Rp{v:,}" for k, v in products.items()])
	desc = (
		"You are helping a customer understand today's promotion and menu.\n\n"
		f"Today's Promotion:\n{promo_text}\n\n"
		f"Menu (IDR):\n{menu_lines}\n\n"
		"Respond in 2-4 short sentences. Offer one friendly suggestion."
	)
	return Task(description=desc, expected_output="Short friendly promo summary", agent=agent)


def order_task(agent, order: Dict[str, Any]) -> Task:
	desc = (
		"Confirm the order details clearly in one paragraph.\n\n"
		f"Order ID: {order['id']}\n"
		f"Item: {order['product']} x {order['qty']}\n"
		f"Price each: Rp{order['price_each']:,}\n"
		f"Total: Rp{order['total']:,}\n\n"
		"Politely state next steps and expected preparation time (assume 5-10 minutes)."
	)
	return Task(description=desc, expected_output="Concise confirmation message", agent=agent)


def status_task(agent, order: Dict[str, Any]) -> Task:
	desc = (
		"Explain the current order status in 1-2 short sentences and include the order id.\n\n"
		f"Order ID: {order['id']}\n"
		f"Status: {order['status']}\n"
		f"Item: {order['product']} x {order['qty']} (Total Rp{order['total']:,})\n"
	)
	return Task(description=desc, expected_output="Short status update", agent=agent)
