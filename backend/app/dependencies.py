
# backend/app/dependencies.py

import motor.motor_asyncio #async MongoDB driver
from bson.objectid import ObjectId
import os 
import redis.asyncio as redis 
from typing import Optional 

# For JWTs and password hashing
from passlib.context import CryptContext 
from jose import JWTError, jwt 
from fastapi.security import OAuth2PasswordBearer  #extract jwt token from request
from fastapi import HTTPException, status, Depends 
from datetime import datetime, timedelta 


# --- MongoDB Configuration ---
MONGO_DETAILS = os.getenv("MONGO_DETAILS", "mongodb://mongodb:27017") 

client = motor.motor_asyncio.AsyncIOMotorClient(MONGO_DETAILS)
database = client.tickets

# --- MongoDB Collections ---
ticket_collection = database.get_collection("tickets_collection")
user_collection = database.get_collection("users_collection") 


# --- Redis Client Configuration 

REDIS_URL = os.getenv("REDIS_URL", "redis://redis:6379") 
global_redis_client_instance = None # Will hold the connected Redis client


#Transforms a MongoDB document into a dict
def ticket_helper(ticket) -> dict:
    return {
        "id": str(ticket["_id"]),
        "title": ticket["title"],
        "description": ticket["description"],
        "category": ticket["category"],
        "status": ticket["status"],
        "created": ticket["created"],
        "image_url": ticket.get("image_url")
    }


# Authentication Utilities---

# Password Hashing uses bcrypt
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# JWT Configuration Parameters
SECRET_KEY = os.getenv("SECRET_KEY", "your-super-long-and-random-secret-key-that-you-must-change-in-production") 
ALGORITHM = "HS256" 
ACCESS_TOKEN_EXPIRE_MINUTES = 30 

# OAuth2PasswordBearer: Configures how FastAPI extracts the JWT from the request header.
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="api/login") 

# --- Password Hashing Functions ---
def verify_password(plain_password: str, hashed_password: str) -> bool:
    return pwd_context.verify(plain_password, hashed_password)

def get_password_hash(password: str) -> str:
    return pwd_context.hash(password)

# --- JWT Token Functions ---
def create_access_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode.update({"exp": expire}) 
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt

async def decode_access_token(token: str) -> Optional[dict]:
    """Decodes and validates a JWT access token."""
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"}, 
    )
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        
        return payload
    except JWTError: 
        raise credentials_exception


# Redis Connection Management for Lifespan and Dependency Injection 
async def connect_redis():
    """Initializes the global Redis client connection."""
    global global_redis_client_instance
    try:
        # Create a Redis client instance from the URL
        global_redis_client_instance = redis.Redis(
            host=os.getenv("REDIS_HOST", "redis"), 
            port=int(os.getenv("REDIS_PORT", 6379)),
            decode_responses=True # Auto-decode responses to UTF-8 strings
        )
        await global_redis_client_instance.ping() # Test connection to Redis server
        print("Connected to Redis!")
    except Exception as e:
        print(f"Could not connect to Redis: {e}")
        global_redis_client_instance = None # Set to None if connection fails

async def disconnect_redis():
    """Closes the global Redis client connection."""
    global global_redis_client_instance
    if global_redis_client_instance:
        await global_redis_client_instance.close() 
        print("Disconnected from Redis!")
    global_redis_client_instance = None 

# FastAPI Dependency to get the Redis client
async def get_redis_client() -> Optional[redis.Redis]: 
    """Provides a Redis client instance to FastAPI route handlers."""
    if not global_redis_client_instance:
        print("Warning: Redis client not available via dependency (connection failed at startup).")
        yield None # Yield None if Redis is not available, allow graceful fallback in routes
    else:
        yield global_redis_client_instance


# --- FastAPI Dependency for Current Authenticated User (Authorization) ---
async def get_current_user(token: str = Depends(oauth2_scheme)):
    """
    Dependency that authenticates the user by validating the JWT token
    and retrieving their details from the user collection.
    """
    # Import UserInDB here to prevent potential circular import issues at top-level
    from .models import UserInDB 

    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    
    # Decode and validate token payload
    token_payload = await decode_access_token(token)
    if token_payload is None: # decode_access_token raises exception if invalid
        raise credentials_exception

    username = token_payload.get("sub") # 'sub' claim (subject) usually holds a unique identifier (like username)
    if username is None:
        raise credentials_exception

    # Fetch user from database based on username (from token payload)
    user_in_db_doc = await user_collection.find_one({"username": username})
    if user_in_db_doc is None:
        # As a fallback if token 'sub' was actually an email:
        user_in_db_doc = await user_collection.find_one({"email": username})

    if user_in_db_doc is None: # If user not found in DB
        raise credentials_exception

    # Convert fetched MongoDB dict to UserInDB Pydantic model for type safety
    try:
        user_model = UserInDB.model_validate(user_in_db_doc) # Pydantic v2 validation
    except Exception as e:
        print(f"Error validating user from DB against UserInDB schema: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error processing user data from database"
        )
        
    return user_model