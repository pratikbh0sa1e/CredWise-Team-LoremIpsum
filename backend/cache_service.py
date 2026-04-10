#!/usr/bin/env python3
"""
Redis Cache Service using Upstash
High-performance caching for CredWise application
"""

import json
import os
import logging
from typing import Any, Optional, List, Dict
from datetime import datetime, timedelta
import redis
from upstash_redis import Redis as UpstashRedis

logger = logging.getLogger(__name__)

class CacheService:
    """Redis cache service for performance optimization"""
    
    def __init__(self):
        self.redis_client = None
        self.upstash_client = None
        self.is_connected = False
        
        # Initialize Redis connection
        self._initialize_redis()
    
    def _initialize_redis(self):
        """Initialize Redis connection (Upstash preferred, fallback to local)"""
        try:
            # Try Upstash Redis first
            upstash_url = os.environ.get('UPSTASH_REDIS_REST_URL')
            upstash_token = os.environ.get('UPSTASH_REDIS_REST_TOKEN')
            
            if upstash_url and upstash_token:
                self.upstash_client = UpstashRedis(
                    url=upstash_url,
                    token=upstash_token
                )
                # Test connection with short timeout
                import socket
                socket.setdefaulttimeout(3)
                self.upstash_client.ping()
                socket.setdefaulttimeout(None)
                self.is_connected = True
                logger.info("✅ Connected to Upstash Redis")
                return
                
        except Exception as e:
            logger.warning(f"Upstash Redis connection failed: {e}")
        
        try:
            # Fallback to local Redis
            redis_url = os.environ.get('REDIS_URL', 'redis://localhost:6379')
            self.redis_client = redis.from_url(
                redis_url,
                decode_responses=True,
                socket_connect_timeout=2,
                socket_timeout=2
            )
            self.redis_client.ping()
            self.is_connected = True
            logger.info("✅ Connected to local Redis")
            
        except Exception as e:
            logger.warning(f"Local Redis connection failed: {e}")
            logger.info("⚠️ Running without Redis cache")
    
    def _get_client(self):
        """Get the active Redis client"""
        return self.upstash_client if self.upstash_client else self.redis_client
    
    async def get(self, key: str) -> Optional[Any]:
        """Get value from cache"""
        if not self.is_connected:
            return None
            
        try:
            client = self._get_client()
            if not client:
                return None
                
            value = client.get(key)
            if value:
                return json.loads(value)
            return None
            
        except Exception as e:
            logger.error(f"Cache get error for key {key}: {e}")
            return None
    
    async def set(self, key: str, value: Any, ttl: int = 3600) -> bool:
        """Set value in cache with TTL (seconds)"""
        if not self.is_connected:
            return False
            
        try:
            client = self._get_client()
            if not client:
                return False
                
            serialized_value = json.dumps(value, default=str)
            # Upstash uses set(key, value, ex=ttl), redis-py uses setex(key, ttl, value)
            if self.upstash_client:
                client.set(key, serialized_value, ex=ttl)
            else:
                client.setex(key, ttl, serialized_value)
            return True
            
        except Exception as e:
            logger.error(f"Cache set error for key {key}: {e}")
            return False
    
    async def delete(self, key: str) -> bool:
        """Delete key from cache"""
        if not self.is_connected:
            return False
            
        try:
            client = self._get_client()
            if not client:
                return False
                
            client.delete(key)
            return True
            
        except Exception as e:
            logger.error(f"Cache delete error for key {key}: {e}")
            return False
    
    async def exists(self, key: str) -> bool:
        """Check if key exists in cache"""
        if not self.is_connected:
            return False
            
        try:
            client = self._get_client()
            if not client:
                return False
                
            return bool(client.exists(key))
            
        except Exception as e:
            logger.error(f"Cache exists error for key {key}: {e}")
            return False
    
    # User-specific cache methods
    async def cache_user_profile(self, user_id: str, profile_data: Dict) -> bool:
        """Cache user profile data"""
        key = f"user_profile:{user_id}"
        return await self.set(key, profile_data, ttl=1800)  # 30 minutes
    
    async def get_user_profile(self, user_id: str) -> Optional[Dict]:
        """Get cached user profile"""
        key = f"user_profile:{user_id}"
        return await self.get(key)
    
    async def cache_user_list(self, users: List[Dict]) -> bool:
        """Cache list of users for mentions"""
        key = "community_users"
        user_data = {
            user['id']: {
                'full_name': user.get('full_name', ''),
                'email': user.get('email', ''),
                'is_verified': user.get('is_verified', False)
            }
            for user in users
        }
        return await self.set(key, user_data, ttl=600)  # 10 minutes
    
    async def get_user_list(self) -> Optional[Dict]:
        """Get cached user list for mentions"""
        key = "community_users"
        return await self.get(key)
    
    async def search_users(self, query: str) -> List[Dict]:
        """Search users for mentions"""
        users_data = await self.get_user_list()
        if not users_data:
            return []
        
        query_lower = query.lower()
        matching_users = []
        
        for user_id, user_info in users_data.items():
            if (query_lower in user_info['full_name'].lower() or 
                query_lower in user_info['email'].lower()):
                matching_users.append({
                    'id': user_id,
                    'full_name': user_info['full_name'],
                    'email': user_info['email'],
                    'is_verified': user_info['is_verified']
                })
        
        return matching_users[:10]  # Limit to 10 results
    
    # Channel and message caching
    async def cache_channel_messages(self, channel_id: str, messages: List[Dict]) -> bool:
        """Cache channel messages"""
        key = f"channel_messages:{channel_id}"
        return await self.set(key, messages, ttl=300)  # 5 minutes
    
    async def get_channel_messages(self, channel_id: str) -> Optional[List[Dict]]:
        """Get cached channel messages"""
        key = f"channel_messages:{channel_id}"
        return await self.get(key)
    
    async def invalidate_channel_cache(self, channel_id: str) -> bool:
        """Invalidate channel messages cache when new message is added"""
        key = f"channel_messages:{channel_id}"
        return await self.delete(key)
    
    # AI model predictions caching
    async def cache_ai_prediction(self, input_hash: str, prediction: Dict) -> bool:
        """Cache AI model predictions"""
        key = f"ai_prediction:{input_hash}"
        return await self.set(key, prediction, ttl=7200)  # 2 hours
    
    async def get_ai_prediction(self, input_hash: str) -> Optional[Dict]:
        """Get cached AI prediction"""
        key = f"ai_prediction:{input_hash}"
        return await self.get(key)
    
    # Loan data caching
    async def cache_loan_rates(self, bank: str, loan_type: str, rates: Dict) -> bool:
        """Cache loan rates data"""
        key = f"loan_rates:{bank}:{loan_type}"
        return await self.set(key, rates, ttl=3600)  # 1 hour
    
    async def get_loan_rates(self, bank: str, loan_type: str) -> Optional[Dict]:
        """Get cached loan rates"""
        key = f"loan_rates:{bank}:{loan_type}"
        return await self.get(key)
    
    # Market intelligence caching
    async def cache_market_data(self, data: Dict) -> bool:
        """Cache market intelligence data"""
        key = "market_intelligence"
        return await self.set(key, data, ttl=1800)  # 30 minutes
    
    async def get_market_data(self) -> Optional[Dict]:
        """Get cached market data"""
        key = "market_intelligence"
        return await self.get(key)
    
    # Session and authentication caching
    async def cache_user_session(self, user_id: str, session_data: Dict) -> bool:
        """Cache user session data"""
        key = f"user_session:{user_id}"
        return await self.set(key, session_data, ttl=1800)  # 30 minutes
    
    async def get_user_session(self, user_id: str) -> Optional[Dict]:
        """Get cached user session"""
        key = f"user_session:{user_id}"
        return await self.get(key)
    
    async def invalidate_user_session(self, user_id: str) -> bool:
        """Invalidate user session cache"""
        key = f"user_session:{user_id}"
        return await self.delete(key)

# Global cache service instance
cache_service: Optional[CacheService] = None

def get_cache_service() -> CacheService:
    """Get cache service instance"""
    global cache_service
    if cache_service is None:
        cache_service = CacheService()
    return cache_service

def init_cache_service():
    """Initialize cache service"""
    global cache_service
    cache_service = CacheService()
    return cache_service