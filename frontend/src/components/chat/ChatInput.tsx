"use client"

import { useState, useRef, useEffect, KeyboardEvent } from "react"
import { motion } from "framer-motion"
import { Button } from "@/components/ui/button"
import { ArrowUp, Loader2 } from "lucide-react"

interface ChatInputProps {
  onSend: (text: string) => Promise<void>
  disabled: boolean
  placeholder?: string
  inject?: string // when set, replaces the textarea value and focuses it
  onInjectConsumed?: () => void
}

export default function ChatInput({
  onSend,
  disabled,
  placeholder = "Message the agent…",
  inject,
  onInjectConsumed,
}: ChatInputProps) {
  const [value, setValue] = useState("")
  const textareaRef = useRef<HTMLTextAreaElement>(null)

  // Auto-resize textarea up to ~6 lines
  useEffect(() => {
    const el = textareaRef.current
    if (!el) return
    el.style.height = "auto"
    el.style.height = `${Math.min(el.scrollHeight, 160)}px`
  }, [value])

  // Re-focus after agent responds
  useEffect(() => {
    if (!disabled) textareaRef.current?.focus()
  }, [disabled])

  // When the parent injects a prefill value, load it and focus
  useEffect(() => {
    if (!inject) return
    setValue(inject)
    textareaRef.current?.focus()
    onInjectConsumed?.()
  }, [inject]) // eslint-disable-line react-hooks/exhaustive-deps

  const canSend = value.trim().length > 0 && !disabled

  const handleSend = async () => {
    if (!canSend) return
    const text = value.trim()
    setValue("")
    await onSend(text)
  }

  const handleKeyDown = (e: KeyboardEvent<HTMLTextAreaElement>) => {
    // Enter sends; Shift+Enter inserts a newline
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault()
      handleSend()
    }
  }

  return (
    <div className="border-t border-border bg-background p-4">
      <div className="flex items-end gap-3 rounded-xl border border-border bg-card px-4 py-3 focus-within:border-primary/40 transition-colors">
        <textarea
          ref={textareaRef}
          value={value}
          onChange={(e) => setValue(e.target.value)}
          onKeyDown={handleKeyDown}
          disabled={disabled}
          placeholder={placeholder}
          rows={1}
          className="flex-1 resize-none bg-transparent text-sm text-foreground placeholder:text-muted-foreground/50 focus:outline-none disabled:opacity-50"
          style={{ maxHeight: "160px" }}
        />

        <motion.div
          animate={{ scale: canSend ? 1 : 0.85, opacity: canSend ? 1 : 0.4 }}
          transition={{ duration: 0.15 }}
        >
          <Button
            onClick={handleSend}
            disabled={!canSend}
            size="icon"
            className="h-8 w-8 shrink-0 rounded-lg"
          >
            {disabled ? (
              <Loader2 className="h-4 w-4 animate-spin" />
            ) : (
              <ArrowUp className="h-4 w-4" />
            )}
          </Button>
        </motion.div>
      </div>

      <p className="mt-2 text-center text-[10px] text-muted-foreground/40">
        Enter to send · Shift+Enter for new line
      </p>
    </div>
  )
}
