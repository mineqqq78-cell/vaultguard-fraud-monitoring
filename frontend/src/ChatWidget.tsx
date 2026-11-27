import { createContext, useContext, useEffect, useRef, useState } from "react";
import type { FormEvent, ReactNode } from "react";
import {
  Bot,
  Loader2,
  RotateCcw,
  Send,
  Sparkles,
  X,
} from "lucide-react";
import { errorText, sendChat } from "./api";
import type { ChatContextTarget, ChatMessage } from "./types";

const SUGGESTIONS = [
  "Tổng quan giao dịch và cảnh báo hiện tại?",
  "Top cảnh báo rủi ro cao nhất?",
  "Tỷ lệ cảnh báo theo loại giao dịch và xu hướng theo step?",
];

type ChatCtx = {
  open: boolean;
  setOpen: (v: boolean) => void;
  openWithContext: (target: ChatContextTarget, initialPrompt?: string) => void;
};

const ChatContext = createContext<ChatCtx>({
  open: false,
  setOpen: () => {},
  openWithContext: () => {},
});

export const useChat = () => useContext(ChatContext);

export function ChatProvider({ children }: { children: ReactNode }) {
  const [open, setOpen] = useState(false);
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [input, setInput] = useState("");
  const [busy, setBusy] = useState(false);
  const [target, setTarget] = useState<ChatContextTarget | null>(null);
  const endRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    endRef.current?.scrollIntoView?.({ behavior: "smooth" });
  }, [messages, busy, open]);

  async function ask(
    text: string,
    overrideTarget?: ChatContextTarget | null,
  ) {
    const clean = text.trim();
    if (!clean || busy) return;
    const activeTarget =
      overrideTarget !== undefined ? overrideTarget : target;
    const userMsg: ChatMessage = {
      id: "u-" + Date.now(),
      role: "user",
      text: clean,
    };
    const historyPayload = messages
      .filter((m) => !m.error)
      .slice(-8)
      .map((m) => ({ role: m.role, text: m.text }));

    setMessages((prev) => [...prev, userMsg]);
    setInput("");
    setBusy(true);
    try {
      const data = await sendChat({
        message: clean,
        alert_id: activeTarget?.alertId,
        transaction_id: activeTarget?.transactionId,
        history: historyPayload,
      });
      setMessages((prev) => [
        ...prev,
        { id: "m-" + Date.now(), role: "model", text: data.reply },
      ]);
    } catch (e) {
      setMessages((prev) => [
        ...prev,
        {
          id: "e-" + Date.now(),
          role: "model",
          text: errorText(e),
          error: true,
        },
      ]);
    } finally {
      setBusy(false);
    }
  }

  function openWithContext(
    nextTarget: ChatContextTarget,
    initialPrompt?: string,
  ) {
    setTarget(nextTarget);
    setOpen(true);
    if (initialPrompt) {
      void ask(initialPrompt, nextTarget);
    }
  }

  function submit(e: FormEvent) {
    e.preventDefault();
    void ask(input);
  }

  return (
    <ChatContext.Provider value={{ open, setOpen, openWithContext }}>
      {children}
      <div className="chat-root">
        {open && (
          <section
            className="chat-panel"
            role="dialog"
            aria-label="Trợ lý AI VaultGuard"
          >
            <header className="chat-header">
              <div className="chat-title">
                <span className="chat-avatar">
                  <Sparkles size={16} />
                </span>
                <div>
                  <strong>Trợ lý AI VaultGuard</strong>
                  <small>Phân tích dữ liệu &amp; khuyến nghị xử lý</small>
                </div>
              </div>
              <div className="chat-header-actions">
                <button
                  type="button"
                  className="icon-btn"
                  aria-label="Làm mới hội thoại"
                  title="Làm mới hội thoại"
                  onClick={() => {
                    setMessages([]);
                    setTarget(null);
                  }}
                >
                  <RotateCcw size={15} />
                </button>
                <button
                  type="button"
                  className="icon-btn"
                  aria-label="Đóng trợ lý AI"
                  title="Đóng"
                  onClick={() => setOpen(false)}
                >
                  <X size={16} />
                </button>
              </div>
            </header>

            {target?.label && (
              <div className="chat-context-pill">
                <span>Ngữ cảnh: {target.label}</span>
                <button
                  type="button"
                  aria-label="Bỏ ngữ cảnh"
                  onClick={() => setTarget(null)}
                >
                  <X size={13} />
                </button>
              </div>
            )}

            <div className="chat-messages">
              {messages.length === 0 && (
                <div className="chat-welcome">
                  <p>
                    Xin chào! Tôi có thể thống kê giao dịch, cảnh báo theo loại,
                    xu hướng theo step hoặc phân tích lý do gắn cờ cho từng hồ
                    sơ.
                  </p>
                  <div className="chat-suggestions">
                    {SUGGESTIONS.map((s) => (
                      <button
                        key={s}
                        type="button"
                        className="chat-chip"
                        onClick={() => void ask(s)}
                      >
                        {s}
                      </button>
                    ))}
                  </div>
                </div>
              )}
              {messages.map((m) => (
                <div
                  key={m.id}
                  className={
                    "chat-msg " + m.role + (m.error ? " error" : "")
                  }
                >
                  {m.text}
                </div>
              ))}
              {busy && (
                <div className="chat-msg model loading-msg" role="status">
                  <Loader2 size={14} className="spin" />
                  <span>Đang phân tích dữ liệu…</span>
                </div>
              )}
              <div ref={endRef} />
            </div>

            <form className="chat-form" onSubmit={submit}>
              <input
                type="text"
                maxLength={1000}
                value={input}
                onChange={(e) => setInput(e.target.value)}
                placeholder="Hỏi về giao dịch, cảnh báo hoặc khuyến nghị…"
                aria-label="Câu hỏi cho trợ lý AI"
              />
              <button
                type="submit"
                className="btn primary small"
                disabled={busy || !input.trim()}
                aria-label="Gửi câu hỏi"
              >
                <Send size={15} />
              </button>
            </form>
          </section>
        )}

        <button
          type="button"
          className="chat-fab"
          aria-label={open ? "Thu gọn trợ lý AI" : "Mở trợ lý AI"}
          onClick={() => setOpen(!open)}
        >
          <Bot size={19} />
          <span>Trợ lý AI</span>
        </button>
      </div>
    </ChatContext.Provider>
  );
}
