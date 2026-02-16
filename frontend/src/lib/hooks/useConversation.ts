"use client"

import { useState, useEffect, useCallback } from "react"
import { api } from "@/lib/api"
import type { ChatResponse, Conversation, Diff, Message, Plan } from "@/lib/types"

interface UseConversationReturn {
  // state
  conversation: Conversation | null
  messages: Message[]
  plan: Plan | null
  diff: Diff | null
  questions: string[]
  loading: boolean
  sending: boolean
  compressed: boolean
  error: string
  // actions
  sendMessage: (text: string) => Promise<void>
  clearDiff: () => void
  clearQuestions: () => void
}

export function useConversation(conversationId: string): UseConversationReturn {
  const [conversation, setConversation] = useState<Conversation | null>(null)
  const [messages, setMessages] = useState<Message[]>([])
  const [plan, setPlan] = useState<Plan | null>(null)
  const [diff, setDiff] = useState<Diff | null>(null)
  const [questions, setQuestions] = useState<string[]>([])
  const [loading, setLoading] = useState(true)
  const [sending, setSending] = useState(false)
  const [compressed, setCompressed] = useState(false)
  const [error, setError] = useState("")

  // Load conversation + current plan on mount
  useEffect(() => {
    if (!conversationId) return

    const init = async () => {
      try {
        const [conv, currentPlan] = await Promise.allSettled([
          api.getConversation(conversationId),
          api.getCurrentPlan(conversationId),
        ])

        if (conv.status === "fulfilled") {
          setConversation(conv.value)
          setMessages(conv.value.messages)
        }
        if (currentPlan.status === "fulfilled") {
          setPlan(currentPlan.value)
        }
      } catch {
        setError("Failed to load conversation.")
      } finally {
        setLoading(false)
      }
    }

    init()
  }, [conversationId])

  const sendMessage = useCallback(async (text: string) => {
    if (!text.trim() || sending) return

    // Optimistically append the user message right away
    const optimisticMsg: Message = {
      id: `opt-${Date.now()}`,
      role: "user",
      content: text.trim(),
      timestamp: new Date().toISOString(),
    }
    setMessages((prev) => [...prev, optimisticMsg])
    setSending(true)
    setDiff(null)
    setError("")

    try {
      const res: ChatResponse = await api.sendMessage(conversationId, text.trim())

      const assistantMsg: Message = {
        id: `ast-${Date.now()}`,
        role: "assistant",
        content: res.reply,
        timestamp: new Date().toISOString(),
      }
      setMessages((prev) => [...prev, assistantMsg])

      if (res.plan) setPlan(res.plan)
      if (res.diff) setDiff(res.diff)
      // Replace old questions with the new set (empty = no clarifications needed)
      setQuestions(res.questions)
      if (res.compressed) setCompressed(true)
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : "Failed to send message."
      setError(msg)
      // Roll back the optimistic message so the user can retry
      setMessages((prev) => prev.filter((m) => m.id !== optimisticMsg.id))
    } finally {
      setSending(false)
    }
  }, [conversationId, sending])

  return {
    conversation,
    messages,
    plan,
    diff,
    questions,
    loading,
    sending,
    compressed,
    error,
    sendMessage,
    clearDiff: () => setDiff(null),
    clearQuestions: () => setQuestions([]),
  }
}
