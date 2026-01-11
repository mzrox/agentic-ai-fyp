# Debugging Network Errors

## Quick Checks

### 1. Check if Backend is Running
```bash
curl http://localhost:8000/api/test
```
Should return: `{"status":"ok","message":"Backend is running"}`

### 2. Check Browser Console
Open browser DevTools (F12) and check:
- **Console tab**: Look for errors
- **Network tab**: Check if requests are being made and what the response is

### 3. Check API URL
The frontend should be using: `http://localhost:8000`
- Check browser console for: `"Sending request to: http://localhost:8000/api/chat"`
- Check browser console for: `"Loading config from: http://localhost:8000/api/config"`

### 4. Check Authentication
- Make sure you're logged in
- Check browser console for: `"Supabase client initialized"`
- Check if token exists: Look for `"No session or access token"` errors

## Common Issues

### Issue 1: CORS Error
**Symptom**: `Access-Control-Allow-Origin` error in console

**Fix**: Already fixed in code - CORS allows all origins

### Issue 2: Network Error (No Response)
**Symptom**: `Network Error` or `Failed to fetch`

**Possible Causes**:
1. Backend not running - Check: `docker compose ps`
2. Wrong API URL - Check browser console logs
3. Firewall blocking - Check Windows Firewall

**Fix**:
```bash
# Restart containers
docker compose restart

# Check logs
docker compose logs backend
docker compose logs frontend
```

### Issue 3: 401 Unauthorized
**Symptom**: `401` status code

**Possible Causes**:
1. Not logged in
2. Token expired
3. Invalid token

**Fix**: Logout and login again

### Issue 4: 403 Forbidden
**Symptom**: `403` status code

**Possible Causes**:
1. User doesn't have supervisor/manager role
2. Token doesn't have correct permissions

**Fix**: Make sure user has supervisor or manager role in database

## Step-by-Step Debugging

1. **Open Browser DevTools** (F12)
2. **Go to Console tab**
3. **Try to load config or send a message**
4. **Look for these logs**:
   - `"Supabase client initialized"`
   - `"Loading config from: ..."`
   - `"Sending request to: ..."`
   - Any error messages

5. **Go to Network tab**
6. **Filter by "api"**
7. **Click on the failed request**
8. **Check**:
   - Request URL
   - Request Headers (especially Authorization)
   - Response (if any)
   - Status Code

## Test Endpoints

### Test Backend (No Auth Required)
```
GET http://localhost:8000/api/test
```

### Test Config (Auth Required)
```
GET http://localhost:8000/api/config
Headers: Authorization: Bearer <token>
```

### Test Chat (Auth Required)
```
POST http://localhost:8000/api/chat
Headers: Authorization: Bearer <token>
Body: {"message": "hello", "conversation_id": null}
```

## Manual Testing

1. **Test Backend Directly**:
   ```bash
   curl http://localhost:8000/api/test
   ```

2. **Test with Token** (get token from browser console):
   ```bash
   curl -H "Authorization: Bearer YOUR_TOKEN" http://localhost:8000/api/config
   ```

3. **Check Container Logs**:
   ```bash
   docker compose logs backend --tail 50
   docker compose logs frontend --tail 50
   ```

## Still Not Working?

1. **Check if containers are running**:
   ```bash
   docker compose ps
   ```

2. **Restart everything**:
   ```bash
   docker compose down
   docker compose up -d
   ```

3. **Check environment variables**:
   ```bash
   # In backend container
   docker compose exec backend env | grep SUPABASE
   
   # In frontend container  
   docker compose exec frontend env | grep NEXT_PUBLIC
   ```

4. **Check ports**:
   - Backend should be on: `localhost:8000`
   - Frontend should be on: `localhost:3000`

5. **Try accessing directly**:
   - Backend: http://localhost:8000/api/test
   - Frontend: http://localhost:3000

