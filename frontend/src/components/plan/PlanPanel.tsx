"use client"

import { useEffect, useRef, useState } from "react"
import { AnimatePresence, motion } from "framer-motion"
import type { Diff, Plan, PlanStep } from "@/lib/types"
import {
  Layers, Plus, Pencil, Trash2, FileText, X, History, ArrowRight,
} from "lucide-react"
import { Button } from "@/components/ui/button"
import VersionSidebar from "./VersionSidebar"

interface PlanPanelProps {
  conversationId: string
  plan: Plan | null
  diff: Diff | null
  onDiffClear: () => void
}

// ── diff helpers ─────────────────────────────────────────────────────────────

function stepDiffState(
  step: PlanStep,
  diff: Diff | null
): "added" | "modified" | "removed" | null {
  if (!diff) return null
  if (diff.added.some((s) => s.id === step.id)) return "added"
  if (diff.modified.some((s) => s.id === step.id)) return "modified"
  if (diff.removed.some((s) => s.id === step.id)) return "removed"
  return null
}

const DIFF_STYLE = {
  added: {
    label: "New",
    icon: Plus,
    badge: "bg-emerald-500/10 text-emerald-500 border-emerald-500/20",
    card: "border-emerald-500/30 bg-emerald-500/5",
    flash: "border-emerald-500/60 bg-emerald-500/15",
  },
  modified: {
    label: "Updated",
    icon: Pencil,
    badge: "bg-amber-500/10 text-amber-500 border-amber-500/20",
    card: "border-amber-500/30 bg-amber-500/5",
    flash: "border-amber-500/60 bg-amber-500/20",
  },
  removed: {
    label: "Removed",
    icon: Trash2,
    badge: "bg-destructive/10 text-destructive border-destructive/20",
    card: "border-destructive/30 bg-destructive/5 opacity-60",
    flash: "border-destructive/60 bg-destructive/15 opacity-60",
  },
} as const

// ── StepCard ──────────────────────────────────────────────────────────────────

interface StepCardProps {
  step: PlanStep
  index: number
  diffState: "added" | "modified" | "removed" | null
  isNew: boolean
  isFlashing: boolean
}

function StepCard({ step, index, diffState, isNew, isFlashing }: StepCardProps) {
  const style = diffState ? DIFF_STYLE[diffState] : null
  const BadgeIcon = style?.icon

  // Settle from flash → normal card color after 3s
  const cardClass = style
    ? isFlashing
      ? style.flash
      : style.card
    : "border-border bg-card"

  return (
    <motion.div
      layout
      initial={isNew ? { opacity: 0, y: 10 } : false}
      animate={{ opacity: diffState === "removed" ? 0.6 : 1, y: 0 }}
      exit={{ opacity: 0, height: 0, marginBottom: 0 }}
      transition={{ duration: 0.25, delay: index * 0.04 }}
      className={`rounded-xl border p-4 transition-all duration-700 ${cardClass}`}
    >
      <div className="flex items-start gap-3">
        <span className="mt-0.5 flex h-5 w-5 shrink-0 items-center justify-center rounded-full border border-border bg-background font-mono text-[10px] text-muted-foreground">
          {index + 1}
        </span>

        <div className="flex-1 min-w-0">
          <div className="flex items-center gap-2 flex-wrap">
            <p className="text-sm font-medium text-foreground">{step.title}</p>
            {style && BadgeIcon && (
              <span
                className={`flex items-center gap-1 rounded-full border px-1.5 py-0.5 text-[10px] font-medium ${style.badge}`}
              >
                <BadgeIcon className="h-2.5 w-2.5" />
                {style.label}
              </span>
            )}
          </div>
          {step.description && (
            <p className="mt-1 text-xs text-muted-foreground leading-relaxed">
              {step.description}
            </p>
          )}
        </div>
      </div>
    </motion.div>
  )
}

// ── EmptyPlan ─────────────────────────────────────────────────────────────────

