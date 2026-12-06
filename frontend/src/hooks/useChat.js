import { useCallback, useEffect, useRef, useState } from "react";
import { chatApi } from "../api/index.js";

const patchLastMessage = (messages, patch) => {
  const last = messages.at(-1);
  return [...messages.slice(0, -1), { ...last, ...(typeof patch === "function" ? patch(last) : patch) }];
};

export function useChat() {
  const [conversations, setConversations] = useState([]);
  const [activeId, setActiveId] = useState(null);
  const [messages, setMessages] = useState([]);
  const [streaming, setStreaming] = useState(false);
  const [error, setError] = useState("");
  const abortRef = useRef(null);

  const refreshConversations = useCallback(
    () =>
      chatApi
        .conversations()
        .then(setConversations)
        .catch(() => {}),
    [],
  );

  useEffect(() => {
    refreshConversations();
    return () => abortRef.current?.abort();
  }, [refreshConversations]);

  const select = useCallback(async (id) => {
    abortRef.current?.abort();
    setError("");
    setActiveId(id);
    try {
      setMessages((await chatApi.conversation(id)).messages);
    } catch (err) {
      setError(err.message);
    }
  }, []);

  const startNew = useCallback(() => {
    abortRef.current?.abort();
    setActiveId(null);
    setMessages([]);
    setError("");
  }, []);

  const remove = useCallback(
    async (id) => {
      await chatApi.remove(id);
      if (id === activeId) startNew();
      refreshConversations();
    },
    [activeId, startNew, refreshConversations],
  );

  const send = useCallback(
    async (question) => {
      const controller = new AbortController();
      abortRef.current = controller;
      setError("");
      setStreaming(true);
      setMessages((current) => [
        ...current,
        { id: crypto.randomUUID(), role: "user", content: question },
        { id: crypto.randomUUID(), role: "assistant", content: "", sources: [] },
      ]);

      try {
        for await (const event of chatApi.ask({ question, conversation_id: activeId }, controller.signal)) {
          if (event.type === "meta") setActiveId(event.conversation_id);
          else if (event.type === "sources") setMessages((m) => patchLastMessage(m, { sources: event.sources }));
          else if (event.type === "token")
            setMessages((m) => patchLastMessage(m, (last) => ({ content: last.content + event.text })));
          else if (event.type === "error") setError(event.message);
        }
      } catch (err) {
        if (err.name !== "AbortError") setError(err.message);
      } finally {
        setStreaming(false);
        setMessages((current) => (current.at(-1)?.role === "assistant" && !current.at(-1).content ? current.slice(0, -1) : current));
        refreshConversations();
      }
    },
    [activeId, refreshConversations],
  );

  return { conversations, activeId, messages, streaming, error, select, startNew, remove, send };
}
