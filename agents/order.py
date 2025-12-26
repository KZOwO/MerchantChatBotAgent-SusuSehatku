from crewai import Agent


def build_order_agent(llm) -> Agent:
	return Agent(
		role="Order Agent",
		goal=(
			"Help the user place an order by confirming item, quantity, and price; "
			"then summarize and provide order id."
		),
		backstory=(
			"You are a precise and polite ordering assistant. "
			"You verify details and communicate totals succinctly."
		),
		llm=llm,
	)
