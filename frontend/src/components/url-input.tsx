"use client"

import { forwardRef } from "react"

interface Props {
  value: string
  onChange: (value: string) => void
}

export const UrlInput = forwardRef<HTMLInputElement, Props>(function UrlInput(
  { value, onChange },
  ref
) {
  return (
    <div className="bg-surface-secondary backdrop-blur-sm border border-border rounded-xl p-4">
      <label className="text-sm font-medium text-foreground-secondary mb-2 block">
        Paste Paper URL (arXiv, direct PDF link)
      </label>
      <input
        ref={ref}
        type="text"
        value={value}
        onChange={(e) => onChange(e.target.value)}
        placeholder="https://arxiv.org/abs/2401.12345"
        className="w-full bg-surface-secondary border border-border rounded-lg px-4 py-3 text-sm text-foreground focus:border-accent/40 focus:outline-none transition-colors placeholder:text-foreground-muted"
      />
      <p className="text-xs text-foreground-muted mt-2">
        Supports arXiv links (abs or pdf), or any direct PDF URL
      </p>
    </div>
  )
})
