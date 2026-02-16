"use client"

import { useEffect, useState, useCallback } from "react"
import { useRouter } from "next/navigation"
import { motion, AnimatePresence } from "framer-motion"
import { useAuth } from "@/lib/auth"
import { api } from "@/lib/api"
import type { ConversationListItem } from "@/lib/types"
import { Button } from "@/components/ui/button"
import {
  Sparkles,
  LogOut,
  Plus,
  MessageSquare,
  FileText,
  Clock,
  ArrowRight,
  Loader2,
} from "lucide-react"

function formatRelativeTime(isoString: string): string {
  const diff = Date.now() - new Date(isoString).getTime()
  const minutes = Math.floor(diff / 60_000)
  if (minutes < 1) return "just now"
  if (minutes < 60) return `${minutes}m ago`
  const hours = Math.floor(minutes / 60)
  if (hours < 24) return `${hours}h ago`
  const days = Math.floor(hours / 24)
  return `${days}d ago`
}

function ConversationCardSkeleton() {
  return (
    <div className="rounded-xl border border-border bg-card p-5">
      <div className="flex items-start justify-between">
        <div className="flex-1 space-y-2.5">
          <div className="h-3.5 w-2/5 animate-pulse rounded bg-muted" />
          <div className="h-3 w-1/4 animate-pulse rounded bg-muted" />
        </div>
        <div className="h-7 w-16 animate-pulse rounded-lg bg-muted" />
      </div>
    </div>
  )
}

function EmptyState({ onNew }: { onNew: () => void }) {
  return (
    <motion.div
      initial={{ opacity: 0, y: 8 }}
      animate={{ opacity: 1, y: 0 }}
      className="flex flex-col items-center justify-center rounded-2xl border border-dashed border-border py-28 text-center"
    >
      <div className="mb-4 flex h-14 w-14 items-center justify-center rounded-2xl border border-border bg-card">
        <MessageSquare className="h-6 w-6 text-muted-foreground/50" />
      </div>
      <p className="text-sm font-medium text-foreground">No conversations yet</p>
      <p className="mt-1.5 text-xs text-muted-foreground">
        Start a new one and let the agent help you build a plan.
      </p>
      <Button onClick={onNew} variant="outline" size="sm" className="mt-6 gap-2">
        <Plus className="h-3.5 w-3.5" />
        New conversation
      </Button>
    </motion.div>
  )
}

function ConversationCard({
  item,
  index,
  onClick,
}: {
  item: ConversationListItem
  index: number
  onClick: () => void
}) {
  const shortId = item.conversation_id.slice(0, 8)

  return (
    <motion.button
      initial={{ opacity: 0, y: 12 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ delay: index * 0.05, duration: 0.3 }}
      whileHover={{ scale: 1.01 }}
      whileTap={{ scale: 0.99 }}
      onClick={onClick}
      className="group w-full rounded-xl border border-border bg-card p-5 text-left transition-colors hover:border-primary/30 hover:bg-card/80"
    >
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-3 min-w-0">
          {/* Icon */}
          <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-lg border border-border bg-background">
            {item.current_plan_id ? (
              <FileText className="h-4 w-4 text-primary" />
            ) : (
              <MessageSquare className="h-4 w-4 text-muted-foreground" />
            )}
          </div>

          {/* Text */}
          <div className="min-w-0">
            <p className="text-sm font-medium text-foreground truncate">
              Conversation{" "}
              <span className="font-mono text-muted-foreground">#{shortId}</span>
            </p>
            <div className="mt-0.5 flex items-center gap-2">
              {item.current_plan_id ? (
                <span className="inline-flex items-center gap-1 text-xs text-primary">
                  <FileText className="h-3 w-3" />
                  Plan created
                </span>
              ) : (
                <span className="text-xs text-muted-foreground">No plan yet</span>
              )}
              <span className="text-muted-foreground/40">·</span>
              <span className="inline-flex items-center gap-1 text-xs text-muted-foreground">
                <Clock className="h-3 w-3" />
                {formatRelativeTime(item.updated_at)}
              </span>
            </div>
          </div>
        </div>

        {/* Arrow */}
        <ArrowRight className="h-4 w-4 shrink-0 text-muted-foreground/30 transition-all group-hover:translate-x-0.5 group-hover:text-primary" />
      </div>
    </motion.button>
  )
}

