# multiAgentBotProject

A multi-agent Telegram bot built with CrewAI and Ollama, featuring promotion, ordering, and status tracking flows with Google Sheets integration.

## Architecture

- **Entry Point**: [main.py](main.py) — Starts Telegram bot (if `TELEGRAM_BOT_TOKEN` set) or runs CLI demo
- **Routing**: [router.py](router.py) — Parses messages and dispatches to appropriate agent flow
- **Orchestration**: [crew.py](crew.py) — Assembles agents + tasks and runs CrewAI workflows
- **Agents**: [agents/](agents) — Domain-specific agents (Promotion, Order, Status)
- **Tasks**: [tasks/tasks.py](tasks/tasks.py) — Task definitions with context injection
- **Tools**: [tools/](tools) — External integrations (Telegram, Google Sheets, persistence)

## Features

- **Multi-Agent System**: Three specialized agents (Promotion, Order, Status) with distinct goals
- **Multi-Model Support**: Ollama (local), Google Gemini, OpenAI with automatic fallback
- **GuardRails**: Input validation, output quality checks, XSS prevention
- **Conditional Routing**: Intelligent model selection based on complexity, language, task type
- **Response Merging**: Compare and merge outputs from multiple models
- **Promotion Flow**: Explains daily promotions and menu pricing
- **Order Flow**: Handles product orders, validates pricing, creates order records
- **Status Flow**: Retrieves and reports order status by ID or latest for user
- **Google Sheets Integration**: Fetches prices and SOPs from shared spreadsheets with fallback
- **Flexible Persistence**: Real Supabase PostgreSQL database with automatic JSON fallback

## Quick Start

### Prerequisites (Required)

