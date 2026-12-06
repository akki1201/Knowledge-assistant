import { FileText, LogOut, MessageSquare, Plus, Trash2, Users } from "lucide-react";
import { useAuth } from "../context/AuthContext.jsx";

const NAV = [
  { id: "chat", label: "Ask", icon: MessageSquare },
  { id: "documents", label: "Documents", icon: FileText },
  { id: "team", label: "Team", icon: Users, adminOnly: true },
];

export default function Sidebar({ view, onNavigate, chat }) {
  const { user, isAdmin, logout } = useAuth();

  return (
    <aside className="sidebar">
      <div className="sidebar__brand">
        <strong>{user.organization}</strong>
        <span className="muted">Knowledge Assistant</span>
      </div>

      <nav aria-label="Primary">
        {NAV.filter((item) => !item.adminOnly || isAdmin).map(({ id, label, icon: Icon }) => (
          <button key={id} className="nav__item" aria-current={view === id ? "page" : undefined} onClick={() => onNavigate(id)}>
            <Icon size={18} aria-hidden /> {label}
          </button>
        ))}
      </nav>

      {view === "chat" && (
        <div className="history">
          <button className="btn btn--ghost" onClick={chat.startNew}>
            <Plus size={16} aria-hidden /> New question
          </button>
          <ul>
            {chat.conversations.map((conversation) => (
              <li key={conversation.id} className={conversation.id === chat.activeId ? "is-active" : undefined}>
                <button className="history__title" onClick={() => chat.select(conversation.id)}>
                  {conversation.title}
                </button>
                <button className="icon-btn" aria-label={`Delete “${conversation.title}”`} onClick={() => chat.remove(conversation.id)}>
                  <Trash2 size={14} aria-hidden />
                </button>
              </li>
            ))}
          </ul>
        </div>
      )}

      <div className="sidebar__user">
        <span title={user.email}>{user.email}</span>
        <button className="icon-btn" aria-label="Sign out" onClick={logout}>
          <LogOut size={16} aria-hidden />
        </button>
      </div>
    </aside>
  );
}
