import redis.asyncio as redis
import os
import logging

logger = logging.getLogger(__name__)

# Use env var or default for local development
REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")

# Global Redis pool
_redis_pool = None

async def get_redis_client() -> redis.Redis:
    """
    Returns a connected async Redis client.
    Initializes the connection pool if it hasn't been created yet.
    """
    global _redis_pool
    if _redis_pool is None:
        _redis_pool = redis.ConnectionPool.from_url(REDIS_URL, decode_responses=True)
    
    return redis.Redis(connection_pool=_redis_pool)

async def close_redis_client():
    """
    Closes the global Redis connection pool.
    """
    global _redis_pool
    if _redis_pool is not None:
        await _redis_pool.disconnect()
        _redis_pool = None
