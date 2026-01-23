#!/usr/bin/env python3
"""
Community Support Database Models
MongoDB models for channels, messages, and user interactions
"""

from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
from datetime import datetime, timezone
from enum import Enum
import uuid

class VoteType(str, Enum):
    UPVOTE = "upvote"
    DOWNVOTE = "downvote"

class ActionType(str, Enum):
    UPVOTE = "upvote"
    DOWNVOTE = "downvote"
    REPLY = "reply"
    MENTION = "mention"

# Request Models
class CreateChannelRequest(BaseModel):
    name: str = Field(..., min_length=1, max_length=50)
    display_name: str = Field(..., min_length=1, max_length=100)
    description: Optional[str] = Field(None, max_length=500)

class SendMessageRequest(BaseModel):
    content: str = Field(..., min_length=1, max_length=2000)
    parent_message_id: Optional[str] = None
    mentions: Optional[List[str]] = Field(default_factory=list)

class VoteMessageRequest(BaseModel):
    vote_type: VoteType

class ReplyMessageRequest(BaseModel):
    content: str = Field(..., min_length=1, max_length=2000)
    mentions: Optional[List[str]] = Field(default_factory=list)

# Response Models
class ChannelResponse(BaseModel):
    id: str
    name: str
    display_name: str
    description: Optional[str]
    message_count: int
    created_at: datetime
    last_message_at: Optional[datetime] = None

class UserInfo(BaseModel):
    id: str
    full_name: str
    email: str
    is_verified: bool = False

class MessageResponse(BaseModel):
    id: str
    channel_id: str
    user: UserInfo
    content: str
    parent_message_id: Optional[str] = None
    mentions: List[str] = Field(default_factory=list)
    upvotes: int = 0
    downvotes: int = 0
    reply_count: int = 0
    user_vote: Optional[VoteType] = None  # Current user's vote
    is_ai_response: bool = False
    created_at: datetime
    updated_at: datetime

class ThreadResponse(BaseModel):
    parent_message: MessageResponse
    replies: List[MessageResponse]
    total_replies: int

# Database Document Models (for internal use)
class ChannelDocument(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    name: str
    display_name: str
    description: Optional[str] = None
    message_count: int = 0
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    last_message_at: Optional[datetime] = None

class MessageDocument(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    channel_id: str
    user_id: str
    content: str
    parent_message_id: Optional[str] = None
    mentions: List[str] = Field(default_factory=list)
    upvotes: int = 0
    downvotes: int = 0
    reply_count: int = 0
    voted_users: Dict[str, List[str]] = Field(default_factory=lambda: {"upvotes": [], "downvotes": []})
    is_ai_response: bool = False
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class UserInteractionDocument(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    user_id: str
    message_id: str
    action: ActionType
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

# SSE Event Models
class SSEEvent(BaseModel):
    event: str  # "new_message", "vote_update", "user_joined", etc.
    data: Dict[str, Any]
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class NewMessageEvent(SSEEvent):
    event: str = "new_message"
    data: Dict[str, Any]  # Contains MessageResponse data

class VoteUpdateEvent(SSEEvent):
    event: str = "vote_update"
    data: Dict[str, Any]  # Contains message_id, upvotes, downvotes

class UserJoinedEvent(SSEEvent):
    event: str = "user_joined"
    data: Dict[str, Any]  # Contains user info

# AI Bot Models
class AIBotContext(BaseModel):
    channel_id: str
    user_id: str
    user_message: str
    mentioned_users: List[str]
    recent_messages: List[MessageResponse]
    user_profile: Optional[Dict[str, Any]] = None

class AIBotResponse(BaseModel):
    content: str
    confidence: float = 0.8
    sources: List[str] = Field(default_factory=list)  # References to community messages
    loan_data_used: bool = False
    response_type: str = "general"  # "general", "loan_advice", "community_reference"