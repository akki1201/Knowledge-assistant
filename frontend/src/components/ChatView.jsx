import { SendHorizonal } from "lucide-react";
import { useEffect, useRef, useState } from "react";
import MessageBubble from "./MessageBubble.jsx";

const MAX_QUESTION = 2000;

export default function ChatView({ chat }) {
  const { messages, streaming, error, send } = chat;
  const [draft, setDraft] = useState("");
  const endRef = useRef(null);

  useEffect(() => {
    endRef.current?.scrollIntoView({ behavior: "smooth", block: "end" });
  }, [messages]);

  const submit = () => {
    const question = draft.trim();
    if (!question || streaming) return;
    setDraft("");
    send(question);
  };

  return (
    <section className="chat">
      <div className="chat__scroll">
        {messages.length === 0 ? (
          <div className="empty">
            <h2>What do you need to find?</h2>
            <p className="muted">Ask a question in plain language. If your documents don’t cover it, the assistant says so instead of guessing.</p>
          </div>
        ) : (
          <div className="chat__thread" aria-live="polite">
            {messages.map((message, index) => (
              <MessageBubble key={message.id} message={message} pending={streaming && index === messages.length - 1} />
            ))}
          </div>
        )}
        <div ref={endRef} />
      </div>

      {error && <p role="alert" className="error chat__error">{error}</p>}

      <form
        className="composer"
        onSubmit={(event) => {
          event.preventDefault();
          submit();
        }}
      >
        <textarea
          value={draft}
          onChange={(event) => setDraft(event.target.value)}
          onKeyDown={(event) => {
            if (event.key === "Enter" && !event.shiftKey) {
              event.preventDefault();
              submit();
            }
          }}
          placeholder="Ask about a policy, a contract, a process…"
          aria-label="Your question"
          maxLength={MAX_QUESTION}
          rows={1}
        />
        <button className="btn btn--primary" disabled={streaming || !draft.trim()} aria-label="Send question">
          <SendHorizonal size={18} aria-hidden />
        </button>
      </form>
    </section>
  );
}
