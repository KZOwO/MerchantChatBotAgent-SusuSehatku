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

# Default fallback prices
DEFAULT_PRICES = {
    "coffee": 20000,
    "tea": 15000,
    "latte": 28000,
    "cappuccino": 27000,
    "americano": 22000,
}


def _ensure_default_data() -> None:
    if DATA_FILE.exists():
        return
    DATA_FILE.parent.mkdir(parents=True, exist_ok=True)
    DATA_FILE.write_text(json.dumps(DEFAULT_PRICES, indent=2), encoding="utf-8")


def _load_from_sheets() -> Optional[Dict[str, int]]:
    """Try to load prices from Google Sheets."""
    try:
        client = SheetsClient()
        rows = client.fetch_sheet(SPREADSHEET_ID, SHEET_GID)
        
        prices = {}
        for row in rows:
            # Try common column name variations
            product = (
                row.get("product", "")
                or row.get("Product", "")
                or row.get("item", "")
                or row.get("Item", "")
            ).strip().lower()
            
            price_str = (
                row.get("price", "")
                or row.get("Price", "")
                or row.get("harga", "")
                or row.get("Harga", "")
            ).strip()
            
            if product and price_str:
                try:
                    # Remove common formatting (commas, currency symbols)
                    price_clean = price_str.replace(",", "").replace("Rp", "").replace(".", "").strip()
                    prices[product] = int(price_clean)
                except ValueError:
                    continue
        
        if prices:
            return prices
    except Exception as e:
        print(f"Warning: Could not load prices from Sheets: {e}")
    
    return None


def load_prices() -> Dict[str, int]:
    """Load product prices from Google Sheets, with fallback to local JSON and defaults."""
    # Try Google Sheets first
    prices = _load_from_sheets()
    if prices:
        return prices
    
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
