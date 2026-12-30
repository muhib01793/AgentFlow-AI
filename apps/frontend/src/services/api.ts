import { useAuthStore } from "@/store/authStore";
import type {
  AgentItem,
  AnalyticsOverview,
  Conversation,
  DocumentItem,
  MemoryItem,
  ReportItem,
  TaskItem,
  TokenResponse,
  User,
  UserSettings,
  WorkflowItem,
} from "@/types";

const API_BASE = import.meta.env.VITE_API_BASE_URL || "/api";

async function request<T>(path: string, options: RequestInit = {}, retry = true): Promise<T> {
  const { accessToken, refreshToken, setTokens, logout } = useAuthStore.getState();
  const headers = new Headers(options.headers || {});
  if (!(options.body instanceof FormData) && !headers.has("Content-Type")) {
    headers.set("Content-Type", "application/json");
  }
  if (accessToken) {
    headers.set("Authorization", `Bearer ${accessToken}`);
  }

  const res = await fetch(`${API_BASE}${path}`, { ...options, headers });

  if (res.status === 401 && retry && refreshToken) {
    const refreshRes = await fetch(`${API_BASE}/auth/refresh`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ refresh_token: refreshToken }),
    });
    if (refreshRes.ok) {
      const data: TokenResponse = await refreshRes.json();
      setTokens(data.access_token, data.refresh_token);
      return request<T>(path, options, false);
    } else {
      logout();
    }
  }

  if (!res.ok) {
    const errBody = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(errBody.detail || `Request failed (${res.status})`);
  }

  return res.json();
}

export const authApi = {
  register: (payload: { email: string; full_name: string; password: string }) =>
    request<TokenResponse>("/auth/register", { method: "POST", body: JSON.stringify(payload) }),
  login: (payload: { email: string; password: string }) =>
    request<TokenResponse>("/auth/login", { method: "POST", body: JSON.stringify(payload) }),
  logout: (refresh_token?: string | null) =>
    request<{ message: string }>("/auth/logout", {
      method: "POST",
      body: JSON.stringify({ refresh_token }),
    }),
  me: () => request<User>("/auth/me"),
  updateProfile: (payload: { full_name: string }) =>
    request<User>("/auth/me", { method: "PATCH", body: JSON.stringify(payload) }),
  getSettings: () => request<UserSettings>("/auth/settings"),
  updateSettings: (payload: Partial<UserSettings>) =>
    request<UserSettings>("/auth/settings", { method: "PATCH", body: JSON.stringify(payload) }),
};

export const chatApi = {
  send: (payload: {
    message: string;
    conversation_id?: string;
    use_web_search?: boolean;
    use_rag?: boolean;
    stream?: boolean;
  }) => request<{ conversation_id: string; message: any }>("/chat", { method: "POST", body: JSON.stringify(payload) }),
  listConversations: () => request<Conversation[]>("/conversations"),
  getConversation: (id: string) => request<Conversation>(`/conversations/${id}`),
  renameConversation: (id: string, title: string) =>
    request<Conversation>(`/conversations/${id}`, { method: "PATCH", body: JSON.stringify({ title }) }),
  deleteConversation: (id: string) =>
    request<{ message: string }>(`/conversations/${id}`, { method: "DELETE" }),
};

export const tasksApi = {
  create: (payload: { title?: string; goal: string; requires_approval?: boolean }) =>
    request<TaskItem>("/tasks", { method: "POST", body: JSON.stringify(payload) }),
  list: () => request<TaskItem[]>("/tasks"),
  get: (id: string) => request<TaskItem>(`/tasks/${id}`),
  approve: (id: string, approved: boolean) =>
    request<TaskItem>(`/tasks/${id}/approve`, { method: "POST", body: JSON.stringify({ approved }) }),
  cancel: (id: string) => request<TaskItem>(`/tasks/${id}/cancel`, { method: "POST" }),
};

export const agentsApi = {
  list: () => request<AgentItem[]>("/agents"),
  executions: () => request<Array<Record<string, unknown>>>("/agents/executions"),
};

export const workflowsApi = {
  list: () => request<WorkflowItem[]>("/workflows"),
  create: (payload: { name: string; description: string; graph_definition: Record<string, unknown> }) =>
    request<WorkflowItem>("/workflows", { method: "POST", body: JSON.stringify(payload) }),
  runs: (id: string) => request<Array<Record<string, unknown>>>(`/workflows/${id}/runs`),
};

export const documentsApi = {
  upload: (file: File) => {
    const fd = new FormData();
    fd.append("file", file);
    return request<DocumentItem>("/documents/upload", { method: "POST", body: fd });
  },
  list: () => request<DocumentItem[]>("/documents"),
  query: (payload: { query: string; document_id?: string; top_k?: number }) =>
    request<{ query: string; results: Array<Record<string, unknown>> }>("/documents/query", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  delete: (id: string) => request<{ message: string }>(`/documents/${id}`, { method: "DELETE" }),
};

export const memoryApi = {
  list: (search?: string) =>
    request<MemoryItem[]>(`/memory${search ? `?search=${encodeURIComponent(search)}` : ""}`),
  create: (payload: { content: string; category: string; importance?: number }) =>
    request<MemoryItem>("/memory", { method: "POST", body: JSON.stringify(payload) }),
  update: (id: string, payload: Partial<{ content: string; category: string; importance: number }>) =>
    request<MemoryItem>(`/memory/${id}`, { method: "PATCH", body: JSON.stringify(payload) }),
  delete: (id: string) => request<{ message: string }>(`/memory/${id}`, { method: "DELETE" }),
};

export const reportsApi = {
  list: () => request<ReportItem[]>("/reports"),
  get: (id: string) => request<ReportItem>(`/reports/${id}`),
  downloadUrl: (id: string) => `${API_BASE}/reports/${id}/download`,
};

export const analyticsApi = {
  overview: () => request<AnalyticsOverview>("/analytics/overview"),
  agents: () =>
    request<{ agent_usage: Array<{ name: string; count: number }>; tool_usage: Array<{ name: string; count: number }> }>(
      "/analytics/agents"
    ),
  tasks: () => request<{ by_status: Array<{ status: string; count: number }> }>("/analytics/tasks"),
};
