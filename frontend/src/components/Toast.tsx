"use client"

import { useEffect } from "react"
import { AnimatePresence, motion } from "framer-motion"
import { BrainCircuit, X } from "lucide-react"

interface ToastProps {
  message: string
  visible: boolean
  onDismiss: () => void
  /** Auto-dismiss after this many ms. Default 5000. */
  duration?: number
}

export default function Toast({ message, visible, onDismiss, duration = 5000 }: ToastProps) {
  useEffect(() => {
    if (!visible) return
    const t = setTimeout(onDismiss, duration)
    return () => clearTimeout(t)
  }, [visible, duration, onDismiss])

  return (
    <AnimatePresence>
      {visible && (
        <motion.div
          initial={{ opacity: 0, y: 16, scale: 0.95 }}
          animate={{ opacity: 1, y: 0, scale: 1 }}
          exit={{ opacity: 0, y: 8, scale: 0.95 }}
          transition={{ type: "spring", stiffness: 380, damping: 30 }}
          className="fixed bottom-6 left-1/2 z-50 flex -translate-x-1/2 items-center gap-3 rounded-xl border border-border bg-card px-4 py-3 shadow-lg"
        >
          <BrainCircuit className="h-4 w-4 shrink-0 text-primary" />
          <span className="text-sm text-foreground">{message}</span>
          <button
            onClick={onDismiss}
            className="ml-1 text-muted-foreground/60 hover:text-muted-foreground transition-colors"
          >
            <X className="h-3.5 w-3.5" />
          </button>
        </motion.div>
      )}
    </AnimatePresence>
  )
}
