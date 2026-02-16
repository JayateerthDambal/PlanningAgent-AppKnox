import type {
  ChatResponse,
  Conversation,
  ConversationListItem,
  Diff,
  Plan,
  SummaryResponse,
} from "./types"

const BASE = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000"

async function request<T>(path: string, options?: RequestInit): Promise<T> {
  const res = await fetch(`${BASE}${path}`, {
    headers: { "Content-Type": "application/json" },
    ...options,
  })
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }))
    throw new Error(err.detail ?? "Request failed")
  }
  return res.json() as Promise<T>
}

export const api = {
  createConversation: (mode = "openai") =>
    request<Conversation>("/v1/conversations", {
      method: "POST",
      body: JSON.stringify({ mode }),
    }),

  listConversations: () =>
    request<ConversationListItem[]>("/v1/conversations"),

  getConversation: (id: string) =>
    request<Conversation>(`/v1/conversations/${id}`),

  sendMessage: (conversationId: string, message: string) =>
    request<ChatResponse>(`/v1/chat/${conversationId}`, {
      method: "POST",
      body: JSON.stringify({ message }),
    }),

  getCurrentPlan: (conversationId: string) =>
    request<Plan>(`/v1/conversations/${conversationId}/plan`),

  getPlanVersions: (conversationId: string) =>
    request<Plan[]>(`/v1/conversations/${conversationId}/plan/versions`),

  getPlanDiff: (conversationId: string, versionA: number, versionB: number) =>
    request<Diff>(
      `/v1/conversations/${conversationId}/plan/diff/${versionA}/${versionB}`
    ),

  getSummary: (conversationId: string) =>
    request<SummaryResponse>(`/v1/conversations/${conversationId}/summary`),
}
