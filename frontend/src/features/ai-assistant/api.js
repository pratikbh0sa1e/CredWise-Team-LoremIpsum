/**
 * AI Assistant API Client
 * Feature: F015 - AI Financial Assistant
 */

import { api } from "../../lib/api";
import { startTrace } from "../../lib/firebase";

const AI_ASSISTANT_BASE = "/v2/ai-assistant";

/**
 * Send a chat message (non-streaming)
 */
export async function sendChatMessage(
  message,
  sessionId = null,
  userId = null,
  includeContext = true,
) {
  const t = startTrace("ai_chat_response");
  const params = userId ? `?user_id=${userId}` : "";
  try {
    const response = await api.post(`${AI_ASSISTANT_BASE}/chat${params}`, {
      message,
      session_id: sessionId,
      include_context: includeContext,
    });
    t.stop();
    return response.data;
  } catch (e) {
    t.stop();
    throw e;
  }
}

/**
 * Send a chat message with streaming response
 * Returns an EventSource-like interface
 */
export function streamChatMessage(
  message,
  sessionId = null,
  userId = null,
  includeContext = true,
  onToken,
  onEnd,
  onError,
) {
  const token = localStorage.getItem("credwise_token");

  // Use fetch with ReadableStream for SSE
  // Note: VITE_API_URL already includes /api, but we need to ensure the path is correct
  const baseUrl = import.meta.env.VITE_API_URL || "http://localhost:8000/api";
  const url = new URL(`${baseUrl}${AI_ASSISTANT_BASE}/chat/stream`);
  if (userId) url.searchParams.append("user_id", userId);

  fetch(url.toString(), {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      Authorization: `Bearer ${token}`,
    },
    body: JSON.stringify({
      message,
      session_id: sessionId,
      include_context: includeContext,
    }),
  })
    .then((response) => {
      if (!response.ok) {
        throw new Error(`HTTP error! status: ${response.status}`);
      }

      const reader = response.body.getReader();
      const decoder = new TextDecoder();
      let buffer = "";

      function processStream() {
        reader
          .read()
          .then(({ done, value }) => {
            if (done) {
              if (onEnd) onEnd();
              return;
            }

            buffer += decoder.decode(value, { stream: true });
            const lines = buffer.split("\n\n");
            buffer = lines.pop() || "";

            for (const line of lines) {
              if (line.startsWith("data: ")) {
                try {
                  const data = JSON.parse(line.slice(6));

                  if (data.type === "token" && onToken) {
                    onToken(data.content, data.session_id);
                  } else if (data.type === "session" && onToken) {
                    // Session info received
                  } else if (data.type === "end" && onEnd) {
                    onEnd(data.session_id);
                  } else if (data.type === "error" && onError) {
                    onError(data.content);
                  }
                } catch (e) {
                  console.error("Error parsing SSE data:", e);
                }
              }
            }

            processStream();
          })
          .catch((error) => {
            if (onError) onError(error.message);
          });
      }

      processStream();
    })
    .catch((error) => {
      if (onError) onError(error.message);
    });
}

/**
 * Get session history
 */
export async function getSessionHistory(sessionId) {
  const response = await api.get(`${AI_ASSISTANT_BASE}/session/${sessionId}`);
  return response.data;
}

/**
 * Get all sessions for a user
 */
export async function getUserSessions(userId = null) {
  const params = userId ? `?user_id=${userId}` : "";
  const response = await api.get(`${AI_ASSISTANT_BASE}/sessions${params}`);
  return response.data;
}

/**
 * Delete a session
 */
export async function deleteSession(sessionId) {
  const response = await api.delete(
    `${AI_ASSISTANT_BASE}/session/${sessionId}`,
  );
  return response.data;
}

/**
 * Update a session's title
 */
export async function updateSessionTitle(sessionId, title) {
  const response = await api.patch(
    `${AI_ASSISTANT_BASE}/session/${sessionId}/title`,
    { title },
  );
  return response.data;
}

/**
 * Upload a document for RAG
 */
export async function uploadDocument(file, userId = null) {
  const t = startTrace("ai_document_upload");
  const formData = new FormData();
  formData.append("file", file);
  const params = userId ? `?user_id=${userId}` : "";
  try {
    const response = await api.post(
      `${AI_ASSISTANT_BASE}/upload${params}`,
      formData,
      { headers: { "Content-Type": "multipart/form-data" } },
    );
    t.stop();
    return response.data;
  } catch (e) {
    t.stop();
    throw e;
  }
}

/**
 * List uploaded documents
 */
export async function listDocuments(userId = null) {
  const params = userId ? `?user_id=${userId}` : "";
  const response = await api.get(`${AI_ASSISTANT_BASE}/documents${params}`);
  return response.data;
}

/**
 * Health check
 */
export async function healthCheck() {
  const response = await api.get(`${AI_ASSISTANT_BASE}/health`);
  return response.data;
}

export const aiAssistantApi = {
  sendChatMessage,
  streamChatMessage,
  getSessionHistory,
  getUserSessions,
  deleteSession,
  updateSessionTitle,
  uploadDocument,
  listDocuments,
  healthCheck,
};
