import React, { useState, useRef, useEffect } from 'react';
import { Send, Loader2, Bot, User, Sparkles, MessageSquare, Trash2, Upload, FileText, X } from 'lucide-react';
import { motion, AnimatePresence } from 'framer-motion';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import { useAuth } from '../../contexts/AuthContext';
import { aiAssistantApi } from './api';
import toast from 'react-hot-toast';

// Chat Message Component
function ChatMessage({ message, isUser, isStreaming }) {
  return (
    <motion.div
      initial={{ opacity: 0, y: 10 }}
      animate={{ opacity: 1, y: 0 }}
      className={`flex gap-3 ${isUser ? 'flex-row-reverse' : ''}`}
    >
      {/* Avatar */}
      <div className={`flex-shrink-0 w-8 h-8 rounded-full flex items-center justify-center ${
        isUser ? 'bg-teal-600' : 'bg-gradient-to-br from-purple-500 to-indigo-600'
      }`}>
        {isUser ? (
          <User className="w-4 h-4 text-white" />
        ) : (
          <Bot className="w-4 h-4 text-white" />
        )}
      </div>
      
      {/* Message Bubble */}
      <div className={`max-w-[80%] rounded-2xl px-4 py-3 ${
        isUser 
          ? 'bg-teal-600 text-white' 
          : 'bg-white border border-stone-200 text-stone-800 shadow-sm'
      }`}>
        {isUser ? (
          <p className="text-sm whitespace-pre-wrap">{message}</p>
        ) : (
          <div className="prose prose-sm prose-stone max-w-none">
            <ReactMarkdown 
              remarkPlugins={[remarkGfm]}
              components={{
                p: ({node, ...props}) => <p className="mb-2 last:mb-0" {...props} />,
                ul: ({node, ...props}) => <ul className="list-disc list-inside mb-2" {...props} />,
                ol: ({node, ...props}) => <ol className="list-decimal list-inside mb-2" {...props} />,
                li: ({node, ...props}) => <li className="text-sm" {...props} />,
                strong: ({node, ...props}) => <strong className="font-semibold text-stone-900" {...props} />,
                code: ({node, inline, ...props}) => 
                  inline 
                    ? <code className="bg-stone-100 px-1 py-0.5 rounded text-xs" {...props} />
                    : <code className="block bg-stone-100 p-2 rounded text-xs overflow-x-auto" {...props} />,
              }}
            >
              {message}
            </ReactMarkdown>
            {isStreaming && (
              <span className="inline-block w-2 h-4 bg-teal-600 animate-pulse ml-1" />
            )}
          </div>
        )}
      </div>
    </motion.div>
  );
}

// Suggested Prompts Component
function SuggestedPrompts({ onSelect }) {
  const prompts = [
    { icon: '💰', text: 'Calculate EMI for ₹10 lakh loan at 10% for 5 years' },
    { icon: '📊', text: 'How can I improve my credit score?' },
    { icon: '🏠', text: 'What are the home loan options available?' },
    { icon: '💡', text: 'Tips for managing personal finances' }
  ];
  
  return (
    <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
      {prompts.map((prompt, idx) => (
        <button
          key={idx}
          onClick={() => onSelect(prompt.text)}
          className="flex items-center gap-3 p-3 bg-white border border-stone-200 rounded-xl hover:border-teal-300 hover:bg-teal-50 transition-all text-left group"
        >
          <span className="text-xl">{prompt.icon}</span>
          <span className="text-sm text-stone-600 group-hover:text-teal-700">{prompt.text}</span>
        </button>
      ))}
    </div>
  );
}

