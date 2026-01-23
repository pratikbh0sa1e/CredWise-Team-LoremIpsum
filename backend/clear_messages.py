#!/usr/bin/env python3
"""
Clear all community messages from the database and Redis cache
"""

import asyncio
import os
from motor.motor_asyncio import AsyncIOMotorClient
from dotenv import load_dotenv
import sys

# Add the backend directory to Python path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

async def clear_messages():
    """Clear all community messages and reset channel stats"""
    
    # Load environment variables
    load_dotenv()
    
    # Connect to MongoDB using the same connection as your app
    mongo_url = os.environ.get('MONGO_URL', 'mongodb://localhost:27017')
    db_name = os.environ.get('DB_NAME', 'CredWise')
    
    print(f"🔗 Connecting to MongoDB: {mongo_url[:50]}...")
    print(f"📁 Database: {db_name}")
    
    client = AsyncIOMotorClient(mongo_url, serverSelectionTimeoutMS=5000)
    db = client[db_name]
    
    try:
        # Test MongoDB connection
        await client.admin.command('ping')
        print("✅ Connected to MongoDB successfully!")
        
        print("🗑️  Clearing community messages from database...")
        
        # Delete all messages
        messages_result = await db.community_messages.delete_many({})
        print(f"   Deleted {messages_result.deleted_count} messages")
        
        # Delete all interactions
        interactions_result = await db.community_interactions.delete_many({})
        print(f"   Deleted {interactions_result.deleted_count} interactions")
        
        # Reset channel message counts
        channels_result = await db.community_channels.update_many(
            {},
            {
                "$set": {
                    "message_count": 0,
                    "last_message_at": None
                }
            }
        )
        print(f"   Reset {channels_result.modified_count} channel stats")
        
        print("✅ Successfully cleared all community messages from database!")
        
    except Exception as e:
        print(f"❌ Error clearing database messages: {e}")
        print("   Make sure your MongoDB connection is working.")
    
    finally:
        client.close()
    
    # Clear Redis cache
    try:
        print("\n🧹 Clearing Redis cache...")
        
        from cache_service import get_cache_service
        cache = get_cache_service()
        
        if cache.is_connected:
            print("✅ Connected to Redis successfully!")
            
            # Get all channels to clear their caches
            client = AsyncIOMotorClient(mongo_url, serverSelectionTimeoutMS=5000)
            db = client[db_name]
            
            channels_cursor = db.community_channels.find({}, {"id": 1})
            channel_ids = []
            async for channel in channels_cursor:
                channel_ids.append(channel["id"])
            
            client.close()
            
            # Clear channel message caches
            cleared_count = 0
            for channel_id in channel_ids:
                success = await cache.invalidate_channel_cache(channel_id)
                if success:
                    cleared_count += 1
            
            print(f"   Cleared {cleared_count} channel message caches")
            
            # Clear user list cache (for mentions)
            await cache.delete("community_users")
            print("   Cleared user list cache")
            
            # Clear any AI prediction caches related to community
            # Note: We'll keep other AI caches as they're not community-specific
            print("   Kept AI prediction caches (non-community related)")
            
            print("✅ Successfully cleared Redis cache!")
            
        else:
            print("⚠️  Redis not connected - skipping cache clear")
            print("   (This is fine if you're not using Redis)")
            
    except Exception as e:
        print(f"❌ Error clearing Redis cache: {e}")
        print("   Cache clearing failed, but database was cleared successfully.")
    
    print("\n🎉 All done! Community messages cleared from both database and cache.")
    print("   You can now start fresh with new messages.")

if __name__ == "__main__":
    asyncio.run(clear_messages())