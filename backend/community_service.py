#!/usr/bin/env python3
"""
Community Support Service Layer
Business logic for community features, channels, messages, and interactions
"""

import asyncio
import json
import re
from typing import List, Optional, Dict, Any, AsyncGenerator
from datetime import datetime, timezone, timedelta
from motor.motor_asyncio import AsyncIOMotorDatabase
from community_models import *
import logging

logger = logging.getLogger(__name__)

class CommunityService:
    """Service layer for community support features"""
    
    def __init__(self, db: AsyncIOMotorDatabase):
        self.db = db
        self.channels_collection = db.community_channels
        self.messages_collection = db.community_messages
        self.interactions_collection = db.community_interactions
        
        # SSE connections tracking
        self.sse_connections: Dict[str, List[asyncio.Queue]] = {}
    
    async def initialize_default_channels(self):
        """Initialize default channels if they don't exist"""
        default_channels = [
            {
                "name": "personal_loans",
                "display_name": "💰 Personal Loans",
                "description": "Discuss personal loan experiences, rates, and tips"
            },
            {
                "name": "home_loans",
                "display_name": "🏠 Home Loans",
                "description": "Home loan advice, EMI calculations, and bank comparisons"
            },
            {
                "name": "car_loans",
                "display_name": "🚗 Car Loans",
                "description": "Car financing options and loan experiences"
            },
            {
                "name": "education_loans",
                "display_name": "🎓 Education Loans",
                "description": "Student loans, education financing, and study abroad loans"
            },
            {
                "name": "general_discussion",
                "display_name": "💬 General Discussion",
                "description": "General financial discussions and community chat"
            },
            {
                "name": "success_stories",
                "display_name": "🎉 Success Stories",
                "description": "Share your loan approval success stories and tips"
            }
        ]
        
        for channel_data in default_channels:
            existing = await self.channels_collection.find_one({"name": channel_data["name"]})
            if not existing:
                channel = ChannelDocument(**channel_data)
                await self.channels_collection.insert_one(channel.dict())
                logger.info(f"Created default channel: {channel_data['display_name']}")
    
    # Channel Management
    async def get_all_channels(self) -> List[ChannelResponse]:
        """Get all community channels"""
        cursor = self.channels_collection.find({}).sort("created_at", 1)
        channels = []
        
        async for doc in cursor:
            channels.append(ChannelResponse(
                id=doc["id"],
                name=doc["name"],
                display_name=doc["display_name"],
                description=doc.get("description"),
                message_count=doc.get("message_count", 0),
                created_at=doc["created_at"],
                last_message_at=doc.get("last_message_at")
            ))
        
        return channels
    
    async def get_channel_by_id(self, channel_id: str) -> Optional[ChannelResponse]:
        """Get channel by ID"""
        doc = await self.channels_collection.find_one({"id": channel_id})
        if not doc:
            return None
        
        return ChannelResponse(
            id=doc["id"],
            name=doc["name"],
            display_name=doc["display_name"],
            description=doc.get("description"),
            message_count=doc.get("message_count", 0),
            created_at=doc["created_at"],
            last_message_at=doc.get("last_message_at")
        )
    
    async def create_channel(self, request: CreateChannelRequest) -> ChannelResponse:
        """Create a new channel"""
        # Check if channel name already exists
        existing = await self.channels_collection.find_one({"name": request.name})
        if existing:
            raise ValueError(f"Channel with name '{request.name}' already exists")
        
        channel = ChannelDocument(
            name=request.name,
            display_name=request.display_name,
            description=request.description
        )
        
        await self.channels_collection.insert_one(channel.dict())
        
        return ChannelResponse(
            id=channel.id,
            name=channel.name,
            display_name=channel.display_name,
            description=channel.description,
            message_count=0,
            created_at=channel.created_at
        )
    
    # Message Management
    async def get_channel_messages(
        self, 
        channel_id: str, 
        limit: int = 50, 
        before: Optional[str] = None,
        current_user_id: Optional[str] = None
    ) -> List[MessageResponse]:
        """Get messages in a channel with pagination"""
        
        # Build query
        query = {"channel_id": channel_id, "parent_message_id": None}  # Only top-level messages
        
        if before:
            # Get messages before a specific message ID (for pagination)
            before_message = await self.messages_collection.find_one({"id": before})
            if before_message:
                query["created_at"] = {"$lt": before_message["created_at"]}
        
        cursor = self.messages_collection.find(query).sort("created_at", -1).limit(limit)
        messages = []
        
        async for doc in cursor:
            message = await self._build_message_response(doc, current_user_id)
            messages.append(message)
        
        # Reverse to get chronological order
        messages.reverse()
        return messages
    
    async def get_message_thread(
        self, 
        message_id: str, 
        current_user_id: Optional[str] = None
    ) -> Optional[ThreadResponse]:
        """Get a message thread (parent + replies)"""
        
        # Get parent message
        parent_doc = await self.messages_collection.find_one({"id": message_id})
        if not parent_doc:
            return None
        
        parent_message = await self._build_message_response(parent_doc, current_user_id)
        
        # Get replies
        replies_cursor = self.messages_collection.find(
            {"parent_message_id": message_id}
        ).sort("created_at", 1)
        
        replies = []
        async for reply_doc in replies_cursor:
            reply = await self._build_message_response(reply_doc, current_user_id)
            replies.append(reply)
        
        return ThreadResponse(
            parent_message=parent_message,
            replies=replies,
            total_replies=len(replies)
        )
    
    async def send_message(
        self, 
        channel_id: str, 
        user_id: str, 
        request: SendMessageRequest
    ) -> MessageResponse:
        """Send a new message to a channel"""
        
        # Verify channel exists
        channel = await self.get_channel_by_id(channel_id)
        if not channel:
            raise ValueError(f"Channel {channel_id} not found")
        
        # Extract mentions from content
        mentions = self._extract_mentions(request.content)
        if request.mentions:
            mentions.extend(request.mentions)
        mentions = list(set(mentions))  # Remove duplicates
        
        # Create message
        message = MessageDocument(
            channel_id=channel_id,
            user_id=user_id,
            content=request.content,
            parent_message_id=request.parent_message_id,
            mentions=mentions
        )
        
        await self.messages_collection.insert_one(message.dict())
        
        # Update channel stats
        await self.channels_collection.update_one(
            {"id": channel_id},
            {
                "$inc": {"message_count": 1},
                "$set": {"last_message_at": message.created_at}
            }
        )
        
        # Update parent message reply count if this is a reply
        if request.parent_message_id:
            await self.messages_collection.update_one(
                {"id": request.parent_message_id},
                {"$inc": {"reply_count": 1}}
            )
        
        # Build response
        message_response = await self._build_message_response(message.dict(), user_id)
        
        # Broadcast to SSE connections
        await self._broadcast_sse_event(channel_id, NewMessageEvent(
            data=message_response.dict()
        ))
        
        # Check for AI bot mentions
        if "@credwise" in request.content.lower():
            logger.info(f"AI bot mentioned in message: {message_response.id}")
            # Add small delay to ensure message is saved before AI responds
            async def delayed_ai_response():
                await asyncio.sleep(1)
                await self._handle_ai_bot_mention(channel_id, message_response)
            asyncio.create_task(delayed_ai_response())
        
        return message_response
    
    async def vote_message(
        self, 
        message_id: str, 
        user_id: str, 
        vote_type: VoteType
    ) -> MessageResponse:
        """Vote on a message (upvote/downvote)"""
        
        message_doc = await self.messages_collection.find_one({"id": message_id})
        if not message_doc:
            raise ValueError(f"Message {message_id} not found")
        
        # Get current vote state
        voted_users = message_doc.get("voted_users", {"upvotes": [], "downvotes": []})
        current_upvotes = message_doc.get("upvotes", 0)
        current_downvotes = message_doc.get("downvotes", 0)
        
        # Remove user from both lists first
        if user_id in voted_users["upvotes"]:
            voted_users["upvotes"].remove(user_id)
            current_upvotes -= 1
        if user_id in voted_users["downvotes"]:
            voted_users["downvotes"].remove(user_id)
            current_downvotes -= 1
        
        # Add user to appropriate list
        if vote_type == VoteType.UPVOTE:
            voted_users["upvotes"].append(user_id)
            current_upvotes += 1
        else:
            voted_users["downvotes"].append(user_id)
            current_downvotes += 1
        
        # Update message
        await self.messages_collection.update_one(
            {"id": message_id},
            {
                "$set": {
                    "voted_users": voted_users,
                    "upvotes": current_upvotes,
                    "downvotes": current_downvotes,
                    "updated_at": datetime.now(timezone.utc)
                }
            }
        )
        
        # Record interaction
        interaction = UserInteractionDocument(
            user_id=user_id,
            message_id=message_id,
            action=ActionType(vote_type.value)
        )
        await self.interactions_collection.insert_one(interaction.dict())
        
        # Get updated message
        updated_doc = await self.messages_collection.find_one({"id": message_id})
        message_response = await self._build_message_response(updated_doc, user_id)
        
        # Broadcast vote update
        await self._broadcast_sse_event(updated_doc["channel_id"], VoteUpdateEvent(
            data={
                "message_id": message_id,
                "upvotes": current_upvotes,
                "downvotes": current_downvotes
            }
        ))
        
        return message_response
    
    # SSE (Server-Sent Events) Management
    async def add_sse_connection(self, channel_id: str) -> asyncio.Queue:
        """Add SSE connection for a channel"""
        if channel_id not in self.sse_connections:
            self.sse_connections[channel_id] = []
        
        queue = asyncio.Queue()
        self.sse_connections[channel_id].append(queue)
        
        logger.info(f"Added SSE connection for channel {channel_id}. Total: {len(self.sse_connections[channel_id])}")
        return queue
    
    async def remove_sse_connection(self, channel_id: str, queue: asyncio.Queue):
        """Remove SSE connection"""
        if channel_id in self.sse_connections and queue in self.sse_connections[channel_id]:
            self.sse_connections[channel_id].remove(queue)
            logger.info(f"Removed SSE connection for channel {channel_id}. Remaining: {len(self.sse_connections[channel_id])}")
    
    async def _broadcast_sse_event(self, channel_id: str, event: SSEEvent):
        """Broadcast SSE event to all connections in a channel"""
        if channel_id not in self.sse_connections:
            return
        
        event_data = f"data: {json.dumps(event.dict())}\n\n"
        
        # Send to all connections (remove failed ones)
        failed_connections = []
        for queue in self.sse_connections[channel_id]:
            try:
                await queue.put(event_data)
            except Exception as e:
                logger.warning(f"Failed to send SSE event: {e}")
                failed_connections.append(queue)
        
        # Remove failed connections
        for failed_queue in failed_connections:
            self.sse_connections[channel_id].remove(failed_queue)
    
    # Helper Methods
    async def _build_message_response(self, message_doc: Dict, current_user_id: Optional[str] = None) -> MessageResponse:
        """Build MessageResponse from database document"""
        
        # Get user info (you'll need to implement this based on your user system)
        user_info = await self._get_user_info(message_doc["user_id"])
        
        # Determine current user's vote
        user_vote = None
        if current_user_id:
            voted_users = message_doc.get("voted_users", {"upvotes": [], "downvotes": []})
            if current_user_id in voted_users["upvotes"]:
                user_vote = VoteType.UPVOTE
            elif current_user_id in voted_users["downvotes"]:
                user_vote = VoteType.DOWNVOTE
        
        return MessageResponse(
            id=message_doc["id"],
            channel_id=message_doc["channel_id"],
            user=user_info,
            content=message_doc["content"],
            parent_message_id=message_doc.get("parent_message_id"),
            mentions=message_doc.get("mentions", []),
            upvotes=message_doc.get("upvotes", 0),
            downvotes=message_doc.get("downvotes", 0),
            reply_count=message_doc.get("reply_count", 0),
            user_vote=user_vote,
            is_ai_response=message_doc.get("is_ai_response", False),
            created_at=message_doc["created_at"],
            updated_at=message_doc["updated_at"]
        )
    
    async def _get_user_info(self, user_id: str) -> UserInfo:
        """Get user information from the users collection"""
        try:
            # Handle AI bot user
            if user_id == "ai_bot_credwise":
                return UserInfo(
                    id="ai_bot_credwise",
                    full_name="CredWise AI Assistant",
                    email="ai@credwise.com",
                    is_verified=True
                )
            
            # Get user from database
            user_doc = await self.db.users.find_one({"id": user_id})
            if user_doc:
                return UserInfo(
                    id=user_doc["id"],
                    full_name=user_doc.get("full_name", "User"),
                    email=user_doc.get("email", "user@example.com"),
                    is_verified=user_doc.get("is_verified", False)
                )
            else:
                # Fallback for unknown users
                return UserInfo(
                    id=user_id,
                    full_name="Unknown User",
                    email="unknown@example.com",
                    is_verified=False
                )
        except Exception as e:
            logger.error(f"Error getting user info for {user_id}: {e}")
            return UserInfo(
                id=user_id,
                full_name="User",
                email="user@example.com",
                is_verified=False
            )
    
    def _extract_mentions(self, content: str) -> List[str]:
        """Extract @mentions from message content"""
        mention_pattern = r'@(\w+)'
        mentions = re.findall(mention_pattern, content, re.IGNORECASE)
        return [f"@{mention.lower()}" for mention in mentions]
    
    async def _handle_ai_bot_mention(self, channel_id: str, message: MessageResponse):
        """Handle @CredWise AI bot mentions"""
        try:
            logger.info(f"Processing AI bot mention for message: {message.id}")
            
            # Get recent messages for context
            recent_messages = await self.get_channel_messages(channel_id, limit=10)
            
            # Create AI context
            context = AIBotContext(
                channel_id=channel_id,
                user_id=message.user.id,
                user_message=message.content,
                mentioned_users=message.mentions,
                recent_messages=recent_messages
            )
            
            # Generate AI response (implement this)
            ai_response = await self._generate_ai_response(context)
            logger.info(f"Generated AI response: {ai_response.content[:100]}...")
            
            # Send AI bot message as a top-level message (not a reply) so it's visible
            ai_message_request = SendMessageRequest(
                content=f"@{message.user.full_name} {ai_response.content}",
                parent_message_id=None,  # Send as top-level message for visibility
                mentions=[f"@{message.user.full_name.lower()}"]
            )
            
            # Send as AI bot (use special AI bot user ID)
            await self.send_ai_message(channel_id, ai_message_request, ai_response)
            logger.info(f"AI bot response sent successfully")
            
        except Exception as e:
            logger.error(f"Error handling AI bot mention: {e}")
            import traceback
            logger.error(traceback.format_exc())
    
    async def send_ai_message(self, channel_id: str, request: SendMessageRequest, ai_response: AIBotResponse):
        """Send message as AI bot"""
        
        # Create AI message
        message = MessageDocument(
            channel_id=channel_id,
            user_id="ai_bot_credwise",  # Special AI bot user ID
            content=request.content,
            parent_message_id=request.parent_message_id,
            mentions=request.mentions,
            is_ai_response=True
        )
        
        await self.messages_collection.insert_one(message.dict())
        
        # Update channel stats
        await self.channels_collection.update_one(
            {"id": channel_id},
            {
                "$inc": {"message_count": 1},
                "$set": {"last_message_at": message.created_at}
            }
        )
        
        # Update parent message reply count if this is a reply
        if request.parent_message_id:
            await self.messages_collection.update_one(
                {"id": request.parent_message_id},
                {"$inc": {"reply_count": 1}}
            )
        
        # IMPORTANT: Invalidate cache so AI message appears immediately
        try:
            from cache_service import get_cache_service
            cache = get_cache_service()
            await cache.invalidate_channel_cache(channel_id)
            logger.info(f"Cache invalidated for channel {channel_id} after AI message")
        except Exception as e:
            logger.warning(f"Failed to invalidate cache after AI message: {e}")
        
        # Build response with AI bot user info
        ai_user_info = UserInfo(
            id="ai_bot_credwise",
            full_name="CredWise AI Assistant",
            email="ai@credwise.com",
            is_verified=True
        )
        
        message_response = MessageResponse(
            id=message.id,
            channel_id=message.channel_id,
            user=ai_user_info,
            content=message.content,
            parent_message_id=message.parent_message_id,
            mentions=message.mentions,
            upvotes=0,
            downvotes=0,
            reply_count=0,
            user_vote=None,
            is_ai_response=True,
            created_at=message.created_at,
            updated_at=message.updated_at
        )
        
        # Broadcast to SSE connections
        await self._broadcast_sse_event(channel_id, NewMessageEvent(
            data=message_response.dict()
        ))
    
    async def _generate_ai_response(self, context: AIBotContext) -> AIBotResponse:
        """Generate AI response with context from recent messages"""
        
        user_message = context.user_message.lower()
        
        # Analyze recent messages for context and get exact user quotes
        user_opinions = []
        exact_quotes = []
        
        # Look through recent messages to find relevant user opinions
        for msg in context.recent_messages[-10:]:  # Look at last 10 messages
            if msg.user.id != "ai_bot_credwise":  # Skip AI messages
                msg_lower = msg.content.lower()
                
                # Capture specific opinions about banks with exact quotes
                if any(keyword in msg_lower for keyword in ["sbi", "axis", "hdfc", "icici", "kotak", "loan", "rate", "better", "good", "bad"]):
                    # Store exact quote for reference
                    exact_quotes.append({
                        'user': msg.user.full_name,
                        'content': msg.content.strip(),
                        'timestamp': msg.created_at
                    })
                    
                    # Create formatted opinion summary
                    if "sbi" in msg_lower and any(word in msg_lower for word in ["better", "good", "low", "rate"]):
                        user_opinions.append(f"**{msg.user.full_name}** shared insights about SBI loans")
                    elif "axis" in msg_lower and any(word in msg_lower for word in ["better", "good", "bad", "rate"]):
                        user_opinions.append(f"**{msg.user.full_name}** discussed Axis Bank loans")
                    elif any(bank in msg_lower for bank in ["hdfc", "icici", "kotak"]):
                        bank_name = next(bank for bank in ["hdfc", "icici", "kotak"] if bank in msg_lower)
                        user_opinions.append(f"**{msg.user.full_name}** mentioned {bank_name.upper()} loans")
        
        # Enhanced responses with community context and proper markdown
        if "sbi" in user_message and "axis" in user_message:
            response_content = """Great question! Let me provide a comprehensive comparison:

## SBI Personal Loans
- **Interest rates:** 10.5% - 15.5%
- **Processing fee:** 0.35% + GST
- **Advantages:** Faster approval for existing customers, strong branch network
- **Best for:** Existing SBI customers, those preferring branch banking

## Axis Bank Personal Loans
- **Interest rates:** 10.49% - 22%
- **Processing fee:** Up to 2% + GST
- **Advantages:** Good digital experience, quick online processing
- **Best for:** Tech-savvy customers, quick digital approvals"""
            
            # Add community insights with exact quotes if available
            if exact_quotes:
                response_content += "\n\n## Community Insights\n"
                for quote in exact_quotes[-2:]:  # Show last 2 relevant quotes
                    response_content += f"\n> **{quote['user']}** said: \"{quote['content']}\"\n"
                response_content += "\nThese community experiences align with market data showing SBI typically offers competitive rates and lower fees."
            
            response_content += "\n\n## My Recommendation\nBased on both market data and community feedback, **SBI generally offers better rates and lower processing fees**. However, your final rate depends on your credit score and relationship with the bank.\n\n*Would you like me to help assess your eligibility?*"
            
            return AIBotResponse(
                content=response_content,
                confidence=0.95,
                loan_data_used=True,
                response_type="loan_advice"
            )
            
        elif "based on" in user_message and ("previous" in user_message or "user" in user_message):
            if exact_quotes:
                response_content = "Absolutely! Based on our community discussion:\n\n"
                for quote in exact_quotes:
                    response_content += f"> **{quote['user']}** said: \"{quote['content']}\"\n\n"
                
                response_content += """## Analysis
The community feedback is valuable and aligns well with market data. Users often share real experiences about:
- Interest rates they actually received
- Customer service quality  
- Processing speed and ease
- Hidden fees or charges

This kind of peer insight helps others make informed decisions. *Would you like me to elaborate on any specific aspect mentioned by the community?*"""
                
                return AIBotResponse(
                    content=response_content,
                    confidence=0.9,
                    loan_data_used=True,
                    response_type="community_reference"
                )
            else:
                return AIBotResponse(
                    content="I'd be happy to reference community discussions! However, I don't see specific loan-related experiences in the recent messages. Could you point me to which user's comment you'd like me to analyze?",
                    confidence=0.7,
                    response_type="general"
                )
                
        elif "what" in user_message and ("think" in user_message or "opinion" in user_message):
            if exact_quotes:
                response_content = "Based on the community discussion, here's what users have shared:\n\n"
                for quote in exact_quotes:
                    response_content += f"> **{quote['user']}** said: \"{quote['content']}\"\n\n"
                
                response_content += """## My Analysis
Community experiences are incredibly valuable for loan decisions. These real-world insights complement official data and help you understand:
- Actual customer experiences
- Service quality differences  
- Practical considerations

*Would you like me to provide official data to compare with these community insights?*"""
                
                return AIBotResponse(
                    content=response_content,
                    confidence=0.85,
                    loan_data_used=True,
                    response_type="community_reference"
                )
                
        elif "loan" in user_message and "rate" in user_message:
            response_content = """Based on current market data, personal loan interest rates vary significantly:

## Current Interest Rates
- **SBI:** 10.5% - 15.5%
- **Axis Bank:** 10.49% - 22%
- **HDFC:** 10.75% - 21%
- **ICICI:** 10.75% - 19%"""
            
            if exact_quotes:
                response_content += "\n\n## Community Feedback\n"
                for quote in exact_quotes[-1:]:  # Show most recent opinion
                    response_content += f"> **{quote['user']}** said: \"{quote['content']}\"\n\n"
            
            response_content += "\n*Your actual rate depends on credit score, income, and bank relationship. Would you like help checking eligibility with specific banks?*"
            
            return AIBotResponse(
                content=response_content,
                confidence=0.9,
                loan_data_used=True,
                response_type="loan_advice"
            )
            
        elif any(bank in user_message for bank in ["hdfc", "icici", "sbi", "axis", "kotak"]):
            bank_mentioned = next(bank for bank in ["hdfc", "icici", "sbi", "axis", "kotak"] if bank in user_message)
            
            response_content = f"I can help you with **{bank_mentioned.upper()}** loan information! Let me check our data and community discussions.\n\n"
            
            if exact_quotes:
                relevant_quotes = [q for q in exact_quotes if bank_mentioned in q['content'].lower()]
                if relevant_quotes:
                    response_content += f"## Community Experience with {bank_mentioned.upper()}\n"
                    for quote in relevant_quotes:
                        response_content += f"> **{quote['user']}** said: \"{quote['content']}\"\n\n"
            
            response_content += f"What specific information about **{bank_mentioned.upper()}** loans would you like to know?\n- Interest rates\n- Eligibility criteria\n- Application process\n- Customer experiences"
            
            return AIBotResponse(
                content=response_content,
                confidence=0.8,
                loan_data_used=True,
                response_type="loan_advice"
            )
            
        else:
            return AIBotResponse(
                content="""Hi! I'm **CredWise AI Assistant**. I can help you with:

## My Capabilities
- 🏦 **Loan comparisons** and current rates
- 🏛️ **Bank-specific** information and advice  
- 💬 **Community discussion** analysis and insights
- ✅ **Eligibility guidance** and recommendations

I also reference what other community members have shared to give you comprehensive insights.

*What would you like to know about loans or banking?*""",
                confidence=0.7,
                response_type="general"
            )

# Global service instance (will be initialized in main app)
community_service: Optional[CommunityService] = None

def get_community_service() -> CommunityService:
    """Get community service instance"""
    if community_service is None:
        raise RuntimeError("Community service not initialized")
    return community_service