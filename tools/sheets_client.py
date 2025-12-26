import csv
import io
import os
from typing import List, Dict, Optional
import requests


class SheetsClient:
    """Simple Google Sheets client that fetches public sheets via CSV export."""

    def __init__(self):
        self.session = requests.Session()

    def fetch_sheet(
        self, spreadsheet_id: str, gid: str, use_cache: bool = True
    ) -> List[Dict[str, str]]:
        """
        Fetch a Google Sheet as CSV and parse into list of dicts.
        
        Args:
            spreadsheet_id: The spreadsheet ID from the URL
            gid: The sheet/tab ID (gid parameter from URL)
            use_cache: Whether to use cached data on failure
            
        Returns:
            List of row dictionaries with column headers as keys
        """
        csv_url = (
            f"https://docs.google.com/spreadsheets/d/{spreadsheet_id}/export"
            f"?format=csv&gid={gid}"
        )

        try:
            response = self.session.get(csv_url, timeout=10)
            response.raise_for_status()
            
            # Parse CSV
            csv_data = response.text
            reader = csv.DictReader(io.StringIO(csv_data))
            rows = list(reader)
            
            return rows
        except Exception as e:
            print(f"Warning: Failed to fetch Google Sheet: {e}")
            return []

    def fetch_sheet_as_dict(
        self, spreadsheet_id: str, gid: str, key_col: str, value_col: str
    ) -> Dict[str, str]:
        """
        Fetch a sheet and convert to a simple key-value dict.
        
        Args:
            spreadsheet_id: The spreadsheet ID
            gid: The sheet/tab ID
            key_col: Column name to use as keys
            value_col: Column name to use as values
            
        Returns:
            Dictionary mapping key_col values to value_col values
        """
        rows = self.fetch_sheet(spreadsheet_id, gid)
        result = {}
        
        for row in rows:
            key = row.get(key_col, "").strip()
            value = row.get(value_col, "").strip()
            if key and value:
                result[key] = value
        
        return result
