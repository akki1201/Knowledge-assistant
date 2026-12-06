import { useState } from "react";
import AuthForm from "./components/AuthForm.jsx";
import ChatView from "./components/ChatView.jsx";
import DocumentsView from "./components/DocumentsView.jsx";
import Sidebar from "./components/Sidebar.jsx";
import TeamView from "./components/TeamView.jsx";
import { useAuth } from "./context/AuthContext.jsx";
import { useChat } from "./hooks/useChat.js";

function Workspace() {
  const { isAdmin } = useAuth();
  const [view, setView] = useState("chat");
  const chat = useChat();

  return (
    <div className="shell">
      <Sidebar view={view} onNavigate={setView} chat={chat} />
      <main className="main">
        {view === "chat" && <ChatView chat={chat} />}
        {view === "documents" && <DocumentsView />}
        {view === "team" && isAdmin && <TeamView />}
      </main>
    </div>
  );
}

export default function App() {
  const { user, loading } = useAuth();
  if (loading) return <div className="splash" role="status">Loading…</div>;
  return user ? <Workspace /> : <AuthForm />;
}