function EmptyPlan() {
  return (
    <motion.div
      initial={{ opacity: 0, y: 8 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.4 }}
      className="flex flex-1 flex-col items-center justify-center gap-4 px-6 text-center"
    >
      <div className="flex h-14 w-14 items-center justify-center rounded-2xl border border-border bg-card">
        <FileText className="h-6 w-6 text-muted-foreground/40" />
      </div>
      <div>
        <p className="text-sm font-medium text-foreground">No plan yet</p>
        <p className="mt-1 text-xs text-muted-foreground">
          Once the agent understands your goal,<br />
          a structured plan will appear here.
        </p>
      </div>
    </motion.div>
  )
}

// ── PlanPanel ─────────────────────────────────────────────────────────────────

export default function PlanPanel({
  conversationId,
  plan,
  diff,
  onDiffClear,
}: PlanPanelProps) {
  const seenIds = useRef<Set<string>>(new Set())
  const [newIds, setNewIds] = useState<Set<string>>(new Set())
  const [flashIds, setFlashIds] = useState<Set<string>>(new Set())
  const prevVersionRef = useRef<number | null>(null)
  const [versionTransition, setVersionTransition] = useState<{ from: number; to: number } | null>(null)
  const [sidebarOpen, setSidebarOpen] = useState(false)
  const [previewPlan, setPreviewPlan] = useState<Plan | null>(null)
  const [compareDiff, setCompareDiff] = useState<{ diff: Diff; va: number; vb: number } | null>(null)

  // Track new step IDs for entrance animation
  useEffect(() => {
    if (!plan) return
    const fresh = plan.steps.filter((s) => !seenIds.current.has(s.id))
    if (fresh.length > 0) {
      setNewIds(new Set(fresh.map((s) => s.id)))
      fresh.forEach((s) => seenIds.current.add(s.id))
      const t = setTimeout(() => setNewIds(new Set()), 600)
      return () => clearTimeout(t)
    }
  }, [plan])

  // When a diff arrives, flash the affected step IDs for 3s then settle
  useEffect(() => {
    if (!diff) return
    const affected = [
      ...diff.added.map((s) => s.id),
      ...diff.modified.map((s) => s.id),
      ...diff.removed.map((s) => s.id),
    ]
    if (affected.length === 0) return
    setFlashIds(new Set(affected))
    const t = setTimeout(() => setFlashIds(new Set()), 3000)
    return () => clearTimeout(t)
  }, [diff])

  // Track version transitions for DiffBanner ("v3 → v4")
  useEffect(() => {
    if (!plan) return
    if (prevVersionRef.current !== null && prevVersionRef.current !== plan.version) {
      setVersionTransition({ from: prevVersionRef.current, to: plan.version })
    }
    prevVersionRef.current = plan.version
  }, [plan?.version])

  const hasDiff = diff && (diff.added.length + diff.modified.length + diff.removed.length > 0)

  // What to actually render: compare preview > live plan
  const displayPlan = previewPlan ?? plan
  const displayDiff = compareDiff?.diff ?? (previewPlan ? null : diff)

  const handleDiffClear = () => {
    setVersionTransition(null)
    setCompareDiff(null)
    onDiffClear()
  }

  return (
    <div className="relative flex h-full flex-col overflow-hidden">

      {/* Header */}
      <div className="shrink-0 border-b border-border px-5 py-3">
        <div className="flex items-center gap-2">
          <Layers className="h-4 w-4 text-primary" />
          <span className="text-sm font-medium text-foreground truncate">
            {displayPlan ? displayPlan.title : "Plan"}
          </span>
          {previewPlan && (
            <span className="shrink-0 rounded-full bg-amber-500/10 px-2 py-0.5 text-[10px] text-amber-500">
              preview v{previewPlan.version}
            </span>
          )}
          {displayPlan && !previewPlan && (
            <span className="ml-auto shrink-0 font-mono text-xs text-muted-foreground">
              v{displayPlan.version} · {displayPlan.steps.length} step{displayPlan.steps.length !== 1 ? "s" : ""}
            </span>
          )}

          {/* History button */}
          {plan && (
            <Button
              variant="ghost"
              size="icon"
              className={`ml-auto h-7 w-7 shrink-0 text-muted-foreground hover:text-foreground ${previewPlan ? "" : ""}`}
              onClick={() => {
                setPreviewPlan(null)
                setCompareDiff(null)
                setSidebarOpen((v) => !v)
              }}
              title="Version history"
            >
              <History className="h-3.5 w-3.5" />
            </Button>
          )}
        </div>
      </div>

      {/* Diff / compare banner */}
      <AnimatePresence>
        {(hasDiff || compareDiff) && (
          <motion.div
            initial={{ opacity: 0, height: 0 }}
            animate={{ opacity: 1, height: "auto" }}
            exit={{ opacity: 0, height: 0 }}
            className="shrink-0 overflow-hidden"
          >
            <div className="flex items-center gap-3 border-b border-border bg-muted/40 px-5 py-2">
              <div className="flex items-center gap-3 text-xs flex-1 flex-wrap">
                {/* Version transition label */}
                {(versionTransition || compareDiff) && (
                  <span className="flex items-center gap-1 font-mono text-muted-foreground">
                    v{compareDiff?.va ?? versionTransition?.from}
                    <ArrowRight className="h-3 w-3" />
                    v{compareDiff?.vb ?? versionTransition?.to}
                  </span>
                )}

                {displayDiff && displayDiff.added.length > 0 && (
                  <span className="flex items-center gap-1 text-emerald-500">
                    <Plus className="h-3 w-3" />
                    {displayDiff.added.length} added
                  </span>
                )}
                {displayDiff && displayDiff.modified.length > 0 && (
                  <span className="flex items-center gap-1 text-amber-500">
                    <Pencil className="h-3 w-3" />
                    {displayDiff.modified.length} updated
                  </span>
                )}
                {displayDiff && displayDiff.removed.length > 0 && (
                  <span className="flex items-center gap-1 text-destructive">
                    <Trash2 className="h-3 w-3" />
                    {displayDiff.removed.length} removed
                  </span>
                )}
              </div>

              <Button
                variant="ghost"
                size="icon"
                className="h-5 w-5 shrink-0 text-muted-foreground"
                onClick={handleDiffClear}
              >
                <X className="h-3 w-3" />
              </Button>
            </div>
          </motion.div>
        )}
      </AnimatePresence>

      {/* Preview mode notice */}
      <AnimatePresence>
        {previewPlan && (
          <motion.div
            initial={{ opacity: 0, height: 0 }}
            animate={{ opacity: 1, height: "auto" }}
            exit={{ opacity: 0, height: 0 }}
            className="shrink-0 overflow-hidden"
          >
            <div className="flex items-center justify-between border-b border-border bg-amber-500/5 px-5 py-1.5">
              <span className="text-xs text-amber-500">
                Viewing v{previewPlan.version} — not the live plan
              </span>
              <button
                onClick={() => { setPreviewPlan(null); setCompareDiff(null) }}
                className="text-[10px] text-amber-500 underline underline-offset-2"
              >
                Back to current
              </button>
            </div>
          </motion.div>
        )}
      </AnimatePresence>

      {/* Steps list */}
      <div className="flex flex-1 flex-col overflow-y-auto px-4 py-5">
        {!displayPlan ? (
          <EmptyPlan />
        ) : (
          <motion.div
            key={displayPlan.id}
            initial={{ opacity: 0, x: 12 }}
            animate={{ opacity: 1, x: 0 }}
            transition={{ duration: 0.3 }}
            className="flex flex-col gap-3"
          >
            <AnimatePresence initial={false}>
              {displayPlan.steps.map((step, i) => (
                <StepCard
                  key={step.id}
                  step={step}
                  index={i}
                  diffState={stepDiffState(step, displayDiff)}
                  isNew={newIds.has(step.id)}
                  isFlashing={flashIds.has(step.id)}
                />
              ))}
            </AnimatePresence>
          </motion.div>
        )}
      </div>

      {/* Version history sidebar (rendered inside the panel so it's contained) */}
      {plan && (
        <VersionSidebar
          conversationId={conversationId}
          currentVersion={plan.version}
          open={sidebarOpen}
          onClose={() => setSidebarOpen(false)}
          onPreview={(v) => {
            setPreviewPlan(v)
            setCompareDiff(null)
            setSidebarOpen(false)
          }}
          onCompare={(diff, va, vb) => {
            setCompareDiff({ diff, va, vb })
            setPreviewPlan(null)
            setSidebarOpen(false)
          }}
        />
      )}
    </div>
  )
}
