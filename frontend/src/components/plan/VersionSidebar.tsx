"use client"

import { useEffect, useState } from "react"
import { AnimatePresence, motion } from "framer-motion"
import type { Diff, Plan } from "@/lib/types"
import { api } from "@/lib/api"
import { X, GitCompare, Loader2, CheckCircle2, ArrowRight } from "lucide-react"
import { Button } from "@/components/ui/button"

interface VersionSidebarProps {
  conversationId: string
  currentVersion: number
  open: boolean
  onClose: () => void
  onPreview: (plan: Plan) => void
  onCompare: (diff: Diff, va: number, vb: number) => void
}

export default function VersionSidebar({
  conversationId,
  currentVersion,
  open,
  onClose,
  onPreview,
  onCompare,
}: VersionSidebarProps) {
  const [versions, setVersions] = useState<Plan[]>([])
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState("")
  const [selected, setSelected] = useState<number[]>([])
  const [comparing, setComparing] = useState(false)

  // Fetch versions whenever sidebar opens
  useEffect(() => {
    if (!open) return
    setSelected([])
    setError("")
    setLoading(true)
    api
      .getPlanVersions(conversationId)
      .then(setVersions)
      .catch(() => setError("Could not load versions."))
      .finally(() => setLoading(false))
  }, [open, conversationId])

  const toggleSelect = (version: number) => {
    setSelected((prev) => {
      if (prev.includes(version)) return prev.filter((v) => v !== version)
      // Max 2 selections for comparison
      if (prev.length === 2) return [prev[1], version]
      return [...prev, version]
    })
  }

  const handlePreview = (plan: Plan) => {
    setSelected([plan.version])
    onPreview(plan)
  }

  const handleCompare = async () => {
    if (selected.length !== 2) return
    const [va, vb] = selected.slice().sort((a, b) => a - b)
    setComparing(true)
    try {
      const diff = await api.getPlanDiff(conversationId, va, vb)
      onCompare(diff, va, vb)
    } catch {
      setError("Could not fetch diff.")
    } finally {
      setComparing(false)
    }
  }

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
            className="absolute inset-0 z-10 bg-background/60 backdrop-blur-sm"
          />

          {/* Drawer */}
          <motion.div
            initial={{ x: "100%" }}
            animate={{ x: 0 }}
            exit={{ x: "100%" }}
            transition={{ type: "spring", stiffness: 320, damping: 32 }}
            className="absolute right-0 top-0 z-20 flex h-full w-72 flex-col border-l border-border bg-background shadow-xl"
          >
            {/* Header */}
            <div className="flex items-center gap-2 border-b border-border px-4 py-3">
              <GitCompare className="h-4 w-4 text-primary" />
              <span className="flex-1 text-sm font-medium">Version History</span>
              <Button variant="ghost" size="icon" className="h-7 w-7" onClick={onClose}>
                <X className="h-3.5 w-3.5" />
              </Button>
            </div>

            {/* Compare bar — appears when 2 selected */}
            <AnimatePresence>
              {selected.length === 2 && (
                <motion.div
                  initial={{ height: 0, opacity: 0 }}
                  animate={{ height: "auto", opacity: 1 }}
                  exit={{ height: 0, opacity: 0 }}
                  className="overflow-hidden border-b border-border bg-primary/5"
                >
                  <div className="flex items-center gap-2 px-4 py-2">
                    <span className="text-xs text-muted-foreground flex-1">
                      v{Math.min(...selected)}
                      <ArrowRight className="inline mx-1 h-3 w-3" />
                      v{Math.max(...selected)}
                    </span>
                    <Button
                      size="sm"
                      className="h-6 px-2 text-xs"
                      onClick={handleCompare}
                      disabled={comparing}
                    >
                      {comparing ? (
                        <Loader2 className="h-3 w-3 animate-spin" />
                      ) : (
                        "Compare"
                      )}
                    </Button>
                  </div>
                </motion.div>
              )}
            </AnimatePresence>

            {/* Body */}
            <div className="flex-1 overflow-y-auto px-3 py-3">
              {loading ? (
                <div className="flex items-center justify-center py-12">
                  <Loader2 className="h-5 w-5 animate-spin text-muted-foreground" />
                </div>
              ) : error ? (
                <p className="py-6 text-center text-xs text-destructive">{error}</p>
              ) : versions.length === 0 ? (
                <p className="py-6 text-center text-xs text-muted-foreground">No versions yet.</p>
              ) : (
                <div className="flex flex-col gap-2">
                  {[...versions].reverse().map((v) => {
                    const isSelected = selected.includes(v.version)
                    const isCurrent = v.version === currentVersion
                    return (
                      <motion.button
                        key={v.version}
                        layout
                        onClick={() => handlePreview(v)}
                        onDoubleClick={() => toggleSelect(v.version)}
                        className={`w-full rounded-lg border p-3 text-left transition-colors ${
                          isSelected
                            ? "border-primary/40 bg-primary/10"
                            : "border-border bg-card hover:border-primary/20 hover:bg-primary/5"
                        }`}
                      >
                        <div className="flex items-center gap-2">
                          <span className="font-mono text-xs font-semibold text-primary">
                            v{v.version}
                          </span>
                          {isCurrent && (
                            <span className="rounded-full bg-primary/10 px-1.5 py-0.5 text-[10px] text-primary">
                              current
                            </span>
                          )}
                          {isSelected && (
                            <CheckCircle2 className="ml-auto h-3.5 w-3.5 text-primary" />
                          )}
                        </div>
                        <p className="mt-1 truncate text-xs text-foreground/80">{v.title}</p>
                        <p className="mt-0.5 text-[10px] text-muted-foreground">
                          {v.steps.length} step{v.steps.length !== 1 ? "s" : ""}
                          {" · "}
                          {new Date(v.updated_at).toLocaleDateString([], {
                            month: "short",
                            day: "numeric",
                            hour: "2-digit",
                            minute: "2-digit",
                          })}
                        </p>
                      </motion.button>
                    )
                  })}
                </div>
              )}
            </div>

            <p className="shrink-0 border-t border-border px-4 py-2 text-center text-[10px] text-muted-foreground/40">
              Click to preview · Double-click to select for comparison
            </p>
          </motion.div>
        </>
      )}
    </AnimatePresence>
  )
}
