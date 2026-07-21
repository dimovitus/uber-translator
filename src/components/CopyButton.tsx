import { useState } from 'react'

interface CopyButtonProps {
  text: string
  disabled?: boolean
}

export function CopyButton({ text, disabled }: CopyButtonProps) {
  const [copied, setCopied] = useState(false)

  const handleCopy = async () => {
    if (!text || disabled) return
    try {
      await navigator.clipboard.writeText(text)
      setCopied(true)
      setTimeout(() => setCopied(false), 2000)
    } catch {
      setCopied(false)
    }
  }

  return (
    <button
      type="button"
      onClick={handleCopy}
      disabled={disabled || !text}
      className="rounded-lg px-3 py-1.5 text-xs font-medium text-muted transition hover:bg-surface-hover hover:text-foreground disabled:cursor-not-allowed disabled:opacity-40"
      title="Копировать"
    >
      {copied ? '✓ Скопировано' : 'Копировать'}
    </button>
  )
}
