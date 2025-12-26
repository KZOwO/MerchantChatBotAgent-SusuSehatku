from crewai import Agent


def build_status_agent(llm) -> Agent:
	return Agent(
		role="Order Status Agent",
		goal=(
			"Inform the user of order status clearly and provide a brief next step."
		),
		backstory=(
			"You can look up recent orders and explain their status in one or two "
			"short sentences."
		),
		llm=llm,
	)
