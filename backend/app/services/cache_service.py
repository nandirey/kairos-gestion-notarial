import json
import logging
from typing import Any, Optional, Protocol
import redis.asyncio as redis
from redis.asyncio.client import Redis

logger = logging.getLogger(__name__)

class CacheServiceProtocol(Protocol):
    async def get(self, key: str) -> Optional[Any]:
        ...
        
    async def set(self, key: str, value: Any, ttl: int = 300) -> bool:
        ...
        
    async def delete(self, key: str) -> bool:
        ...
        
    async def delete_pattern(self, pattern: str) -> bool:
        ...

class RedisCacheService:
    _redis_client: Optional[Redis] = None
    
    @classmethod
    def initialize(cls, redis_url: str = "redis://localhost:6379"):
        if cls._redis_client is None:
            try:
                cls._redis_client = redis.from_url(redis_url, decode_responses=True)
                logger.info("Redis cache initialized successfully.")
            except Exception as e:
                logger.error(f"Failed to initialize Redis: {e}")
                
    @classmethod
    async def close(cls):
        if cls._redis_client:
            await cls._redis_client.close()
            cls._redis_client = None

    def __init__(self, prefix: str = "kairos:"):
        self.prefix = prefix

    def _make_key(self, key: str) -> str:
        return f"{self.prefix}{key}"

    async def get(self, key: str) -> Optional[Any]:
        if not self._redis_client:
            return None
        
        try:
            full_key = self._make_key(key)
            data = await self._redis_client.get(full_key)
            if data:
                return json.loads(data)
            return None
        except Exception as e:
            logger.error(f"Cache GET error: {e}")
            return None

    async def set(self, key: str, value: Any, ttl: int = 300) -> bool:
        if not self._redis_client:
            return False
            
        try:
            full_key = self._make_key(key)
            data = json.dumps(value)
            await self._redis_client.setex(full_key, ttl, data)
            return True
        except Exception as e:
            logger.error(f"Cache SET error: {e}")
            return False

    async def delete(self, key: str) -> bool:
        if not self._redis_client:
            return False
            
        try:
            full_key = self._make_key(key)
            await self._redis_client.delete(full_key)
            return True
        except Exception as e:
            logger.error(f"Cache DELETE error: {e}")
            return False

    async def delete_pattern(self, pattern: str) -> bool:
        """Deletes all keys matching the given pattern (within the prefix)."""
        if not self._redis_client:
            return False
            
        try:
            full_pattern = self._make_key(pattern)
            cursor = 0
            while True:
                cursor, keys = await self._redis_client.scan(cursor, match=full_pattern, count=100)
                if keys:
                    await self._redis_client.delete(*keys)
                if cursor == 0:
                    break
            return True
        except Exception as e:
            logger.error(f"Cache DELETE_PATTERN error: {e}")
            return False

def get_cache_service() -> CacheServiceProtocol:
    """Dependency injection helper."""
    return RedisCacheService()
