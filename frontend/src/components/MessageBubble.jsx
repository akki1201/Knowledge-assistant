import { memo } from "react";

function Sources({ sources }) {
  if (!sources?.length) return null;
  return (
    <div className="sources" aria-label="Sources">
      {sources.map((source) => (
        <details key={source.index} className="source">
          <summary>
            <span className="source__num">{source.index}</span>
            {source.title}
          </summary>
          <p>{source.snippet}…</p>
        </details>
      ))}
    </div>
  );
}

// Content is rendered as plain text (never as HTML), so model output can't inject markup.
function MessageBubble({ message, pending }) {
  const isUser = message.role === "user";
  return (
    <article className={`message message--${message.role}`}>
      <p className="message__body">
        {message.content || (pending ? <span className="typing" aria-label="Searching documents">●●●</span> : null)}
      </p>
      {!isUser && <Sources sources={message.sources} />}
    </article>
  );
}

export default memo(MessageBubble);
