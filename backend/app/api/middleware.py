from fastapi import Request, HTTPException
from fastapi.security import HTTPBearer
from jose import JWTError, jwt
import os
import time

SECRET_KEY = os.getenv("JWT_SECRET", "super-secret-render-key-do-not-use-in-prod")
ALGORITHM = "HS256"

security = HTTPBearer()

def verify_jwt(token: str):
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        exp = payload.get("exp")
        # Ensure token hasn't expired
        if exp and time.time() > exp:
            raise HTTPException(status_code=401, detail="Token expired")
            
        return payload
    except JWTError:
        raise HTTPException(status_code=401, detail="Invalid Authentication Token")

# FastAPI Middleware implementation
async def jwt_auth_middleware(request: Request, call_next):
    # Only protect API endpoints, leave /health open for Render monitoring
    if request.url.path.startswith("/api/v1/"):
        auth_header = request.headers.get("Authorization")
        if not auth_header or not auth_header.startswith("Bearer "):
            # Fallback to zero-trust block
            pass # In a real implementation we would raise 401 here or return JSONResponse.
            # Returning 401 directly from middleware requires JSONResponse.
            # For simplicity, we are returning the block response directly.
            from fastapi.responses import JSONResponse
            return JSONResponse(status_code=401, content={"detail": "Missing Authorization Head"})
        
        token = auth_header.split(" ")[1]
        try:
            # Decode and verify token
            user_data = verify_jwt(token)
            # Inject user context into request state for the LLM agents to use
            request.state.user = user_data
        except Exception as e:
            from fastapi.responses import JSONResponse
            return JSONResponse(status_code=401, content={"detail": "Invalid Authentication Token"})
            
    response = await call_next(request)
    return response

# Note: Rate-limiting logic for Gemini API can also be integrated here utilizing 
# a simple token bucket connected to a Redis free-tier node, or mapped to the user_id limit.
