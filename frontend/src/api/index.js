import { apiFetch, apiJson } from "./client.js";

export const authApi = {
  login: (credentials) => apiJson("/auth/login/", { method: "POST", body: credentials }),
  register: (details) => apiJson("/auth/register/", { method: "POST", body: details }),
  logout: () => apiJson("/auth/logout/", { method: "POST" }),
  me: () => apiJson("/auth/me/"),
};

export const teamApi = {
  members: () => apiJson("/auth/members/"),
  addMember: (credentials) => apiJson("/auth/members/", { method: "POST", body: credentials }),
  usage: () => apiJson("/chat/usage/"),
};

export const documentsApi = {
  list: () => apiJson("/documents/"),
  upload: ({ file, title, accessLevel }) => {
    const form = new FormData();
    form.append("file", file);
    if (title) form.append("title", title);
    form.append("access_level", accessLevel);
    return apiJson("/documents/", { method: "POST", body: form });
  },
  remove: (id) => apiJson(`/documents/${id}/`, { method: "DELETE" }),
  retry: (id) => apiJson(`/documents/${id}/retry/`, { method: "POST" }),
};

export const chatApi = {
  conversations: () => apiJson("/chat/conversations/"),
  conversation: (id) => apiJson(`/chat/conversations/${id}/`),
  remove: (id) => apiJson(`/chat/conversations/${id}/`, { method: "DELETE" }),

  // Server-sent events over fetch (so the Authorization header can be sent).
  async *ask(payload, signal) {
    const response = await apiFetch("/chat/ask/", { method: "POST", body: payload, signal });
    const reader = response.body.getReader();
    const decoder = new TextDecoder();
    let buffer = "";
    for (;;) {
      const { done, value } = await reader.read();
      if (done) break;
      buffer += decoder.decode(value, { stream: true });
      const frames = buffer.split("\n\n");
      buffer = frames.pop();
      for (const frame of frames) {
        if (frame.startsWith("data: ")) yield JSON.parse(frame.slice(6));
      }
    }
  },
};
