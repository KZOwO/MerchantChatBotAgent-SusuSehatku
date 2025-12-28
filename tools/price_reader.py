import json
import os
from pathlib import Path
from typing import Optional, Dict
from tools.sheets_client import SheetsClient

DATA_FILE = Path(__file__).resolve().parent.parent / "data" / "prices.json"
SPREADSHEET_ID = os.getenv(
    "PRICE_SHEET_ID", "1IgIBrFgIONzcOmQpeyJqhRLcIRVV9NVg-6YIuPyhsAY"
)
SHEET_GID = os.getenv("PRICE_SHEET_GID", "1809065051")

# Default fallback prices (Susu Sehatku product line)
# Keys are lowercased for lookup; include both product codes and plain names.
DEFAULT_PRICES = {
    # Full Cream
    "ss-fc-200": 8000,
    "susu sehatku full cream 200ml": 8000,
    "ss-fc-500": 11000,
    "susu sehatku full cream 500ml": 11000,
    "ss-fc-1000": 18000,
    "susu sehatku full cream 1l": 18000,
    "ss-fc-2000": 35000,
    "susu sehatku full cream 2l": 35000,
    # Cokelat
    "ss-ch-200": 8500,
    "susu sehatku cokelat 200ml": 8500,
    "ss-ch-500": 11500,
    "susu sehatku cokelat 500ml": 11500,
    "ss-ch-1000": 20000,
    "susu sehatku cokelat 1l": 20000,
    "ss-ch-2000": 37000,
    "susu sehatku cokelat 2l": 37000,
    # Stroberi
    "ss-sb-500": 11500,
    "susu sehatku stroberi 500ml": 11500,
    "ss-sb-1000": 20000,
    "susu sehatku stroberi 1l": 20000,
    # Matcha
    "ss-mt-500": 12000,
    "susu sehatku matcha 500ml": 12000,
    "ss-mt-1000": 21000,
    "susu sehatku matcha 1l": 21000,
    # Low Fat
    "ss-lf-500": 11500,
    "susu sehatku low fat 500ml": 11500,
    "ss-lf-1000": 19000,
    "susu sehatku low fat 1l": 19000,
    "ss-lf-2000": 36000,
    "susu sehatku low fat 2l": 36000,
    # Lactose Free
    "ss-lac-1000": 22000,
    "susu sehatku lactose-free 1l": 22000,
    # Gold (lansia)
    "ss-gold-1000": 25000,
    "susu sehatku gold 1l": 25000,
    # Organic
    "ss-or-1000": 26000,
    "susu sehatku organic 1l": 26000,
    # Plant-based Oat
    "ss-pl-oat-1000": 28000,
    "susu sehatku plant-based oat 1l": 28000,
    # Plant-based Almond
    "ss-pl-alm-1000": 30000,
    "susu sehatku plant-based almond 1l": 30000,
    # Diabetes Friendly
    "ss-db-1000": 24000,
    "susu sehatku diabetes friendly 1l": 24000,
    # Lite
    "ss-lite-1000": 19000,
    "susu sehatku lite 1l": 19000,
    # Klepon
    "ss-klp-1000": 21000,
    "susu sehatku klepon 1l": 21000,
    # Cookies
    "ss-ck-1000": 21000,
    "susu sehatku cookies 1l": 21000,
    # Gift Box
    "ss-gift-box": 75000,
    "susu sehatku gift box mix": 75000,
}


def _ensure_default_data() -> None:
    if DATA_FILE.exists():
        return
    DATA_FILE.parent.mkdir(parents=True, exist_ok=True)
    DATA_FILE.write_text(json.dumps(DEFAULT_PRICES, indent=2), encoding="utf-8")


def _load_from_sheets() -> Optional[Dict[str, int]]:
    """Try to load prices from Google Sheets."""
    # Disabled Sheets loading; rely on local JSON to avoid stale coffee data
    return None
    
    return None


def load_prices() -> Dict[str, int]:
    """Load product prices from Google Sheets, with fallback to local JSON and defaults."""
    # Try Google Sheets first
    # Disabled in this build; always use local data
    prices = None
    
    # Fallback to local JSON
    _ensure_default_data()
    try:
        with open(DATA_FILE, "r", encoding="utf-8") as f:
            return {k.lower(): int(v) for k, v in json.load(f).items()}
    except Exception:
        # Final fallback to hardcoded defaults
        return DEFAULT_PRICES.copy()

def get_price(product_name: str) -> Optional[int]:
	"""Return price in IDR for a product, or None if not found."""
	prices = load_prices()
	return prices.get(product_name.lower())


def list_products() -> Dict[str, int]:
	return load_prices()
