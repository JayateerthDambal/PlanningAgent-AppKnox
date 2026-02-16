export interface PlanStep {
  id: string
  title: string
  description: string
  status: "active" | "updated" | "removed"
}

export interface Plan {
  id: string
  version: number
  title: string
  steps: PlanStep[]
  created_at: string
  updated_at: string
}

export interface Diff {
  added: PlanStep[]
  removed: PlanStep[]
  modified: PlanStep[]
}

export interface Message {
  id: string
  role: "user" | "assistant" | "system" | "tool"
  content: string
  timestamp: string
}

export interface ConversationListItem {
  conversation_id: string
  current_plan_id: string | null
  updated_at: string
}

export interface Conversation {
  conversation_id: string
  message_count: number
  compressed_summary: string | null
  current_plan_id: string | null
  messages: Message[]
}

export interface ChatResponse {
  conversation_id: string
  reply: string
  plan: Plan | null
  diff: Diff | null
  questions: string[]
  compressed: boolean
}

export interface SummaryResponse {
  conversation_id: string
  summary: string
}
