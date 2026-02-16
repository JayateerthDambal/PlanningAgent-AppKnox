"use client"

import { useEffect, useRef } from "react"
import { AnimatePresence, motion } from "framer-motion"
import type { Diff, Message, Plan } from "@/lib/types"
import MessageBubble, { TypingBubble } from "./MessageBubble"
import ClarificationCard from "./ClarificationCard"
import ChatInput from "./ChatInput"
import { Sparkles } from "lucide-react"

interface ChatPanelProps {
  messages: Message[]
  plan: Plan | null
  diff: Diff | null
  questions: string[]
  sending: boolean
  error: string
  onSend: (text: string) => Promise<void>
}

function EmptyChat() {
  return (
    <motion.div
      initial={{ opacity: 0, y: 8 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.4 }}
      className="flex flex-1 flex-col items-center justify-center gap-4 px-6 text-center"
    >
      <div className="flex h-14 w-14 items-center justify-center rounded-2xl border border-border bg-card">
        <Sparkles className="h-6 w-6 text-primary" />
      </div>
      <div>
        <p className="text-sm font-medium text-foreground">Start planning</p>
        <p className="mt-1 text-xs text-muted-foreground">
          Tell the agent what you want to build or achieve.<br />
          It will ask questions and create a structured plan.
        </p>
      </div>

      {/* Suggested starters */}
      <div className="mt-2 flex flex-col gap-2 w-full max-w-xs">
        {[
          "I want to build a website",
          "Help me plan a product launch",
          "I need a learning roadmap for React",
        ].map((prompt) => (
          <div
            key={prompt}
            className="rounded-lg border border-border bg-card px-3 py-2 text-xs text-muted-foreground"
          >
            {prompt}
          </div>
        ))}
      </div>
    </motion.div>
  )
}

export default function ChatPanel({
  messages,
  questions,
  sending,
  error,
  onSend,
}: ChatPanelProps) {
  const bottomRef = useRef<HTMLDivElement>(null)
  const scrollRef = useRef<HTMLDivElement>(null)

  // Scroll to bottom whenever messages or sending state changes
  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" })
  }, [messages, sending])

  const hasMessages = messages.length > 0

  // Find the index of the last assistant message to attach clarification card
  const lastAssistantIdx = messages.reduce(
    (last, m, i) => (m.role === "assistant" ? i : last),
    -1
  )

  return (
    <div className="flex h-full flex-col overflow-hidden">

      {/* Message list */}
      <div
        ref={scrollRef}
        className="flex flex-1 flex-col overflow-y-auto px-4 py-6"
      >
        {!hasMessages ? (
          <EmptyChat />
        ) : (
          <div className="flex flex-col gap-4">
            <AnimatePresence initial={false}>
              {messages.map((msg, i) => (
                <div key={msg.id}>
                  <MessageBubble message={msg} index={i} />

                  {/* Clarification card appears right after the last assistant message */}
                  {i === lastAssistantIdx && questions.length > 0 && (
                    <div className="mt-3">
                      <ClarificationCard questions={questions} />
                    </div>
                  )}
                </div>
              ))}
            </AnimatePresence>

            {/* Typing indicator */}
            <AnimatePresence>
              {sending && <TypingBubble />}
            </AnimatePresence>

            {/* Error notice */}
            <AnimatePresence>
              {error && (
                <motion.div
                  initial={{ opacity: 0, y: 6 }}
                  animate={{ opacity: 1, y: 0 }}
                  exit={{ opacity: 0 }}
                  className="ml-9 rounded-lg border border-destructive/30 bg-destructive/10 px-4 py-2.5 text-xs text-destructive"
                >
                  {error} — please try again.
                </motion.div>
              )}
            </AnimatePresence>

            <div ref={bottomRef} />
          </div>
        )}
      </div>

      {/* Pinned input */}
      <ChatInput
        onSend={onSend}
        disabled={sending}
        placeholder={
          hasMessages
            ? "Reply to the agent…"
            : "Describe what you want to plan…"
        }
      />
    </div>
  )
}
