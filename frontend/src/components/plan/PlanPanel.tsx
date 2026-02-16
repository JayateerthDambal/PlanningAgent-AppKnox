"use client"

import { useEffect, useRef, useState } from "react"
import { AnimatePresence, motion } from "framer-motion"
import type { Diff, Plan, PlanStep } from "@/lib/types"
import { Layers, Plus, Pencil, Trash2, FileText, X } from "lucide-react"
import { Button } from "@/components/ui/button"

interface PlanPanelProps {
  conversationId: string
  plan: Plan | null
  diff: Diff | null
  onDiffClear: () => void
}

// Figure out which "badge" a step gets based on the diff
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

const diffBadge = {
  added: {
    label: "New",
    icon: Plus,
    classes: "bg-emerald-500/10 text-emerald-500 border-emerald-500/20",
    card: "border-emerald-500/30 bg-emerald-500/5",
  },
  modified: {
    label: "Updated",
    icon: Pencil,
    classes: "bg-amber-500/10 text-amber-500 border-amber-500/20",
    card: "border-amber-500/30 bg-amber-500/5",
  },
  removed: {
    label: "Removed",
    icon: Trash2,
    classes: "bg-destructive/10 text-destructive border-destructive/20",
    card: "border-destructive/30 bg-destructive/5 opacity-60",
  },
}

interface StepCardProps {
  step: PlanStep
  index: number
  diffState: "added" | "modified" | "removed" | null
  isNew: boolean // first time this step appeared — triggers flash
}

function StepCard({ step, index, diffState, isNew }: StepCardProps) {
  const badge = diffState ? diffBadge[diffState] : null
  const BadgeIcon = badge?.icon

  return (
    <motion.div
      layout
      initial={isNew ? { opacity: 0, y: 10 } : false}
      animate={{ opacity: 1, y: 0 }}
      exit={{ opacity: 0, height: 0, marginBottom: 0 }}
      transition={{ duration: 0.25, delay: index * 0.04 }}
      className={`rounded-xl border p-4 transition-colors ${
        badge ? badge.card : "border-border bg-card"
      }`}
    >
      <div className="flex items-start gap-3">
        {/* Step number */}
        <span className="mt-0.5 flex h-5 w-5 shrink-0 items-center justify-center rounded-full border border-border bg-background font-mono text-[10px] text-muted-foreground">
          {index + 1}
        </span>

        <div className="flex-1 min-w-0">
          <div className="flex items-center gap-2 flex-wrap">
            <p className="text-sm font-medium text-foreground">{step.title}</p>
            {badge && BadgeIcon && (
              <span
                className={`flex items-center gap-1 rounded-full border px-1.5 py-0.5 text-[10px] font-medium ${badge.classes}`}
              >
                <BadgeIcon className="h-2.5 w-2.5" />
                {badge.label}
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

export default function PlanPanel({
  plan,
  diff,
  onDiffClear,
}: PlanPanelProps) {
  // Track which step IDs we've seen before so we know what's "new" in the DOM
  const seenIds = useRef<Set<string>>(new Set())
  const [newIds, setNewIds] = useState<Set<string>>(new Set())

  useEffect(() => {
    if (!plan) return
    const fresh = plan.steps.filter((s) => !seenIds.current.has(s.id))
    if (fresh.length > 0) {
      setNewIds(new Set(fresh.map((s) => s.id)))
      fresh.forEach((s) => seenIds.current.add(s.id))
      // Clear the "new" flag after animation so re-renders don't re-trigger
      const t = setTimeout(() => setNewIds(new Set()), 600)
      return () => clearTimeout(t)
    }
  }, [plan])

  const hasDiff =
    diff && (diff.added.length + diff.modified.length + diff.removed.length > 0)

  return (
    <div className="flex h-full flex-col overflow-hidden">

      {/* Header */}
      <div className="shrink-0 border-b border-border px-5 py-3">
        <div className="flex items-center gap-2">
          <Layers className="h-4 w-4 text-primary" />
          <span className="text-sm font-medium text-foreground">
            {plan ? plan.title : "Plan"}
          </span>
          {plan && (
            <span className="ml-auto font-mono text-xs text-muted-foreground">
              v{plan.version} · {plan.steps.length} step{plan.steps.length !== 1 ? "s" : ""}
            </span>
          )}
        </div>
      </div>

      {/* Diff banner */}
      <AnimatePresence>
        {hasDiff && (
          <motion.div
            initial={{ opacity: 0, height: 0 }}
            animate={{ opacity: 1, height: "auto" }}
            exit={{ opacity: 0, height: 0 }}
            className="shrink-0 overflow-hidden"
          >
            <div className="flex items-center gap-3 border-b border-border bg-muted/40 px-5 py-2">
              <div className="flex items-center gap-3 text-xs text-muted-foreground flex-1">
                {diff!.added.length > 0 && (
                  <span className="flex items-center gap-1 text-emerald-500">
                    <Plus className="h-3 w-3" />
                    {diff!.added.length} added
                  </span>
                )}
                {diff!.modified.length > 0 && (
                  <span className="flex items-center gap-1 text-amber-500">
                    <Pencil className="h-3 w-3" />
                    {diff!.modified.length} updated
                  </span>
                )}
                {diff!.removed.length > 0 && (
                  <span className="flex items-center gap-1 text-destructive">
                    <Trash2 className="h-3 w-3" />
                    {diff!.removed.length} removed
                  </span>
                )}
              </div>
              <Button
                variant="ghost"
                size="icon"
                className="h-5 w-5 text-muted-foreground"
                onClick={onDiffClear}
              >
                <X className="h-3 w-3" />
              </Button>
            </div>
          </motion.div>
        )}
      </AnimatePresence>

      {/* Steps list */}
      <div className="flex flex-1 flex-col overflow-y-auto px-4 py-5">
        {!plan ? (
          <EmptyPlan />
        ) : (
          <div className="flex flex-col gap-3">
            <AnimatePresence initial={false}>
              {plan.steps.map((step, i) => (
                <StepCard
                  key={step.id}
                  step={step}
                  index={i}
                  diffState={stepDiffState(step, diff)}
                  isNew={newIds.has(step.id)}
                />
              ))}
            </AnimatePresence>
          </div>
        )}
      </div>
    </div>
  )
}
