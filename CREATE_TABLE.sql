-- Run this SQL in your Supabase SQL Editor to create the agent_config table

-- Create agent_config table for dynamic chatbot configuration
CREATE TABLE IF NOT EXISTS agent_config (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    provider TEXT DEFAULT 'gemini',
    api_key TEXT,
    model_name TEXT DEFAULT 'gemini-2.5-flash',
    temperature NUMERIC DEFAULT 0.7,
    max_tokens INTEGER DEFAULT 2048,
    system_prompt TEXT DEFAULT '',
    enabled BOOLEAN DEFAULT true,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT now(),
    updated_by UUID REFERENCES users(user_id),
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now(),
    -- Legacy support
    gemini_api_key TEXT
);

-- Create index for faster lookups
CREATE INDEX IF NOT EXISTS idx_agent_config_enabled ON agent_config(enabled);

-- Disable RLS for now (you can enable it later if needed)
ALTER TABLE agent_config DISABLE ROW LEVEL SECURITY;

-- Or if you want RLS enabled, use these policies:
-- ALTER TABLE agent_config ENABLE ROW LEVEL SECURITY;
-- 
-- -- Policy: Only managers can read config
-- CREATE POLICY "Managers can read config"
--     ON agent_config FOR SELECT
--     USING (
--         EXISTS (
--             SELECT 1 FROM users u
--             JOIN fyp_managers fm ON u.user_id = fm.user_id
--             WHERE u.user_id = auth.uid()
--         )
--     );
-- 
-- -- Policy: Only managers can update config
-- CREATE POLICY "Managers can update config"
--     ON agent_config FOR UPDATE
--     USING (
--         EXISTS (
--             SELECT 1 FROM users u
--             JOIN fyp_managers fm ON u.user_id = fm.user_id
--             WHERE u.user_id = auth.uid()
--         )
--     );
-- 
-- -- Policy: Only managers can insert config
-- CREATE POLICY "Managers can insert config"
--     ON agent_config FOR INSERT
--     WITH CHECK (
--         EXISTS (
--             SELECT 1 FROM users u
--             JOIN fyp_managers fm ON u.user_id = fm.user_id
--             WHERE u.user_id = auth.uid()
--         )
--     );

