"use client"

import { useEffect, useState } from "react"
import { AnimatePresence, motion } from "framer-motion"
import { X, Sparkles, Loader2, FileText } from "lucide-react"
import { Button } from "@/components/ui/button"
import { api } from "@/lib/api"

interface SummaryModalProps {
  conversationId: string
  open: boolean
  onClose: () => void
}

export default function SummaryModal({ conversationId, open, onClose }: SummaryModalProps) {
  const [summary, setSummary] = useState("")
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState("")

  useEffect(() => {
    if (!open) return
    setSummary("")
    setError("")
    setLoading(true)
    api
      .getSummary(conversationId)
      .then((res) => setSummary(res.summary))
      .catch(() => setError("Could not load summary. Try again."))
      .finally(() => setLoading(false))
  }, [open, conversationId])

  // Close on Escape
  useEffect(() => {
    if (!open) return
    const handler = (e: KeyboardEvent) => { if (e.key === "Escape") onClose() }
    window.addEventListener("keydown", handler)
    return () => window.removeEventListener("keydown", handler)
  }, [open, onClose])

  return (
    <AnimatePresence>
      {open && (
        <>
          {/* Backdrop */}
          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            onClick={onClose}
            className="fixed inset-0 z-40 bg-background/70 backdrop-blur-sm"
          />

          {/* Modal */}
          <motion.div
            initial={{ opacity: 0, y: 24, scale: 0.97 }}
            animate={{ opacity: 1, y: 0, scale: 1 }}
            exit={{ opacity: 0, y: 16, scale: 0.97 }}
            transition={{ type: "spring", stiffness: 340, damping: 30 }}
            className="fixed inset-x-4 bottom-0 top-auto z-50 mx-auto max-w-xl rounded-t-2xl border border-border bg-background shadow-2xl sm:inset-x-auto sm:left-1/2 sm:top-1/2 sm:bottom-auto sm:-translate-x-1/2 sm:-translate-y-1/2 sm:rounded-2xl sm:w-full"
          >
            {/* Header */}
            <div className="flex items-center gap-2 border-b border-border px-5 py-4">
              <div className="flex h-7 w-7 items-center justify-center rounded-lg border border-border bg-card">
                <Sparkles className="h-3.5 w-3.5 text-primary" />
              </div>
              <span className="flex-1 text-sm font-medium">Conversation Summary</span>
              <Button variant="ghost" size="icon" className="h-7 w-7" onClick={onClose}>
                <X className="h-3.5 w-3.5" />
              </Button>
            </div>

            {/* Body */}
            <div className="max-h-[60vh] overflow-y-auto px-5 py-4">
              {loading ? (
                <div className="flex items-center justify-center py-12 gap-3 text-muted-foreground">
                  <Loader2 className="h-4 w-4 animate-spin" />
                  <span className="text-sm">Summarizing…</span>
                </div>
              ) : error ? (
                <div className="flex flex-col items-center gap-2 py-10 text-center">
                  <p className="text-sm text-destructive">{error}</p>
                  <Button size="sm" variant="outline" onClick={() => {
                    setError("")
                    setLoading(true)
                    api.getSummary(conversationId)
                      .then((res) => setSummary(res.summary))
                      .catch(() => setError("Could not load summary. Try again."))
                      .finally(() => setLoading(false))
                  }}>
                    Retry
                  </Button>
                </div>
              ) : summary ? (
                <div className="space-y-3">
                  {/* Render summary lines — blank lines become visual breaks */}
                  {summary.split("\n\n").map((block, i) => (
                    <p key={i} className="text-sm text-foreground/80 leading-relaxed">
                      {block.split("\n").map((line, j, arr) => (
                        <span key={j}>
                          {line}
                          {j < arr.length - 1 && <br />}
                        </span>
                      ))}
                    </p>
                  ))}
                </div>
              ) : (
                <div className="flex flex-col items-center gap-3 py-10 text-muted-foreground">
                  <FileText className="h-6 w-6 opacity-30" />
                  <p className="text-sm">No summary available yet.</p>
                </div>
              )}
            </div>

            {/* Footer */}
            {summary && (
              <div className="border-t border-border px-5 py-3">
                <p className="text-[10px] text-muted-foreground/40 text-center">
                  Generated from the full conversation context
                </p>
              </div>
            )}
          </motion.div>
        </>
      )}
    </AnimatePresence>
  )
}
