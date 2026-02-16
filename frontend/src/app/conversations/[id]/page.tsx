"use client"

import { useEffect, useState } from "react"
import { useParams, useRouter } from "next/navigation"
import { AnimatePresence, motion } from "framer-motion"
import { useAuth } from "@/lib/auth"
import { useConversation } from "@/lib/hooks/useConversation"
import ChatPanel from "@/components/chat/ChatPanel"
import PlanPanel from "@/components/plan/PlanPanel"
import SummaryModal from "@/components/SummaryModal"
import Toast from "@/components/Toast"
import { Button } from "@/components/ui/button"
import { Separator } from "@/components/ui/separator"
import {
  ArrowLeft,
  Sparkles,
  Layers,
  Loader2,
  ScrollText,
  BrainCircuit,
} from "lucide-react"

export default function ConversationPage() {
  const { id } = useParams<{ id: string }>()
  const router = useRouter()
  const { user } = useAuth()

  const {
    messages,
    plan,
    diff,
    questions,
    loading,
    sending,
    compressed,
    error,
    sendMessage,
    clearDiff,
    clearQuestions,
  } = useConversation(id)

  const [summaryOpen, setSummaryOpen] = useState(false)
  const [toastVisible, setToastVisible] = useState(false)

  // Show compression toast whenever `compressed` flips to true
  useEffect(() => {
    if (compressed) setToastVisible(true)
  }, [compressed])

  useEffect(() => {
    if (!user) router.replace("/login")
  }, [user, router])

  if (!user) return null

  const hasMessages = messages.length > 0

  return (
    <div className="flex h-screen flex-col overflow-hidden bg-background">

      {/* ── Topbar ── */}
      <header className="z-10 shrink-0 border-b border-border bg-background/80 backdrop-blur-sm">
        <div className="flex h-14 items-center gap-2 px-4">

          {/* Back */}
          <Button
            variant="ghost"
            size="icon"
            onClick={() => router.push("/conversations")}
            className="h-8 w-8 shrink-0 text-muted-foreground hover:text-foreground"
          >
            <ArrowLeft className="h-4 w-4" />
          </Button>

          {/* Logo */}
          <div className="flex h-7 w-7 shrink-0 items-center justify-center rounded-lg border border-border bg-card">
            <Sparkles className="h-3.5 w-3.5 text-primary" />
          </div>

          <Separator orientation="vertical" className="mx-1 h-5" />

          {/* Conversation ID */}
          <span className="font-mono text-xs text-muted-foreground">
            #{id?.slice(0, 8)}
          </span>

          {/* Plan version badge */}
          {plan && (
            <motion.div
              initial={{ opacity: 0, scale: 0.85 }}
              animate={{ opacity: 1, scale: 1 }}
              className="ml-1 flex items-center gap-1.5 rounded-full border border-border bg-card px-2.5 py-0.5"
            >
              <Layers className="h-3 w-3 text-primary" />
              <span className="text-xs text-muted-foreground">
                {plan.title.length > 28 ? plan.title.slice(0, 28) + "…" : plan.title}
              </span>
              <span className="text-xs font-medium text-primary">v{plan.version}</span>
            </motion.div>
          )}

          {/* Spacer */}
          <div className="flex-1" />

          {/* Compression indicator — persistent badge once triggered */}
          <AnimatePresence>
            {compressed && !sending && (
              <motion.div
                initial={{ opacity: 0, scale: 0.85 }}
                animate={{ opacity: 1, scale: 1 }}
                exit={{ opacity: 0, scale: 0.85 }}
                className="flex items-center gap-1.5 rounded-full border border-border bg-muted px-2.5 py-0.5"
                title="Conversation history was compressed to stay within context limits"
              >
                <BrainCircuit className="h-3 w-3 text-primary" />
                <span className="text-xs text-muted-foreground">Memory compressed</span>
              </motion.div>
            )}
          </AnimatePresence>

          {/* Summary button — only available once there are messages */}
          <AnimatePresence>
            {hasMessages && (
              <motion.div
                initial={{ opacity: 0, scale: 0.85 }}
                animate={{ opacity: 1, scale: 1 }}
                exit={{ opacity: 0, scale: 0.85 }}
              >
                <Button
                  variant="outline"
                  size="sm"
                  className="h-7 gap-1.5 px-2.5 text-xs"
                  onClick={() => setSummaryOpen(true)}
                  disabled={sending}
                >
                  <ScrollText className="h-3.5 w-3.5" />
                  Summary
                </Button>
              </motion.div>
            )}
          </AnimatePresence>

          {/* Sending indicator */}
          <AnimatePresence>
            {sending && (
              <motion.div
                initial={{ opacity: 0 }}
                animate={{ opacity: 1 }}
                exit={{ opacity: 0 }}
                className="flex items-center gap-1.5 text-xs text-muted-foreground"
              >
                <Loader2 className="h-3.5 w-3.5 animate-spin" />
                Agent is thinking…
              </motion.div>
            )}
          </AnimatePresence>
        </div>
      </header>

      {/* ── Loading overlay ── */}
      {loading && (
        <div className="flex flex-1 items-center justify-center">
          <div className="flex flex-col items-center gap-3">
            <Loader2 className="h-6 w-6 animate-spin text-muted-foreground" />
            <p className="text-sm text-muted-foreground">Loading conversation…</p>
          </div>
        </div>
      )}

      {/* ── Split panels ── */}
      {!loading && (
        <div className="flex flex-1 overflow-hidden">

          {/* Left: Chat */}
          <motion.div
            initial={{ opacity: 0, x: -12 }}
            animate={{ opacity: 1, x: 0 }}
            transition={{ duration: 0.3 }}
            className="flex w-full flex-col overflow-hidden border-r border-border lg:w-[52%]"
          >
            <ChatPanel
              messages={messages}
              plan={plan}
              diff={diff}
              questions={questions}
              sending={sending}
              error={error}
              onSend={sendMessage}
            />
          </motion.div>

          {/* Right: Plan */}
          <motion.div
            initial={{ opacity: 0, x: 12 }}
            animate={{ opacity: 1, x: 0 }}
            transition={{ duration: 0.3, delay: 0.05 }}
            className="hidden flex-1 flex-col overflow-hidden lg:flex"
          >
            <PlanPanel
              conversationId={id}
              plan={plan}
              diff={diff}
              onDiffClear={clearDiff}
            />
          </motion.div>
        </div>
      )}

      {/* ── Summary modal ── */}
      <SummaryModal
        conversationId={id}
        open={summaryOpen}
        onClose={() => setSummaryOpen(false)}
      />

      {/* ── Compression toast ── */}
      <Toast
        message="Memory compressed to stay within context limits"
        visible={toastVisible}
        onDismiss={() => setToastVisible(false)}
      />
    </div>
  )
}
