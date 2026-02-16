"use client"

import { motion } from "framer-motion"
import { HelpCircle, CornerDownLeft } from "lucide-react"

interface ClarificationCardProps {
  questions: string[]
  onSelect: (question: string) => void
}

export default function ClarificationCard({ questions, onSelect }: ClarificationCardProps) {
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

      <ul className="space-y-2">
        {questions.map((q, i) => (
          <motion.li
            key={i}
            initial={{ opacity: 0, x: -6 }}
            animate={{ opacity: 1, x: 0 }}
            transition={{ duration: 0.2, delay: i * 0.06 }}
          >
            <button
              onClick={() => onSelect(q)}
              className="group flex w-full items-start gap-2 rounded-lg border border-transparent px-2 py-1.5 text-left transition-colors hover:border-primary/20 hover:bg-primary/10"
            >
              <span className="mt-0.5 shrink-0 font-mono text-xs text-primary/60">{i + 1}.</span>
              <span className="flex-1 text-sm text-foreground/80 group-hover:text-foreground">
                {q}
              </span>
              <CornerDownLeft className="mt-0.5 h-3 w-3 shrink-0 text-primary/0 transition-colors group-hover:text-primary/40" />
            </button>
          </motion.li>
        ))}
      </ul>

      <p className="mt-3 text-xs text-muted-foreground">
        Click a question to prefill it, or answer freely in your next message.
      </p>
    </motion.div>
  )
}
