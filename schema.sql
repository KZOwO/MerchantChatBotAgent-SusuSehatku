-- Supabase Table Schema for Orders
-- Run this in your Supabase SQL Editor (Project Settings > SQL Editor)

CREATE TABLE IF NOT EXISTS orders (
    id TEXT PRIMARY KEY,
    user_id TEXT NOT NULL,
    product TEXT NOT NULL,
    qty INTEGER NOT NULL CHECK (qty > 0),
    price_each INTEGER NOT NULL CHECK (price_each > 0),
    total INTEGER NOT NULL CHECK (total > 0),
    status TEXT NOT NULL DEFAULT 'created',
    created_at BIGINT NOT NULL,
    updated_at BIGINT DEFAULT EXTRACT(EPOCH FROM NOW())::BIGINT
);

-- Create index for faster user lookups
CREATE INDEX IF NOT EXISTS idx_orders_user_id ON orders(user_id);
CREATE INDEX IF NOT EXISTS idx_orders_created_at ON orders(created_at DESC);

-- Enable Row Level Security (RLS) - Optional but recommended
ALTER TABLE orders ENABLE ROW LEVEL SECURITY;

-- Create policy to allow all operations for service role
-- (Your bot will use the service role key)
CREATE POLICY "Enable all operations for service role"
ON orders
FOR ALL
TO service_role
USING (true)
WITH CHECK (true);

-- Optional: Create policy for authenticated users to see only their orders
CREATE POLICY "Users can view their own orders"
ON orders
FOR SELECT
TO authenticated
USING (user_id = auth.uid()::text);

-- Create updated_at trigger
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = EXTRACT(EPOCH FROM NOW())::BIGINT;
    RETURN NEW;
END;
$$ language 'plpgsql';

CREATE TRIGGER update_orders_updated_at
    BEFORE UPDATE ON orders
    FOR EACH ROW
    EXECUTE FUNCTION update_updated_at_column();
