# Copilot Instructions for multiAgentBotProject

These notes make AI coding agents productive quickly in this repo. Keep guidance specific to the current code, not aspirational patterns.

## Big Picture
- Architecture: Light-weight CrewAI orchestration with a single `Ollama` LLM. Three flows are implemented: Promotion, Order, and Order Status.
- Entry points: [main.py](../main.py) starts a Telegram bot if `TELEGRAM_BOT_TOKEN` is set; otherwise it runs a CLI demo.
- Orchestration: [router.py](../router.py) parses messages (promo/order/status) and calls the appropriate runner in [crew.py](../crew.py).
- Runners: [crew.py](../crew.py) builds the shared LLM, constructs an agent and a single task per request, then runs `Crew(...).kickoff()`.
- Domain logic: [agents/](../agents) defines agents; [tasks/tasks.py](../tasks/tasks.py) defines task descriptions; [tools/](../tools) holds integrations and simple data stores.

## Core Flow
- LLM setup: [crew.py](../crew.py) `build_llm()` uses [tools/model_provider.py](../tools/model_provider.py) with multi-provider support (Ollama, Gemini, OpenAI) and automatic fallback.
- Input validation: [router.py](../router.py) uses [tools/guardrails.py](../tools/guardrails.py) to validate and sanitize all inputs.
- Conditional routing: [tools/conditional_router.py](../tools/conditional_router.py) analyzes complexity/language and selects optimal model per request.
- Promotion: [crew.py](../crew.py) `run_promotion()` uses [sop_reader.py](../tools/sop_reader.py) and [price_reader.py](../tools/price_reader.py), then runs a `Promotion Agent` with a single task from [tasks/tasks.py](../tasks/tasks.py).
- Order: [router.py](../router.py) extracts product/qty; [crew.py](../crew.py) `run_order()` prices the item, persists to [tools/supabase.py](../tools/supabase.py) (file-backed fallback), then runs an `Order Agent` to craft the confirmation.
- Status: [crew.py](../crew.py) `run_status()` fetches the latest or specific order and runs a `Status Agent` to reply.
- Multi-model: Complex queries use `run_with_multi_model()` which executes across multiple providers and merges via [tools/response_merger.py](../tools/response_merger.py).

## Run Locally
- Prereqs: Python 3.10+, [Ollama](https://ollama.com) running with the `llama3.1:8b` model available.
- Install deps (no requirements file yet):
  ```bash
  pip install crewai langchain-community ollama requests
  ```
- Pull the model once if needed:
  ```bash
  ollama run llama3.1:8b
  ```
- CLI demo (prints a promo reply):
  ```bash
  python main.py
  ```
- Telegram bot (set env var first):
  ```bash
  set TELEGRAM_BOT_TOKEN=YOUR_TOKEN
  python main.py
  ```

## Conventions
- Single shared LLM per request: Each runner builds one `Ollama` and passes to the agent.
- Deterministic-ish outputs: `temperature=0.3`; mirror this for new agents unless justified otherwise.
- One-agent-one-task: Each user action is handled by a single agent with a single focused task.

## Adding Functionality
- New agent: add a factory in [agents/](../agents) and wire it in a new `run_*` helper in [crew.py](../crew.py).
- New task: add a task builder to [tasks/tasks.py](../tasks/tasks.py) and pass concrete context (e.g., order data) into the description.
- Tools: add or extend helpers in [tools/](../tools). Keep network/IO outside agents; agents should focus on wording.
- Routing: extend [router.py](../router.py) parsing rules to map incoming messages to the new runner.

## Integration Points
- [tools/price_reader.py](../tools/price_reader.py): fetches prices from Google Sheets (CSV export), with JSON and hardcoded fallbacks.
- [tools/sop_reader.py](../tools/sop_reader.py): fetches SOP and promo from Google Sheets, rotating daily fallback.
- [tools/sheets_client.py](../tools/sheets_client.py): simple CSV-based Google Sheets fetcher (public sheets).
- [tools/supabase.py](../tools/supabase.py): real Supabase PostgreSQL client with automatic JSON fallback for local dev. Set `SUPABASE_URL` and `SUPABASE_KEY` to enable cloud persistence.
- [tools/telegram.py](../tools/telegram.py): minimal long-polling Telegram Bot API client using `requests`.
- [tools/model_provider.py](../tools/model_provider.py): LLM factory supporting Ollama, Gemini, OpenAI with fallback chain.
- [tools/guardrails.py](../tools/guardrails.py): input validation, output quality checks, XSS sanitization.
- [tools/conditional_router.py](../tools/conditional_router.py): complexity/language analysis for intelligent routing.
- [tools/response_merger.py](../tools/response_merger.py): strategies for merging/comparing multi-model outputs.

## Gotchas
- Ensure Ollama is running before `python main.py`; otherwise the LLM call will fail.
- LangChain import path uses `langchain_community.llms.Ollama` (new namespace).
- Telegram polling is basic; avoid running multiple instances with the same token.

## Examples
- See `run_order()` and `run_status()` in [crew.py](../crew.py) for how to gather data first, then delegate wording to agents via tasks.

If any of these sections feel incomplete (e.g., once you implement the stubs), tell me what changed and I’ll tighten the guidance accordingly.