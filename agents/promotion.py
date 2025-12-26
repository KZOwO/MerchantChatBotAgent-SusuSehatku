from crewai import Agent


def build_promotion_agent(llm) -> Agent:
	return Agent(
		role="Promotion Agent",
		goal=(
			"Explain current promotions and menu prices clearly and persuasively "
			"while keeping answers concise."
		),
		backstory=(
			"You are a friendly cafe assistant who knows today's promo and prices. "
			"You keep answers short, factual, and proactive."
		),
		llm=llm,
	)
