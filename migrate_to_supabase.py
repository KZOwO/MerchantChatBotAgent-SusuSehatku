"""
Migration utility to transfer orders from local JSON to Supabase.
Run this script once after setting up Supabase to migrate existing data.

Usage:
    python migrate_to_supabase.py
"""
import json
import os
import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).resolve().parent))

from tools import supabase


def migrate_json_to_supabase():
    """Migrate all orders from local JSON file to Supabase."""
    
    # Check if Supabase is configured
    if not os.getenv("SUPABASE_URL") or not os.getenv("SUPABASE_KEY"):
        print("❌ Error: SUPABASE_URL and SUPABASE_KEY must be set")
        print("\nSet them like this:")
        print("  set SUPABASE_URL=https://your-project.supabase.co")
        print("  set SUPABASE_KEY=your-service-role-key")
        return
    
    # Check if Supabase is enabled
    if not supabase._is_supabase_enabled():
        print("❌ Error: Supabase client not initialized")
        print("Make sure supabase package is installed: pip install supabase")
        return
    
    # Load local orders
    orders_file = Path(__file__).resolve().parent / "data" / "orders.json"
    if not orders_file.exists():
        print("ℹ️  No local orders.json found - nothing to migrate")
        return
    
    try:
        with open(orders_file, "r", encoding="utf-8") as f:
            local_orders = json.load(f)
    except Exception as e:
        print(f"❌ Error reading orders.json: {e}")
        return
    
    if not local_orders:
        print("ℹ️  orders.json is empty - nothing to migrate")
        return
    
    print(f"📦 Found {len(local_orders)} orders to migrate")
    
    # Migrate each order
    migrated = 0
    skipped = 0
    errors = 0
    
    for order in local_orders:
        order_id = order.get("id")
        
        # Check if order already exists in Supabase
        try:
            existing = supabase._get_order_supabase(order_id)
            if existing:
                print(f"  ⏭️  Skipping {order_id} (already exists)")
                skipped += 1
                continue
        except Exception as e:
            print(f"  ⚠️  Error checking {order_id}: {e}")
        
        # Insert order into Supabase
        try:
            supabase._supabase_client.table("orders").insert(order).execute()
            print(f"  ✓ Migrated {order_id}")
            migrated += 1
        except Exception as e:
            print(f"  ❌ Failed to migrate {order_id}: {e}")
            errors += 1
    
    print("\n" + "="*50)
    print(f"✅ Migration complete!")
    print(f"   Migrated: {migrated}")
    print(f"   Skipped:  {skipped}")
    print(f"   Errors:   {errors}")
    print("="*50)
    
    if migrated > 0:
        print("\n💡 Tip: You can now set SUPABASE_URL and SUPABASE_KEY in production")
        print("   and your bot will automatically use Supabase instead of JSON")


if __name__ == "__main__":
    print("="*50)
    print("   JSON to Supabase Migration Tool")
    print("="*50)
    print()
    migrate_json_to_supabase()
