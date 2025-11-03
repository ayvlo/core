"""Result Cache - Redis-based caching for NL2SQL results."""
from typing import Optional, Dict, Any
import logging
import json
import hashlib
from datetime import datetime, timedelta

try:
    import redis
    REDIS_AVAILABLE = True
except ImportError:
    REDIS_AVAILABLE = False
    redis = None

from backend.services.nl2sql.engine import NL2SQLResult

logger = logging.getLogger(__name__)


class ResultCache:
    """Result cache using Redis."""
    
    def __init__(
        self,
        redis_host: str = "localhost",
        redis_port: int = 6379,
        redis_db: int = 0,
        ttl_seconds: int = 3600  # 1 hour default
    ):
        """
        Initialize result cache.
        
        Args:
            redis_host: Redis host
            redis_port: Redis port
            redis_db: Redis database number
            ttl_seconds: Time-to-live for cached results
        """
        self.ttl_seconds = ttl_seconds
        
        if REDIS_AVAILABLE:
            try:
                self.redis_client = redis.Redis(
                    host=redis_host,
                    port=redis_port,
                    db=redis_db,
                    decode_responses=True
                )
                # Test connection
                self.redis_client.ping()
                logger.info(f"Initialized Redis cache at {redis_host}:{redis_port}")
            except Exception as e:
                logger.warning(f"Could not connect to Redis: {e}")
                self.redis_client = None
        else:
            self.redis_client = None
            logger.warning("Redis library not available - using in-memory cache")
        
        # In-memory fallback cache
        self.memory_cache: Dict[str, Dict[str, Any]] = {}
        
        logger.info("Initialized ResultCache")
    
    def _get_cache_key(self, query: str) -> str:
        """
        Generate cache key from query.
        
        Args:
            query: Natural language query
            
        Returns:
            Cache key string
        """
        # Normalize query (lowercase, strip whitespace)
        normalized = query.lower().strip()
        
        # Generate hash
        hash_obj = hashlib.md5(normalized.encode())
        return f"nl2sql:{hash_obj.hexdigest()}"
    
    async def get(self, query: str) -> Optional[NL2SQLResult]:
        """
        Get cached result.
        
        Args:
            query: Natural language query
            
        Returns:
            NL2SQLResult if found, None otherwise
        """
        cache_key = self._get_cache_key(query)
        
        try:
            if self.redis_client:
                # Try Redis first
                cached_data = self.redis_client.get(cache_key)
                if cached_data:
                    result_dict = json.loads(cached_data)
                    return self._deserialize_result(result_dict)
            
            # Fallback to memory cache
            if cache_key in self.memory_cache:
                result_dict = self.memory_cache[cache_key]
                # Check TTL
                if datetime.utcnow() < datetime.fromisoformat(result_dict['expires_at']):
                    return self._deserialize_result(result_dict)
                else:
                    # Expired - remove from cache
                    del self.memory_cache[cache_key]
            
            return None
        
        except Exception as e:
            logger.error(f"Error getting from cache: {e}")
            return None
    
    async def set(self, query: str, result: NL2SQLResult):
        """
        Cache result.
        
        Args:
            query: Natural language query
            result: NL2SQLResult to cache
        """
        cache_key = self._get_cache_key(query)
        
        try:
            # Serialize result
            result_dict = self._serialize_result(result)
            result_dict['expires_at'] = (
                datetime.utcnow() + timedelta(seconds=self.ttl_seconds)
            ).isoformat()
            
            if self.redis_client:
                # Store in Redis
                self.redis_client.setex(
                    cache_key,
                    self.ttl_seconds,
                    json.dumps(result_dict)
                )
            
            # Also store in memory cache (for fallback)
            self.memory_cache[cache_key] = result_dict
        
        except Exception as e:
            logger.error(f"Error caching result: {e}")
    
    def _serialize_result(self, result: NL2SQLResult) -> Dict[str, Any]:
        """Serialize NL2SQLResult to dictionary."""
        return {
            'results': result.results,
            'sql': result.sql,
            'explanation': result.explanation,
            'execution_time': result.execution_time,
            'optimized': result.optimized,
            'confidence': result.confidence,
            'intent': result.intent,
            'entities': result.entities
        }
    
    def _deserialize_result(self, result_dict: Dict[str, Any]) -> NL2SQLResult:
        """Deserialize dictionary to NL2SQLResult."""
        return NL2SQLResult(
            results=result_dict.get('results', []),
            sql=result_dict.get('sql', ''),
            explanation=result_dict.get('explanation', ''),
            execution_time=result_dict.get('execution_time', 0.0),
            cached=True,
            optimized=result_dict.get('optimized', False),
            confidence=result_dict.get('confidence', 0.0),
            intent=result_dict.get('intent'),
            entities=result_dict.get('entities')
        )
    
    async def clear(self, pattern: Optional[str] = None):
        """
        Clear cache.
        
        Args:
            pattern: Optional pattern to match (defaults to all nl2sql keys)
        """
        try:
            if self.redis_client:
                if pattern:
                    keys = self.redis_client.keys(f"nl2sql:{pattern}")
                else:
                    keys = self.redis_client.keys("nl2sql:*")
                
                if keys:
                    self.redis_client.delete(*keys)
                    logger.info(f"Cleared {len(keys)} cache entries")
            
            # Clear memory cache
            if pattern:
                keys_to_remove = [k for k in self.memory_cache.keys() if pattern in k]
                for key in keys_to_remove:
                    del self.memory_cache[key]
            else:
                self.memory_cache.clear()
        
        except Exception as e:
            logger.error(f"Error clearing cache: {e}")

