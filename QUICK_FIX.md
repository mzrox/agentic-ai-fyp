# Quick Fix Guide

## Issue: Config Table Doesn't Exist

The `agent_config` table doesn't exist in your Supabase database. Here's how to fix it:

### Step 1: Create the Table

1. Go to your Supabase Dashboard
2. Navigate to **SQL Editor**
3. Copy and paste the contents of `CREATE_TABLE.sql`
4. Click **Run** or press `Ctrl+Enter`

### Step 2: Verify

After running the SQL, the backend will automatically use the table. The config should load properly now.

### Alternative: The Backend Works Without the Table

The backend is designed to work even without the table - it will use default values from environment variables. However, to save and load custom configurations, you need to create the table.

## Current Status

✅ Backend is running on port 8000
✅ Frontend is running on port 3000
✅ Error handling improved
✅ Default config works without database table

## Testing

1. **Test Backend**: Visit http://localhost:8000/api/test
   - Should return: `{"status": "ok", "message": "Backend is running"}`

2. **Test Config**: After logging in, click "Show Config"
   - Should load default config (even without table)
   - After creating table, you can save custom configs

3. **Test Chat**: Try sending a message
   - Make sure you're logged in as supervisor or manager
   - Backend should respond (may need API key configured)

## Troubleshooting

### Network Error
- Check if backend is running: `docker compose ps`
- Check backend logs: `docker compose logs backend`
- Test backend directly: http://localhost:8000/api/test

### Config Loading Error
- The table doesn't exist - run the SQL migration
- Or it will use defaults from environment variables

### Authentication Error
- Make sure you're logged in
- Check browser console for token issues
- Verify user has supervisor or manager role

