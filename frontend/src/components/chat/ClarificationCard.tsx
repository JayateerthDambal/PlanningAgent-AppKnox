"use client"

import { motion } from "framer-motion"
import { HelpCircle } from "lucide-react"

interface ClarificationCardProps {
  questions: string[]
}

export default function ClarificationCard({ questions }: ClarificationCardProps) {
  if (questions.length === 0) return null

  return (
    <motion.div
      initial={{ opacity: 0, y: 8 }}
      animate={{ opacity: 1, y: 0 }}
      exit={{ opacity: 0, height: 0 }}
      transition={{ duration: 0.25 }}
      className="ml-9 rounded-xl border border-primary/20 bg-primary/5 p-4"
    >
      <div className="mb-2.5 flex items-center gap-2">
        <HelpCircle className="h-3.5 w-3.5 text-primary" />
        <span className="text-xs font-medium text-primary">
          To help me build a better plan, could you clarify:
        </span>
      </div>
      <ul className="space-y-1.5">
        {questions.map((q, i) => (
          <li key={i} className="flex items-start gap-2 text-sm text-foreground/80">
            <span className="mt-0.5 shrink-0 text-xs font-mono text-primary/60">{i + 1}.</span>
            {q}
          </li>
        ))}
      </ul>
      <p className="mt-3 text-xs text-muted-foreground">
        Answer any or all of these in your next message.
      </p>
    </motion.div>
  )
}
