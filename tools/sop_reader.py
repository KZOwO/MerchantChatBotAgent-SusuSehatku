import os
from datetime import datetime
from typing import Optional
from tools.sheets_client import SheetsClient

SPREADSHEET_ID = os.getenv(
    "SOP_SHEET_ID", "1IgIBrFgIONzcOmQpeyJqhRLcIRVV9NVg-6YIuPyhsAY"
)
SHEET_GID = os.getenv("SOP_SHEET_GID", "1809065051")

# Default fallback promo messages
DEFAULT_PROMOS = {
    "weekend": "Promo Susu Sehatku Weekend: Beli 2 botol 1L, gratis 1 cup yoghurt.",
    "midweek": "Midweek Deal: Diskon 15% untuk Susu Sehatku Cokelat 1L.",
    "default": "Spesial Hari Ini: Gratis es gelas untuk setiap pembelian Susu Sehatku 1L.",
}

DEFAULT_ORDER_SOP = (
    "Order SOP: Confirm item and quantity, summarize price, then ask for "
    "final confirmation. After confirmed, create order and share order ID."
)


def _load_from_sheets() -> Optional[dict]:
    """Try to load SOP data from Google Sheets."""
    try:
        client = SheetsClient()
        rows = client.fetch_sheet(SPREADSHEET_ID, SHEET_GID)
        
        data = {}
        for row in rows:
            # Look for key-value pairs in the sheet
            key = (
                row.get("key", "")
                or row.get("Key", "")
                or row.get("type", "")
                or row.get("Type", "")
            ).strip().lower()
            
            value = (
                row.get("value", "")
                or row.get("Value", "")
                or row.get("text", "")
                or row.get("Text", "")
            ).strip()
            
            if key and value:
                data[key] = value
        
        if data:
            return data
    except Exception as e:
        print(f"Warning: Could not load SOP from Sheets: {e}")
    
    return None


def get_today_promo() -> str:
    """Get today's promo from Sheets or use rotating fallback."""
    # Try loading from Sheets
    sheet_data = _load_from_sheets()
    if sheet_data:
        # Look for promo-related keys
        day = datetime.utcnow().weekday()
        if day in (5, 6) and "weekend_promo" in sheet_data:
            return sheet_data["weekend_promo"]
        elif day in (2, 3) and "midweek_promo" in sheet_data:
            return sheet_data["midweek_promo"]
        elif "daily_promo" in sheet_data:
            return sheet_data["daily_promo"]
        elif "promo" in sheet_data:
            return sheet_data["promo"]
    
    # Fallback to rotating default
    day = datetime.utcnow().weekday()
    if day in (5, 6):
        return DEFAULT_PROMOS["weekend"]
    if day in (2, 3):
        return DEFAULT_PROMOS["midweek"]
    return DEFAULT_PROMOS["default"]


def get_order_sop() -> str:
    """Get order SOP from Sheets or use default."""
    sheet_data = _load_from_sheets()
    if sheet_data:
        return sheet_data.get("order_sop", sheet_data.get("sop", DEFAULT_ORDER_SOP))
    return DEFAULT_ORDER_SOP
