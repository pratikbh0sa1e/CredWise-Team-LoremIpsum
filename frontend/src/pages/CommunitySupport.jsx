import React, { useState, useEffect, useRef } from "react";
import { motion, AnimatePresence } from "framer-motion";
import { useNavigate } from "react-router-dom";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import {
  MessageSquare,
  Hash,
  Send,
  ThumbsUp,
  ThumbsDown,
  Reply,
  Bot,
  Users,
  Plus,
  Search,
  MoreVertical,
  Smile,
  AtSign,
  RefreshCw,
  AlertCircle,
  CheckCircle,
  Zap,
} from "lucide-react";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "../components/ui/card";
import { Button } from "../components/ui/button";
import { Badge } from "../components/ui/badge";
import { Input } from "../components/ui/input";
import { Textarea } from "../components/ui/textarea";
import UserMentionInput from "../components/UserMentionInput";
import { Avatar, AvatarFallback } from "../components/ui/avatar";
import { ScrollArea } from "../components/ui/scroll-area";
import { Separator } from "../components/ui/separator";
import { Alert, AlertDescription } from "../components/ui/alert";
import axios from "axios";
import toast from "react-hot-toast";
import { useAuth } from "../contexts/AuthContext";
import "../styles/markdown.css";

const CommunitySupport = () => {
  // State management
  const [loading, setLoading] = useState(false);
  const [channels, setChannels] = useState([]);
  const [selectedChannel, setSelectedChannel] = useState(null);
  const [messages, setMessages] = useState([]);
  const [newMessage, setNewMessage] = useState("");
  const [replyingTo, setReplyingTo] = useState(null);
  const [replyContent, setReplyContent] = useState("");
  const [onlineUsers, setOnlineUsers] = useState([]);
  const [searchQuery, setSearchQuery] = useState("");
  const [isInitialLoad, setIsInitialLoad] = useState(true);

  // Refs
  const messagesEndRef = useRef(null);
  const messageInputRef = useRef(null);

  const navigate = useNavigate();
  const { user, isAuthenticated, loading: authLoading } = useAuth();

  // Auto-scroll to bottom only within the messages container
  const scrollToBottom = (force = false) => {
    if (!messagesEndRef.current || !force) return;

    // Find the messages scroll container (ScrollArea viewport)
    const scrollContainer =
      messagesEndRef.current.closest("[data-radix-scroll-area-viewport]") ||
      messagesEndRef.current.parentElement;

    if (scrollContainer) {
      // Scroll the container, not the whole page
      scrollContainer.scrollTop = scrollContainer.scrollHeight;
    } else {
      // Fallback: scroll into view but only within the container
      messagesEndRef.current.scrollIntoView({
        behavior: "smooth",
        block: "end",
        inline: "nearest",
      });
    }
  };

  useEffect(() => {
    // Smart auto-scroll: only if user is near bottom of messages container
    if (messages.length > 0) {
      const scrollContainer =
        messagesEndRef.current?.closest("[data-radix-scroll-area-viewport]") ||
        messagesEndRef.current?.parentElement;

      if (scrollContainer) {
        const { scrollTop, scrollHeight, clientHeight } = scrollContainer;
        const isNearBottom = scrollHeight - scrollTop - clientHeight < 100;

        // Only auto-scroll if user is near bottom of messages
        if (isNearBottom) {
          setTimeout(() => scrollToBottom(true), 100);
        }
      }
    }
  }, [messages]);

  // Load channels on component mount
  useEffect(() => {
    if (isAuthenticated) {
      loadChannels();
    }
  }, [isAuthenticated]);

  // Set up periodic refresh when channel is selected (SSE disabled)
  useEffect(() => {
    if (selectedChannel && isAuthenticated) {
      loadMessages(selectedChannel.id);
      // Force scroll only on initial channel load
      setTimeout(() => scrollToBottom(true), 100);

      // Set up periodic refresh every 15 seconds for fresh content (NO AUTO-SCROLL)
      const refreshInterval = setInterval(() => {
        if (selectedChannel && isAuthenticated) {
          loadMessages(selectedChannel.id); // Just refresh, no scrolling
        }
      }, 15000);

      return () => {
        clearInterval(refreshInterval);
      };
    }
  }, [selectedChannel, isAuthenticated]);

  const loadChannels = async () => {
    try {
      const apiUrl =
        import.meta.env.VITE_API_URL || "http://127.0.0.1:8000/api";
      const token = localStorage.getItem("credwise_token");

      const response = await axios.get(`${apiUrl}/community/channels`, {
        headers: { Authorization: `Bearer ${token}` },
      });

      setChannels(response.data);

      // Auto-select first channel if none selected
      if (response.data.length > 0 && !selectedChannel) {
        setSelectedChannel(response.data[0]);
      }
    } catch (error) {
      console.error("Error loading channels:", error);
      toast.error("Failed to load channels");
    }
  };

  const loadMessages = async (channelId, before = null) => {
    setLoading(true);
    try {
      const apiUrl =
        import.meta.env.VITE_API_URL || "http://127.0.0.1:8000/api";
      const token = localStorage.getItem("credwise_token");

      if (!token) {
        console.log("No token available for loading messages");
        return;
      }

      const params = new URLSearchParams({ limit: "50" });
      if (before) params.append("before", before);

      const response = await axios.get(
        `${apiUrl}/community/channels/${channelId}/messages?${params}`,
        { headers: { Authorization: `Bearer ${token}` } },
      );

      // Timestamp parsing is now working correctly

      setMessages(response.data);
    } catch (error) {
      if (error.response?.status === 401) {
        console.log("Token expired, user needs to re-login");
        // Don't show error toast for expired tokens during periodic refresh
        return;
      }
      console.error("Error loading messages:", error);
      toast.error("Failed to load messages");
    } finally {
      setLoading(false);
    }
  };

  const setupSSEConnection = (channelId) => {
    // Temporarily disable SSE to ensure community works reliably
    // Real-time updates will be handled by manual refresh after actions
    console.log("SSE disabled - using manual refresh mode");
    return;

    if (eventSourceRef.current) {
      eventSourceRef.current.close();
    }

    const apiUrl = import.meta.env.VITE_API_URL || "http://127.0.0.1:8000/api";
    const token = localStorage.getItem("credwise_token");

    // Skip SSE if no token
    if (!token) {
      console.log("No token available for SSE connection");
      return;
    }

    // Pass token as query parameter since EventSource doesn't support custom headers
    const eventSource = new EventSource(
      `${apiUrl}/community/channels/${channelId}/sse?token=${encodeURIComponent(token)}`,
    );

    eventSource.onopen = () => {
      console.log("SSE connection opened");
    };

    eventSource.onmessage = (event) => {
      try {
        const data = JSON.parse(event.data);
        handleSSEEvent(data);
      } catch (error) {
        console.error("Error parsing SSE event:", error);
      }
    };

    eventSource.onerror = (error) => {
      console.error("SSE connection error:", error);

      // Close the connection to prevent infinite retries
      if (eventSourceRef.current) {
        eventSourceRef.current.close();
        eventSourceRef.current = null;
      }

      // Attempt to reconnect after 10 seconds (less aggressive)
      setTimeout(() => {
        if (selectedChannel && isAuthenticated) {
          console.log("Attempting to reconnect SSE...");
          setupSSEConnection(selectedChannel.id);
        }
      }, 10000);
    };

    eventSourceRef.current = eventSource;
  };

  const handleSSEEvent = (eventData) => {
    switch (eventData.event) {
      case "new_message":
        const newMessage = eventData.data;
        setMessages((prev) => {
          // Check if message already exists to avoid duplicates
          const exists = prev.some((msg) => msg.id === newMessage.id);
          if (exists) return prev;
          return [...prev, newMessage];
        });
        break;

      case "vote_update":
        const { message_id, upvotes, downvotes } = eventData.data;
        setMessages((prev) =>
          prev.map((msg) =>
            msg.id === message_id ? { ...msg, upvotes, downvotes } : msg,
          ),
        );
        break;

      case "user_joined":
        const userInfo = eventData.data;
        setOnlineUsers((prev) => {
          const exists = prev.some((u) => u.id === userInfo.id);
          if (exists) return prev;
          return [...prev, userInfo];
        });
        break;

      case "connected":
        console.log("Connected to channel:", eventData.data.channel_id);
        break;

      case "keepalive":
        // Just keep the connection alive
        break;

      default:
        console.log("Unknown SSE event:", eventData.event);
    }
  };

  const sendMessage = async () => {
    if (!newMessage.trim() || !selectedChannel) return;

    try {
      const apiUrl =
        import.meta.env.VITE_API_URL || "http://127.0.0.1:8000/api";
      const token = localStorage.getItem("credwise_token");

      const response = await axios.post(
        `${apiUrl}/community/channels/${selectedChannel.id}/messages`,
        {
          content: newMessage,
          mentions: extractMentions(newMessage),
        },
        { headers: { Authorization: `Bearer ${token}` } },
      );

      setNewMessage("");

      // Only scroll after sending YOUR OWN message
      setTimeout(() => {
        loadMessages(selectedChannel.id);
        scrollToBottom(true); // Force scroll only after sending
      }, 500);
    } catch (error) {
      console.error("Error sending message:", error);
      toast.error("Failed to send message");
    }
  };

  const sendReply = async (parentMessageId) => {
    if (!replyContent.trim()) return;

    try {
      const apiUrl =
        import.meta.env.VITE_API_URL || "http://127.0.0.1:8000/api";
      const token = localStorage.getItem("credwise_token");

      const response = await axios.post(
        `${apiUrl}/community/messages/${parentMessageId}/reply`,
        {
          content: replyContent,
          mentions: extractMentions(replyContent),
        },
        { headers: { Authorization: `Bearer ${token}` } },
      );

      setReplyContent("");
      setReplyingTo(null);

      // Only scroll after sending YOUR OWN reply
      setTimeout(() => {
        loadMessages(selectedChannel.id);
        scrollToBottom(true); // Force scroll only after replying
      }, 500);
    } catch (error) {
      console.error("Error sending reply:", error);
      toast.error("Failed to send reply");
    }
  };

  const voteMessage = async (messageId, voteType) => {
    try {
      const apiUrl =
        import.meta.env.VITE_API_URL || "http://127.0.0.1:8000/api";
      const token = localStorage.getItem("credwise_token");

      const response = await axios.post(
        `${apiUrl}/community/messages/${messageId}/vote`,
        { vote_type: voteType },
        { headers: { Authorization: `Bearer ${token}` } },
      );

      // Update the message locally if SSE is not working
      const updatedMessage = response.data;
      setMessages((prev) =>
        prev.map((msg) => (msg.id === messageId ? updatedMessage : msg)),
      );
    } catch (error) {
      console.error("Error voting on message:", error);
      toast.error("Failed to vote on message");
    }
  };

  const extractMentions = (content) => {
    const mentionRegex = /@(\w+)/g;
    const mentions = [];
    let match;

    while ((match = mentionRegex.exec(content)) !== null) {
      mentions.push(`@${match[1].toLowerCase()}`);
    }

    return mentions;
  };

  const getUserInitials = (fullName) => {
    if (!fullName) return "U";
    return fullName
      .split(" ")
      .map((n) => n[0])
      .join("")
      .toUpperCase()
      .slice(0, 2);
  };

  const handleKeyPress = (e, action) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      action();
    }
  };

  // Show loading while checking authentication
  if (authLoading) {
    return (
      <div className="min-h-screen bg-background flex items-center justify-center">
        <div className="text-center">
          <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-primary mx-auto mb-4"></div>
          <p className="text-muted-foreground">Loading...</p>
        </div>
      </div>
    );
  }

  // If not authenticated, show login prompt
  if (!isAuthenticated) {
    return (
      <div className="min-h-screen bg-background flex items-center justify-center p-6">
        <Card className="w-full max-w-md">
          <CardHeader className="text-center">
            <div className="mx-auto mb-4 p-3 bg-primary/10 rounded-xl w-fit">
              <MessageSquare className="h-8 w-8 text-primary" />
            </div>
            <CardTitle>Authentication Required</CardTitle>
            <CardDescription>
              Please log in to access the community
            </CardDescription>
          </CardHeader>
          <CardContent>
            <Button onClick={() => navigate("/auth")} className="w-full">
              Go to Login
            </Button>
          </CardContent>
        </Card>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-background">
      <div className="flex h-[calc(100vh-80px)]">
        {/* Left Sidebar - Channels */}
        <div className="w-64 bg-muted/30 border-r flex flex-col shadow-lg">
          {/* Header */}
          <div className="p-4 border-b">
            <div className="flex items-center gap-3 mb-4">
              <div className="p-2 bg-primary/10 rounded-lg">
                <MessageSquare className="h-6 w-6 text-primary" />
              </div>
              <div>
                <h1 className="text-lg font-bold">Community</h1>
                <p className="text-xs text-muted-foreground">
                  {channels.length} channels
                </p>
              </div>
            </div>

            <div className="relative">
              <Search className="absolute left-3 top-1/2 transform -translate-y-1/2 h-4 w-4 text-muted-foreground" />
              <Input
                placeholder="Search channels..."
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                className="pl-10 h-8"
              />
            </div>
          </div>

          {/* Channels List */}
          <ScrollArea className="flex-1">
            <div className="p-2 space-y-1">
              {channels
                .filter((channel) =>
                  channel.display_name
                    .toLowerCase()
                    .includes(searchQuery.toLowerCase()),
                )
                .map((channel) => (
                  <button
                    key={channel.id}
                    onClick={() => setSelectedChannel(channel)}
                    className={`w-full flex items-center gap-3 p-3 rounded-lg text-left transition-colors ${
                      selectedChannel?.id === channel.id
                        ? "bg-primary/10 text-primary"
                        : "hover:bg-muted/50"
                    }`}
                  >
                    <Hash className="h-4 w-4 flex-shrink-0" />
                    <div className="flex-1 min-w-0">
                      <p className="text-sm font-medium truncate">
                        {channel.display_name}
                      </p>
                      <p className="text-xs text-muted-foreground truncate">
                        {channel.message_count} messages
                      </p>
                    </div>
                    {channel.message_count > 0 && (
                      <Badge variant="secondary" className="text-xs">
                        {channel.message_count}
                      </Badge>
                    )}
                  </button>
                ))}
            </div>
          </ScrollArea>

          {/* Online Users */}
          <div className="p-4 border-t">
            <div className="flex items-center gap-2 mb-2">
              <Users className="h-4 w-4 text-muted-foreground" />
              <span className="text-sm font-medium">Online</span>
              <Badge variant="secondary" className="text-xs">
                {onlineUsers.length + 1}
              </Badge>
            </div>
            <div className="space-y-2">
              {/* Current user */}
              <div className="flex items-center gap-2">
                <div className="relative">
                  <Avatar className="h-6 w-6">
                    <AvatarFallback className="text-xs bg-primary text-primary-foreground">
                      {getUserInitials(user?.full_name)}
                    </AvatarFallback>
                  </Avatar>
                  <div className="absolute -bottom-0.5 -right-0.5 h-3 w-3 bg-green-500 border-2 border-background rounded-full"></div>
                </div>
                <span className="text-xs font-medium">You</span>
              </div>

              {/* Other online users */}
              {onlineUsers.slice(0, 5).map((onlineUser) => (
                <div key={onlineUser.id} className="flex items-center gap-2">
                  <div className="relative">
                    <Avatar className="h-6 w-6">
                      <AvatarFallback className="text-xs">
                        {getUserInitials(onlineUser.full_name)}
                      </AvatarFallback>
                    </Avatar>
                    <div className="absolute -bottom-0.5 -right-0.5 h-3 w-3 bg-green-500 border-2 border-background rounded-full"></div>
                  </div>
                  <span className="text-xs">{onlineUser.full_name}</span>
                </div>
              ))}
            </div>
          </div>
        </div>
        {/* Main Chat Area */}
        <div className="flex-1 flex flex-col max-h-full">
          {selectedChannel ? (
            <>
              {/* Channel Header */}
              <div className="p-4 border-b bg-background/95 backdrop-blur-sm shadow-sm">
                <div className="flex items-center justify-between">
                  <div className="flex items-center gap-3">
                    <Hash className="h-5 w-5 text-muted-foreground" />
                    <div>
                      <h2 className="text-lg font-semibold">
                        {selectedChannel.display_name}
                      </h2>
                      <p className="text-sm text-muted-foreground">
                        {selectedChannel.description}
                      </p>
                    </div>
                  </div>

                  <div className="flex items-center gap-2">
                    <Button
                      variant="ghost"
                      size="sm"
                      onClick={() => loadMessages(selectedChannel.id)}
                      disabled={loading}
                    >
                      <RefreshCw
                        className={`h-4 w-4 ${loading ? "animate-spin" : ""}`}
                      />
                    </Button>
                    <Button variant="ghost" size="sm">
                      <MoreVertical className="h-4 w-4" />
                    </Button>
                  </div>
                </div>
              </div>

              {/* Messages Area */}
              <ScrollArea className="flex-1 p-4 max-h-[calc(100vh-300px)]">
                <div className="space-y-4">
                  {loading && messages.length === 0 ? (
                    <div className="flex items-center justify-center py-8">
                      <div className="text-center">
                        <div className="animate-spin rounded-full h-6 w-6 border-b-2 border-primary mx-auto mb-2"></div>
                        <p className="text-sm text-muted-foreground">
                          Loading messages...
                        </p>
                      </div>
                    </div>
                  ) : messages.length === 0 ? (
                    <div className="flex items-center justify-center py-12">
                      <div className="text-center">
                        <MessageSquare className="h-12 w-12 text-muted-foreground mx-auto mb-4" />
                        <h3 className="text-lg font-medium mb-2">
                          No messages yet
                        </h3>
                        <p className="text-muted-foreground">
                          Be the first to start the conversation!
                        </p>
                      </div>
                    </div>
                  ) : (
                    messages.map((message) => (
                      <MessageComponent
                        key={message.id}
                        message={message}
                        currentUserId={user?.id}
                        onVote={voteMessage}
                        onReply={(msg) => setReplyingTo(msg)}
                        getUserInitials={getUserInitials}
                      />
                    ))
                  )}
                  <div ref={messagesEndRef} />
                </div>
              </ScrollArea>

              {/* Reply Bar */}
              <AnimatePresence>
                {replyingTo && (
                  <motion.div
                    initial={{ opacity: 0, height: 0 }}
                    animate={{ opacity: 1, height: "auto" }}
                    exit={{ opacity: 0, height: 0 }}
                    className="px-4 py-2 bg-muted/50 border-t shadow-md backdrop-blur-sm"
                  >
                    <div className="flex items-center gap-2 mb-2">
                      <Reply className="h-4 w-4 text-muted-foreground" />
                      <span className="text-sm text-muted-foreground">
                        Replying to{" "}
                        <span className="font-medium">
                          {replyingTo.user.full_name}
                        </span>
                      </span>
                      <Button
                        variant="ghost"
                        size="sm"
                        onClick={() => setReplyingTo(null)}
                        className="ml-auto h-6 w-6 p-0"
                      >
                        ×
                      </Button>
                    </div>
                    <div className="flex gap-2">
                      <UserMentionInput
                        placeholder="Type your reply..."
                        value={replyContent}
                        onChange={setReplyContent}
                        onKeyPress={(e) =>
                          handleKeyPress(e, () => sendReply(replyingTo.id))
                        }
                        className="flex-1 min-h-[50px] resize-none"
                      />
                      <Button
                        onClick={() => sendReply(replyingTo.id)}
                        disabled={!replyContent.trim()}
                        className="self-end"
                      >
                        <Send className="h-4 w-4" />
                      </Button>
                    </div>
                  </motion.div>
                )}
              </AnimatePresence>

              {/* Message Input */}
              <div className="p-3 border-t bg-background/95 backdrop-blur-sm shadow-lg">
                <div className="flex gap-2">
                  <div className="flex-1 relative">
                    <UserMentionInput
                      ref={messageInputRef}
                      placeholder={`Message #${selectedChannel.display_name.toLowerCase().replace(/[^a-z0-9]/g, "-")}`}
                      value={newMessage}
                      onChange={setNewMessage}
                      onKeyPress={(e) => handleKeyPress(e, sendMessage)}
                      className="min-h-[50px] resize-none pr-20"
                    />
                    <div className="absolute bottom-2 right-2 flex gap-1">
                      <Button variant="ghost" size="sm" className="h-8 w-8 p-0">
                        <AtSign className="h-4 w-4" />
                      </Button>
                      <Button variant="ghost" size="sm" className="h-8 w-8 p-0">
                        <Smile className="h-4 w-4" />
                      </Button>
                    </div>
                  </div>
                  <Button
                    onClick={sendMessage}
                    disabled={!newMessage.trim()}
                    className="self-end"
                  >
                    <Send className="h-4 w-4" />
                  </Button>
                </div>
                <div className="flex items-center justify-between mt-1 text-xs text-muted-foreground">
                  <span>Use @credwise to mention the AI assistant</span>
                  <span>Press Enter to send, Shift+Enter for new line</span>
                </div>
              </div>
            </>
          ) : (
            <div className="flex-1 flex items-center justify-center">
              <div className="text-center">
                <Hash className="h-12 w-12 text-muted-foreground mx-auto mb-4" />
                <h3 className="text-lg font-medium mb-2">Select a channel</h3>
                <p className="text-muted-foreground">
                  Choose a channel from the sidebar to start chatting
                </p>
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
};

// Message Component
const MessageComponent = ({
  message,
  currentUserId,
  onVote,
  onReply,
  getUserInitials,
}) => {
  const [showActions, setShowActions] = useState(false);
  const isCurrentUser = message.user.id === currentUserId;
  const isAIBot = message.is_ai_response;

  return (
    <motion.div
      initial={{ opacity: 0, y: 10 }}
      animate={{ opacity: 1, y: 0 }}
      className={`group relative ${
        isAIBot
          ? "bg-primary/5 rounded-lg p-3 shadow-md border border-primary/10"
          : "hover:bg-muted/30 rounded-lg p-2 shadow-sm hover:shadow-md transition-all duration-200"
      }`}
      onMouseEnter={() => setShowActions(true)}
      onMouseLeave={() => setShowActions(false)}
    >
      <div className="flex gap-3">
        {/* Avatar */}
        <div className="relative flex-shrink-0">
          <Avatar className="h-10 w-10">
            <AvatarFallback
              className={`text-sm ${
                isAIBot
                  ? "bg-primary text-primary-foreground"
                  : isCurrentUser
                    ? "bg-blue-500 text-white"
                    : "bg-muted"
              }`}
            >
              {isAIBot ? (
                <Bot className="h-5 w-5" />
              ) : (
                getUserInitials(message.user.full_name)
              )}
            </AvatarFallback>
          </Avatar>
          {isAIBot && (
            <div className="absolute -bottom-1 -right-1 h-4 w-4 bg-primary rounded-full flex items-center justify-center">
              <Zap className="h-2.5 w-2.5 text-primary-foreground" />
            </div>
          )}
        </div>

        {/* Message Content */}
        <div className="flex-1 min-w-0">
          {/* Header */}
          <div className="flex items-center gap-2 mb-1">
            <span
              className={`font-medium text-sm ${
                isAIBot ? "text-primary" : isCurrentUser ? "text-blue-600" : ""
              }`}
            >
              {message.user.full_name}
              {isAIBot && (
                <Badge variant="secondary" className="ml-2 text-xs">
                  AI Assistant
                </Badge>
              )}
            </span>
            {message.user.is_verified && (
              <CheckCircle className="h-3 w-3 text-green-500" />
            )}
          </div>

          {/* Message Text */}
          <div
            className={`text-sm leading-relaxed mb-2 community-markdown ${isAIBot ? "ai-bot-message" : ""}`}
            style={{ color: "#000000" }}
          >
            <ReactMarkdown
              remarkPlugins={[remarkGfm]}
              components={{
                // Custom styling for markdown elements with forced colors for ALL messages
                p: ({ children }) => (
                  <p style={{ color: "#000000" }}>{children}</p>
                ),
                strong: ({ children }) => (
                  <strong style={{ color: "#000000", fontWeight: "700" }}>
                    {children}
                  </strong>
                ),
                em: ({ children }) => (
                  <em style={{ color: "#000000" }}>{children}</em>
                ),
                ul: ({ children }) => (
                  <ul style={{ color: "#000000" }}>{children}</ul>
                ),
                ol: ({ children }) => (
                  <ol style={{ color: "#000000" }}>{children}</ol>
                ),
                li: ({ children }) => (
                  <li style={{ color: "#000000" }}>{children}</li>
                ),
                blockquote: ({ children }) => (
                  <blockquote
                    style={{
                      color: "#374151",
                      background: "#f3f4f6",
                      borderLeft: "4px solid #1e40af",
                    }}
                  >
                    {children}
                  </blockquote>
                ),
                code: ({ inline, children }) =>
                  inline ? (
                    <code style={{ color: "#dc2626", background: "#f3f4f6" }}>
                      {children}
                    </code>
                  ) : (
                    <pre>
                      <code style={{ color: "#000000" }}>{children}</code>
                    </pre>
                  ),
                h1: ({ children }) => (
                  <h1 style={{ color: "#1e40af", fontWeight: "700" }}>
                    {children}
                  </h1>
                ),
                h2: ({ children }) => (
                  <h2 style={{ color: "#1e40af", fontWeight: "700" }}>
                    {children}
                  </h2>
                ),
                h3: ({ children }) => (
                  <h3 style={{ color: "#1e40af", fontWeight: "700" }}>
                    {children}
                  </h3>
                ),
                a: ({ href, children }) => (
                  <a
                    href={href}
                    target="_blank"
                    rel="noopener noreferrer"
                    style={{ color: "#1e40af" }}
                  >
                    {children}
                  </a>
                ),
              }}
            >
              {message.content}
            </ReactMarkdown>
          </div>

          {/* Mentions */}
          {message.mentions.length > 0 && (
            <div className="flex flex-wrap gap-1 mb-2">
              {message.mentions.map((mention, index) => (
                <Badge key={index} variant="outline" className="text-xs">
                  {mention}
                </Badge>
              ))}
            </div>
          )}

          {/* Actions Bar */}
          <div className="flex items-center gap-2">
            {/* Vote Buttons */}
            <div className="flex items-center gap-1">
              <Button
                variant="ghost"
                size="sm"
                onClick={() => onVote(message.id, "upvote")}
                className={`h-7 px-2 ${
                  message.user_vote === "upvote"
                    ? "bg-green-100 text-green-600"
                    : ""
                }`}
              >
                <ThumbsUp className="h-3 w-3 mr-1" />
                <span className="text-xs">{message.upvotes}</span>
              </Button>

              <Button
                variant="ghost"
                size="sm"
                onClick={() => onVote(message.id, "downvote")}
                className={`h-7 px-2 ${
                  message.user_vote === "downvote"
                    ? "bg-red-100 text-red-600"
                    : ""
                }`}
              >
                <ThumbsDown className="h-3 w-3 mr-1" />
                <span className="text-xs">{message.downvotes}</span>
              </Button>
            </div>

            {/* Reply Button */}
            <Button
              variant="ghost"
              size="sm"
              onClick={() => onReply(message)}
              className="h-7 px-2"
            >
              <Reply className="h-3 w-3 mr-1" />
              <span className="text-xs">{message.reply_count}</span>
            </Button>
          </div>
        </div>
      </div>

      {/* Hover Actions */}
      <AnimatePresence>
        {showActions && (
          <motion.div
            initial={{ opacity: 0, scale: 0.95 }}
            animate={{ opacity: 1, scale: 1 }}
            exit={{ opacity: 0, scale: 0.95 }}
            className="absolute top-0 right-0 bg-background border rounded-lg shadow-lg p-1 flex gap-1"
          >
            <Button
              variant="ghost"
              size="sm"
              onClick={() => onVote(message.id, "upvote")}
              className="h-8 w-8 p-0"
            >
              <ThumbsUp className="h-4 w-4" />
            </Button>
            <Button
              variant="ghost"
              size="sm"
              onClick={() => onReply(message)}
              className="h-8 w-8 p-0"
            >
              <Reply className="h-4 w-4" />
            </Button>
          </motion.div>
        )}
      </AnimatePresence>
    </motion.div>
  );
};

export default CommunitySupport;