export default function ConversationsPage() {
  const { user, logout } = useAuth()
  const router = useRouter()

  const [conversations, setConversations] = useState<ConversationListItem[]>([])
  const [loading, setLoading] = useState(true)
  const [creating, setCreating] = useState(false)
  const [error, setError] = useState("")

  useEffect(() => {
    if (!user) router.replace("/login")
  }, [user, router])

  const fetchConversations = useCallback(async () => {
    try {
      const data = await api.listConversations()
      setConversations(data)
    } catch {
      setError("Could not load conversations. Is the backend running?")
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    if (user) fetchConversations()
  }, [user, fetchConversations])

  const handleNew = async () => {
    setCreating(true)
    try {
      const conv = await api.createConversation("openai")
      router.push(`/conversations/${conv.conversation_id}`)
    } catch {
      setError("Failed to create conversation.")
      setCreating(false)
    }
  }

  const handleLogout = () => {
    logout()
    router.replace("/login")
  }

  if (!user) return null

  return (
    <div className="min-h-screen bg-background">
      {/* Topbar */}
      <header className="sticky top-0 z-10 border-b border-border bg-background/80 backdrop-blur-sm">
        <div className="mx-auto flex h-14 max-w-3xl items-center justify-between px-6">
          <div className="flex items-center gap-2.5">
            <div className="flex h-7 w-7 items-center justify-center rounded-lg border border-border bg-card">
              <Sparkles className="h-3.5 w-3.5 text-primary" />
            </div>
            <span className="text-sm font-semibold tracking-tight">Planner</span>
          </div>
          <div className="flex items-center gap-3">
            <span className="hidden text-xs text-muted-foreground sm:block">{user.email}</span>
            <Button
              variant="ghost"
              size="icon"
              onClick={handleLogout}
              className="h-8 w-8 text-muted-foreground hover:text-foreground"
            >
              <LogOut className="h-4 w-4" />
            </Button>
          </div>
        </div>
      </header>

      {/* Main */}
      <main className="mx-auto max-w-3xl px-6 py-10">
        <motion.div
          initial={{ opacity: 0, y: 16 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.35 }}
        >
          {/* Header row */}
          <div className="mb-7 flex items-center justify-between">
            <div>
              <h1 className="text-xl font-semibold tracking-tight">Conversations</h1>
              <p className="mt-0.5 text-sm text-muted-foreground">
                Pick up where you left off, or start fresh.
              </p>
            </div>
            <Button onClick={handleNew} disabled={creating} className="gap-2">
              {creating ? (
                <Loader2 className="h-3.5 w-3.5 animate-spin" />
              ) : (
                <Plus className="h-3.5 w-3.5" />
              )}
              New conversation
            </Button>
          </div>

          {/* Error banner */}
          <AnimatePresence>
            {error && (
              <motion.div
                initial={{ opacity: 0, height: 0 }}
                animate={{ opacity: 1, height: "auto" }}
                exit={{ opacity: 0, height: 0 }}
                className="mb-5 rounded-lg border border-destructive/40 bg-destructive/10 px-4 py-3 text-sm text-destructive"
              >
                {error}
              </motion.div>
            )}
          </AnimatePresence>

          {/* List */}
          {loading ? (
            <div className="space-y-3">
              {Array.from({ length: 3 }).map((_, i) => (
                <ConversationCardSkeleton key={i} />
              ))}
            </div>
          ) : conversations.length === 0 ? (
            <EmptyState onNew={handleNew} />
          ) : (
            <div className="space-y-3">
              <AnimatePresence initial={false}>
                {conversations.map((item, i) => (
                  <ConversationCard
                    key={item.conversation_id}
                    item={item}
                    index={i}
                    onClick={() => router.push(`/conversations/${item.conversation_id}`)}
                  />
                ))}
              </AnimatePresence>
            </div>
          )}
        </motion.div>
      </main>
    </div>
  )
}
