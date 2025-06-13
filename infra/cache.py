# Redis cache implementation
import redis
import json
import os
from typing import Any, Optional


class RedisCache:
    """Simple Redis cache for storing search results and profiles"""
    
    def __init__(self, ttl=1800, host='localhost', port=6379, db=0):
        """
        Initialize Redis cache
        
        Args:
            ttl: Time to live in seconds (default 30 minutes)
            host: Redis host
            port: Redis port
            db: Redis database number
        """
        self.ttl = ttl
        self.redis_client = redis.Redis(
            host=host,
            port=port,
            db=db,
            decode_responses=True
        )
        
        # Test connection
        try:
            self.redis_client.ping()
            print("Redis connection successful")
        except redis.ConnectionError as e:
            print(f"Redis connection failed: {e}")
            print("Cache will be disabled")
            self.redis_client = None
    
    def get(self, key: str) -> Optional[Any]:
        """Get value from cache"""
        if not self.redis_client:
            return None
        
        try:
            value = self.redis_client.get(key)
            if value:
                return json.loads(value)
            return None
        except Exception as e:
            print(f"Cache get error: {e}")
            return None
    
    def set(self, key: str, value: Any) -> bool:
        """Set value in cache with TTL"""
        if not self.redis_client:
            return False
        
        try:
            serialized = json.dumps(value)
            self.redis_client.setex(key, self.ttl, serialized)
            return True
        except Exception as e:
            print(f"Cache set error: {e}")
            return False
    
    def delete(self, key: str) -> bool:
        """Delete key from cache"""
        if not self.redis_client:
            return False
        
        try:
            self.redis_client.delete(key)
            return True
        except Exception as e:
            print(f"Cache delete error: {e}")
            return False
    
    def clear_all(self) -> bool:
        """Clear all keys (use with caution)"""
        if not self.redis_client:
            return False
        
        try:
            self.redis_client.flushdb()
            return True
        except Exception as e:
            print(f"Cache clear error: {e}")
            return False