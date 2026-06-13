"use client";

import { Bot, MessageCircleQuestion, Send, User } from "lucide-react";
import { useCallback, useEffect, useRef, useState } from "react";
import { apiFetch } from "@/lib/api";
import type { ChatMessage, ChatResponse, Citation } from "@/lib/types";
import { CitationThumbnail } from "@/components/CitationThumbnail";
import { PageModal } from "@/components/PageModal";
import { VoiceInput } from "@/components/VoiceInput";

const SUGGESTIONS = [
  "What was Q3 revenue for Acme Corporation?",
  "Summarize the contract terms between NovaTech and Greenfield",
  "What medications were prescribed in the medical record?",
  "What is the total amount due on invoice INV-2024-0892?",
];

function TypingIndicator() {
  return (
    <div className="typing-indicator">
      <div className="message-avatar message-avatar-assistant">
        <Bot size={16} />
      </div>
      <div className="typing-dots">
        <span />
        <span />
        <span />
      </div>
    </div>
  );
}

export default function ChatPage() {
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [input, setInput] = useState("");
  const [sessionId, setSessionId] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const [modalCitation, setModalCitation] = useState<Citation | null>(null);
  const [liveTranscript, setLiveTranscript] = useState("");
  const messagesEndRef = useRef<HTMLDivElement>(null);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages, loading]);

  const sendMessage = useCallback(
    async (text: string) => {
      const trimmed = text.trim();
      if (!trimmed || loading) return;

      setMessages((prev) => [
        ...prev,
        { id: crypto.randomUUID(), role: "user", content: trimmed },
      ]);
      setInput("");
      setLoading(true);

      try {
        const res = await apiFetch<ChatResponse>("/api/chat", {
          method: "POST",
          body: JSON.stringify({ message: trimmed, session_id: sessionId }),
        });
        setSessionId(res.session_id);
        setMessages((prev) => [
          ...prev,
          {
            id: crypto.randomUUID(),
            role: "assistant",
            content: res.answer,
            citations: res.citations,
          },
        ]);
      } catch (err) {
        setMessages((prev) => [
          ...prev,
          {
            id: crypto.randomUUID(),
            role: "assistant",
            content: `Sorry, something went wrong: ${err instanceof Error ? err.message : "Request failed"}`,
          },
        ]);
      } finally {
        setLoading(false);
      }
    },
    [loading, sessionId]
  );

  const handleVoiceTranscript = useCallback((text: string) => {
    setLiveTranscript(text);
    setInput(text);
  }, []);

  const handleFinalTranscript = useCallback((text: string) => {
    setLiveTranscript("");
    setInput(text);
  }, []);

  return (
    <>
      <div className="card chat-container">
        <div className="chat-header">
          <div className="chat-header-text">
            <h1>Document Chat</h1>
            <p>Ask questions — answers cite the exact source page</p>
          </div>
          <div className="chat-status">
            <span className="status-dot" />
            Knowledge base ready
          </div>
        </div>

        <div className="chat-messages">
          {messages.length === 0 ? (
            <div className="empty-state">
              <div className="empty-icon">
                <MessageCircleQuestion size={26} />
              </div>
              <h2>What would you like to know?</h2>
              <p>6 sample documents are pre-loaded. Pick a question or type your own below.</p>
              <div className="suggestions">
                {SUGGESTIONS.map((s) => (
                  <button key={s} className="suggestion-chip" onClick={() => sendMessage(s)}>
                    {s}
                  </button>
                ))}
              </div>
            </div>
          ) : (
            <>
              {messages.map((msg) => (
                <div
                  key={msg.id}
                  className={`message-row message-row-${msg.role}`}
                >
                  <div className={`message-avatar message-avatar-${msg.role}`}>
                    {msg.role === "user" ? <User size={14} /> : <Bot size={16} />}
                  </div>
                  <div className={`message-bubble message-bubble-${msg.role}`}>
                    <div className="message-content">{msg.content}</div>
                    {msg.citations && msg.citations.length > 0 && (
                      <div className="citations-section">
                        <div className="citations-label">Sources</div>
                        <div className="citations-row">
                          {msg.citations.map((c) => (
                            <CitationThumbnail
                              key={`${c.document_id}-${c.page_number}`}
                              citation={c}
                              onClick={setModalCitation}
                            />
                          ))}
                        </div>
                      </div>
                    )}
                  </div>
                </div>
              ))}
              {loading && <TypingIndicator />}
            </>
          )}
          <div ref={messagesEndRef} />
        </div>

        <div className="chat-input-area">
          {liveTranscript && (
            <div className="voice-transcript">
              <span className="voice-pulse" />
              {liveTranscript}
            </div>
          )}
          <div className="input-row">
            <textarea
              className="chat-textarea"
              value={input}
              onChange={(e) => setInput(e.target.value)}
              onKeyDown={(e) => {
                if (e.key === "Enter" && !e.shiftKey) {
                  e.preventDefault();
                  sendMessage(input);
                }
              }}
              placeholder="Ask about your documents..."
              rows={1}
              disabled={loading}
            />
            <VoiceInput onTranscript={handleVoiceTranscript} onFinalTranscript={handleFinalTranscript} />
            <button
              className="btn btn-primary btn-icon"
              onClick={() => sendMessage(input)}
              disabled={loading || !input.trim()}
              title="Send message"
            >
              <Send size={18} />
            </button>
          </div>
          <p className="input-hint">Enter to send · Shift+Enter for new line · Mic for voice input</p>
        </div>
      </div>

      <PageModal citation={modalCitation} onClose={() => setModalCitation(null)} />
    </>
  );
}