- Python 3.10+
- [Ollama](https://ollama.com) running locally with `llama3.1:8b` model

### Installation

```bash
# Install dependencies
pip install -r requirements.txt

# Pull Ollama model (first time only)
ollama run llama3.1:8b
```

### Supabase Setup (Optional - Recommended for Production)

For persistent cloud storage, set up Supabase:

1. Create free account at [supabase.com](https://supabase.com)
2. Create new project
3. Run [schema.sql](schema.sql) in SQL Editor
4. Get credentials from Project Settings → API
5. Set environment variables:

```bash
# Windows
set SUPABASE_URL=https://your-project.supabase.co
set SUPABASE_KEY=your-service-role-key

# Linux/Mac
export SUPABASE_URL=https://your-project.supabase.co
export SUPABASE_KEY=your-service-role-key
```

**Detailed setup**: See [SUPABASE_SETUP.md](SUPABASE_SETUP.md)

**Without Supabase**: Bot automatically uses local JSON storage (`data/orders.json`)

### Run CLI Demo

```bash
python main.py
```

This prints a promotion message to test the setup.

### Run Telegram Bot

```bash
# Windows
set TELEGRAM_BOT_TOKEN=YOUR_BOT_TOKEN
python main.py

# Linux/Mac
export TELEGRAM_BOT_TOKEN=YOUR_BOT_TOKEN
python main.py
```

### Bot Commands

- `promo` or `/promo` — Get today's promotions and menu
- `order 2 latte` — Order products (qty + product name)
- `order cappuccino x3` — Alternative order syntax
- `status` — Check your latest order status
- `status ORD-123-456` — Check specific order by ID
- `help` or `/help` — Show available commands

## Configuration

### Environment Variables

**Telegram & Core**
- `TELEGRAM_BOT_TOKEN` — Telegram bot token (required for bot mode)
- `LLM_TEMPERATURE` — Temperature setting (default: `0.3`)

**Model Providers**
- `MODEL_PROVIDER` — Primary provider: `ollama`, `gemini`, or `openai` (default: `ollama`)
- `OLLAMA_MODEL` — Ollama model name (default: `llama3.1:8b`)
- `GEMINI_MODEL` — Gemini model name (default: `gemini-1.5-flash`)
- `GOOGLE_API_KEY` — Google AI API key (required for Gemini)
- `OPENAI_MODEL` — OpenAI model name (default: `gpt-3.5-turbo`)
- `OPENAI_API_KEY` — OpenAI API key (required for OpenAI)

**Data Sources**
- `PRICE_SHEET_ID` — Google Sheets spreadsheet ID for prices
- `PRICE_SHEET_GID` — Sheet GID for price data
- `SOP_SHEET_ID` — Google Sheets spreadsheet ID for SOP
- `SOP_SHEET_GID` — Sheet GID for SOP data

**Supabase (Optional - Production Ready)**
- `SUPABASE_URL` — Your Supabase project URL (e.g., `https://xxx.supabase.co`)
- `SUPABASE_KEY` — Service role key from Supabase (for full access)

> **Note**: If Supabase credentials are not set, the bot automatically falls back to local JSON storage in `data/orders.json`. This allows easy local development without cloud dependencies.

### Google Sheets Setup

The bot can fetch prices and SOPs from Google Sheets. Ensure your sheets are:

1. **Public** (anyone with link can view), or
2. Use a service account for private sheets (future enhancement)

**Expected Sheet Format for Prices**:
| product | price |
|---------|-------|
| coffee  | 20000 |
| latte   | 28000 |

**Expected Sheet Format for SOP**:
| key | value |
|-----|-------|
| promo | Daily Special: Free extra shot |
| order_sop | Confirm item and quantity... |

Column names are case-insensitive; alternatives like "Product", "Item", "Harga" are supported.

## Project Structure

```
multiAgentBotProject/
├── main.py                 # Entry point (CLI or Telegram)
├── crew.py                 # Agent/task orchestration & runners
├── router.py               # Message parsing & routing
├── requirements.txt        # Python dependencies
├── agents/                 # Agent factories
│   ├── promotion.py
│   ├── order.py
│   └── status.py
├── tasks/                  # Task builders
│   └── tasks.py
├── tools/                  # External integrations & utilities
│   ├── telegram.py         # Telegram Bot API client
│   ├── sheets_client.py    # Google Sheets CSV fetcher
│   ├── price_reader.py     # Price data loader
│   ├── sop_reader.py       # SOP & promo loader
│   ├── supabase.py         # Order persistence (JSON-backed)
│   ├── model_provider.py   # Multi-model factory with fallback
│   ├── guardrails.py       # Input/output validation
│   ├── conditional_router.py # Intelligent routing logic
│   └── response_merger.py  # Multi-model response merging
├── data/                   # Local fallback data
│   ├── prices.json         # Default pricing
│   └── orders.json         # Order records
└── .github/
    └── copilot-instructions.md  # AI agent guidance
```

## Advanced Features

### Multi-Model Support

The system supports multiple LLM providers:

```bash
# Use Ollama (local, default)
python main.py

# Use Google Gemini
export GOOGLE_API_KEY=your_key
export MODEL_PROVIDER=gemini
python main.py

# Use OpenAI
export OPENAI_API_KEY=your_key
export MODEL_PROVIDER=openai
python main.py
```

**Automatic Fallback**: If primary model fails, system tries other providers.

**Multi-Model Comparison**: Complex queries automatically use multiple models and merge responses.

### Conditional Routing

The system analyzes messages and selects optimal models:

- **Simple queries** → Fast local Ollama
- **Complex queries** → More powerful Gemini/OpenAI
- **Indonesian language** → Multilingual models preferred
- **Critical tasks** (orders) → Multi-model validation

### GuardRails

- **Input validation**: Blocks malicious patterns, limits length
- **Output quality**: Scores responses, filters low-quality outputs
- **Rate limiting**: Prevents abuse (placeholder, implement with Redis)
- **XSS prevention**: Sanitizes outputs for safe display

## Development

### Adding New Agents

1. Create agent factory in `agents/your_agent.py`
2. Define task builder in `tasks/tasks.py`
3. Add runner function in `crew.py`
4. Wire routing in `router.py`

### Conventions

- **Single LLM per request**: Each runner builds one `Ollama` instance
- **One agent, one task**: Each user action handled by focused agent/task pair
- **Tools handle I/O**: Keep network/data access in tools; agents focus on wording

See [.github/copilot-instructions.md](.github/copilot-instructions.md) for detailed guidance.

## Troubleshooting

- **"Ollama connection failed"**: Ensure Ollama is running (`ollama serve`)
- **"Model not found"**: Pull the model (`ollama run llama3.1:8b`)
- **"Import requests error"**: Install dependencies (`pip install -r requirements.txt`)
- **Google Sheets 403/404**: Verify sheet is public or check IDs

## License

Educational project for Multi Agent System course, Telkom University.