// Main AI Assistant Page
export default function AIAssistantPage() {
  const { user } = useAuth();
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const [sessionId, setSessionId] = useState(null);
  const [showUpload, setShowUpload] = useState(false);
  const [documents, setDocuments] = useState([]);
  const messagesEndRef = useRef(null);
  const inputRef = useRef(null);

  // Scroll to bottom when messages change
  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages]);

  // Load documents on mount
  useEffect(() => {
    loadDocuments();
  }, [user]);

  const loadDocuments = async () => {
    try {
      const result = await aiAssistantApi.listDocuments(user?.id);
      if (result.success) {
        setDocuments(result.documents || []);
      }
    } catch (error) {
      console.error('Error loading documents:', error);
    }
  };

  const handleSend = async () => {
    if (!input.trim() || isLoading) return;

    const userMessage = input.trim();
    setInput('');
    setIsLoading(true);

    // Add user message
    setMessages(prev => [...prev, { role: 'user', content: userMessage }]);

    // Add placeholder for AI response
    setMessages(prev => [...prev, { role: 'assistant', content: '', isStreaming: true }]);

    try {
      let fullResponse = '';

      // Use streaming
      aiAssistantApi.streamChatMessage(
        userMessage,
        sessionId,
        true,
        // onToken
        (token, sid) => {
          if (sid && !sessionId) {
            setSessionId(sid);
          }
          fullResponse += token;
          setMessages(prev => {
            const newMessages = [...prev];
            const lastIdx = newMessages.length - 1;
            if (newMessages[lastIdx]?.role === 'assistant') {
              newMessages[lastIdx] = { 
                role: 'assistant', 
                content: fullResponse,
                isStreaming: true 
              };
            }
            return newMessages;
          });
        },
        // onEnd
        (sid) => {
          if (sid) setSessionId(sid);
          setMessages(prev => {
            const newMessages = [...prev];
            const lastIdx = newMessages.length - 1;
            if (newMessages[lastIdx]?.role === 'assistant') {
              newMessages[lastIdx] = { 
                role: 'assistant', 
                content: fullResponse,
                isStreaming: false 
              };
            }
            return newMessages;
          });
          setIsLoading(false);
        },
        // onError
        (error) => {
          console.error('Stream error:', error);
          setMessages(prev => {
            const newMessages = [...prev];
            const lastIdx = newMessages.length - 1;
            if (newMessages[lastIdx]?.role === 'assistant') {
              newMessages[lastIdx] = { 
                role: 'assistant', 
                content: 'Sorry, I encountered an error. Please try again.',
                isStreaming: false 
              };
            }
            return newMessages;
          });
          setIsLoading(false);
          toast.error('Failed to get response');
        }
      );
    } catch (error) {
      console.error('Error sending message:', error);
      setIsLoading(false);
      toast.error('Failed to send message');
    }
  };

  const handleKeyDown = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSend();
    }
  };

  const handleClearChat = () => {
    setMessages([]);
    setSessionId(null);
    toast.success('Chat cleared');
  };

  const handleFileUpload = async (e) => {
    const file = e.target.files?.[0];
    if (!file) return;

    if (!file.name.endsWith('.pdf')) {
      toast.error('Only PDF files are supported');
      return;
    }

    try {
      const result = await aiAssistantApi.uploadDocument(file, user?.id);
      if (result.success) {
        toast.success(`Document uploaded: ${result.chunk_count} chunks processed`);
        loadDocuments();
        setShowUpload(false);
      }
    } catch (error) {
      console.error('Upload error:', error);
      toast.error('Failed to upload document');
    }
  };

  return (
    <div className="min-h-screen bg-gradient-to-b from-stone-50 to-stone-100">
      <div className="max-w-4xl mx-auto px-4 py-6">
        {/* Header */}
        <div className="flex items-center justify-between mb-6">
          <div className="flex items-center gap-3">
            <div className="p-2 bg-gradient-to-br from-teal-500 to-teal-600 rounded-xl shadow-lg">
              <Sparkles className="w-6 h-6 text-white" />
            </div>
            <div>
              <h1 className="text-2xl font-bold text-stone-900">AI Financial Assistant</h1>
              <p className="text-sm text-stone-500">Ask me anything about loans, EMIs, or credit</p>
            </div>
          </div>
          
          <div className="flex items-center gap-2">
            <button
              onClick={() => setShowUpload(!showUpload)}
              className="p-2 text-stone-500 hover:text-teal-600 hover:bg-teal-50 rounded-lg transition-colors"
              title="Upload document"
            >
              <Upload className="w-5 h-5" />
            </button>
            {messages.length > 0 && (
              <button
                onClick={handleClearChat}
                className="p-2 text-stone-500 hover:text-red-600 hover:bg-red-50 rounded-lg transition-colors"
                title="Clear chat"
              >
                <Trash2 className="w-5 h-5" />
              </button>
            )}
          </div>
        </div>

        {/* Document Upload Panel */}
        <AnimatePresence>
          {showUpload && (
            <motion.div
              initial={{ opacity: 0, height: 0 }}
              animate={{ opacity: 1, height: 'auto' }}
              exit={{ opacity: 0, height: 0 }}
              className="mb-6 overflow-hidden"
            >
              <div className="bg-white rounded-xl border border-stone-200 p-4">
                <div className="flex items-center justify-between mb-3">
                  <h3 className="font-medium text-stone-900 flex items-center gap-2">
                    <FileText className="w-4 h-4" />
                    Upload Documents for Analysis
                  </h3>
                  <button onClick={() => setShowUpload(false)} className="text-stone-400 hover:text-stone-600">
                    <X className="w-4 h-4" />
                  </button>
                </div>
                
                <label className="flex flex-col items-center justify-center w-full h-32 border-2 border-dashed border-stone-300 rounded-lg cursor-pointer hover:border-teal-400 hover:bg-teal-50 transition-colors">
                  <div className="flex flex-col items-center">
                    <Upload className="w-8 h-8 text-stone-400 mb-2" />
                    <p className="text-sm text-stone-500">Click to upload PDF</p>
                    <p className="text-xs text-stone-400 mt-1">Your documents will be analyzed for Q&A</p>
                  </div>
                  <input type="file" className="hidden" accept=".pdf" onChange={handleFileUpload} />
                </label>

                {documents.length > 0 && (
                  <div className="mt-4">
                    <p className="text-xs text-stone-500 mb-2">Uploaded Documents:</p>
                    <div className="flex flex-wrap gap-2">
                      {documents.map((doc, idx) => (
                        <span key={idx} className="text-xs bg-stone-100 text-stone-600 px-2 py-1 rounded-full">
                          {doc.filename}
                        </span>
                      ))}
                    </div>
                  </div>
                )}
              </div>
            </motion.div>
          )}
        </AnimatePresence>

        {/* Chat Container */}
        <div className="bg-white rounded-2xl shadow-lg border border-stone-200 overflow-hidden">
          {/* Messages Area */}
          <div className="h-[500px] overflow-y-auto p-6 space-y-4">
            {messages.length === 0 ? (
              <div className="h-full flex flex-col items-center justify-center text-center">
                <div className="w-16 h-16 bg-gradient-to-br from-teal-100 to-teal-200 rounded-full flex items-center justify-center mb-4">
                  <MessageSquare className="w-8 h-8 text-teal-600" />
                </div>
                <h3 className="text-lg font-semibold text-stone-900 mb-2">
                  How can I help you today?
                </h3>
                <p className="text-sm text-stone-500 mb-6 max-w-md">
                  I can help you with loan calculations, credit guidance, financial tips, and more.
                </p>
                <SuggestedPrompts onSelect={(text) => setInput(text)} />
              </div>
            ) : (
              <>
                {messages.map((msg, idx) => (
                  <ChatMessage
                    key={idx}
                    message={msg.content}
                    isUser={msg.role === 'user'}
                    isStreaming={msg.isStreaming}
                  />
                ))}
                <div ref={messagesEndRef} />
              </>
            )}
          </div>

          {/* Input Area */}
          <div className="border-t border-stone-200 p-4 bg-stone-50">
            <div className="flex items-end gap-3">
              <div className="flex-1 relative">
                <textarea
                  ref={inputRef}
                  value={input}
                  onChange={(e) => setInput(e.target.value)}
                  onKeyDown={handleKeyDown}
                  placeholder="Ask about loans, EMI, credit score, or financial advice..."
                  className="w-full resize-none rounded-xl border border-stone-300 bg-white px-4 py-3 pr-12 text-sm focus:outline-none focus:ring-2 focus:ring-teal-500 focus:border-transparent transition-all"
                  rows={1}
                  style={{ minHeight: '48px', maxHeight: '120px' }}
                />
              </div>
              <button
                onClick={handleSend}
                disabled={!input.trim() || isLoading}
                className="flex-shrink-0 h-12 w-12 bg-teal-600 hover:bg-teal-700 disabled:bg-stone-300 disabled:cursor-not-allowed rounded-xl flex items-center justify-center transition-colors shadow-md"
              >
                {isLoading ? (
                  <Loader2 className="w-5 h-5 text-white animate-spin" />
                ) : (
                  <Send className="w-5 h-5 text-white" />
                )}
              </button>
            </div>
            <p className="text-xs text-stone-400 mt-2 text-center">
              Press Enter to send • Shift+Enter for new line
            </p>
          </div>
        </div>

        {/* Footer */}
        <p className="text-center text-xs text-stone-400 mt-4">
          CredWise AI Assistant • Your financial guidance companion
        </p>
      </div>
    </div>
  );
}
