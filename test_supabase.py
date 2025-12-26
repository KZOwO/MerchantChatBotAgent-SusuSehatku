"""Quick test script to verify Supabase connection."""
from tools.supabase import _is_supabase_enabled

if __name__ == "__main__":
    print(f"Supabase client initialized: {_is_supabase_enabled()}")
