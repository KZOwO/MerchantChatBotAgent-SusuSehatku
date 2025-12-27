# Supabase Setup Guide

This guide walks you through setting up Supabase for the multiAgentBotProject.

## Step 1: Create Supabase Project

1. Go to [supabase.com](https://supabase.com)
2. Sign up / Log in
3. Click "New Project"
4. Fill in:
   - **Name**: multiAgentBot (or any name)
   - **Database Password**: Choose a strong password
   - **Region**: Choose closest to you
5. Click "Create new project"
6. Wait ~2 minutes for setup

## Step 2: Create Orders Table

1. In your project, go to **SQL Editor** (left sidebar)
2. Click "New query"
3. Copy and paste the entire contents of `schema.sql` from this repo
4. Click "Run" (or press Ctrl+Enter)
5. You should see "Success. No rows returned"

## Step 3: Get Your Credentials

1. Go to **Project Settings** (gear icon, bottom left)
2. Click **API** tab
3. Copy these values:

   **Project URL** (looks like `https://xxxxx.supabase.co`)
   ```
   SUPABASE_URL=https://xxxxx.supabase.co
   ```

   **`service_role` key** (under "Project API keys" - click "Reveal" next to service_role)
   ```
   SUPABASE_KEY=eyJhbGc...very_long_key
   ```

   ⚠️ **Important**: Use the `service_role` key, NOT the `anon` key. The service_role key bypasses Row Level Security and is needed for the bot.

## Step 4: Configure Your Environment

### For Local Development (Windows)

Create a `.env` file in project root:
```env
SUPABASE_URL=https://xxxxx.supabase.co
SUPABASE_KEY=eyJhbGc...your_service_role_key
```

Or set environment variables:
```powershell
set SUPABASE_URL=https://xxxxx.supabase.co
set SUPABASE_KEY=eyJhbGc...your_service_role_key
```

### For Local Development (Linux/Mac)

```bash
export SUPABASE_URL=https://xxxxx.supabase.co
export SUPABASE_KEY=eyJhbGc...your_service_role_key
```

### For Production/Cloud Deployment

Set environment variables in your hosting platform:
- **Heroku**: `heroku config:set SUPABASE_URL=...`
- **Railway**: Add in Variables section
- **Vercel**: Add in Environment Variables
- **Google Cloud Run**: Set via `--set-env-vars`

## Step 5: Test Connection

Run the bot:
```bash
python main.py
```

You should see:
```
✓ Supabase client initialized
```

If you see this, Supabase is working! Try creating an order via Telegram or CLI.

## Step 6: Migrate Existing Data (Optional)

If you have existing orders in `data/orders.json`:

```bash
python migrate_to_supabase.py
```

This will copy all JSON orders to Supabase.

## Verify Data

1. Go to **Table Editor** in Supabase dashboard
2. Click "orders" table
3. You should see your orders!

## Fallback Behavior

- **Supabase configured**: Bot uses Supabase for all operations
- **Supabase NOT configured**: Bot automatically falls back to local JSON
- **Supabase fails**: Bot logs warning and uses JSON fallback

This means your bot works even if Supabase is down or not configured!

## Security Notes

- ✅ Keep `service_role` key secret (don't commit to git)
- ✅ Add `.env` to `.gitignore`
- ✅ Row Level Security is enabled but bypassed by service_role (expected for bot)
- ✅ For public APIs, use `anon` key + proper RLS policies

## Troubleshooting

**"Supabase client not initialized"**
- Check SUPABASE_URL and SUPABASE_KEY are set
- Verify keys are correct (no extra spaces)
- Install supabase: `pip install supabase`

**"Failed to initialize Supabase"**
- Check internet connection
- Verify Project URL is correct
- Try pinging your Supabase URL

**"Insert failed"**
- Check table exists (run schema.sql)
- Verify service_role key, not anon key
- Check table name is "orders" (lowercase)

**Orders not appearing**
- Refresh Table Editor
- Check filters aren't hiding data
- Verify bot is using Supabase (look for "✓ Supabase client initialized" log)

## Free Tier Limits

Supabase free tier includes:
- 500 MB database storage
- 1 GB file storage
- 50,000 monthly active users
- Unlimited API requests

Perfect for course projects and demos!
