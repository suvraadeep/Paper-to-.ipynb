"use client"

import { useState, useEffect } from "react"
import { cn } from "@/lib/utils"
import { ChevronDown } from "lucide-react"

interface Model {
  id: string
  name: string
}

interface ProviderInfo {
  label: string
  models: Model[]
  default: string
}

type ProvidersMap = Record<string, ProviderInfo>

interface Props {
  providers: ProvidersMap
  selectedProvider: string
  selectedModel: string
  onProviderChange: (provider: string) => void
  onModelChange: (model: string) => void
}

const PROVIDER_LOGOS: Record<string, string> = {
  gemini: "/logos/gemini.png",
  claude: "/logos/claude.png",
  groq: "/logos/groq.jpg",
  openai: "/logos/openai.png",
}

export function PlatformSelector({
  providers,
  selectedProvider,
  selectedModel,
  onProviderChange,
  onModelChange,
}: Props) {
  const models = providers[selectedProvider]?.models || []

  return (
    <div className="space-y-3">
      <label className="text-sm font-medium text-foreground-secondary block">Platform &amp; Model</label>
      <div className="flex gap-2">
        {Object.entries(providers).map(([key, info]) => (
          <button
            key={key}
            onClick={() => onProviderChange(key)}
            className={cn(
              "flex items-center gap-2.5 px-5 py-3.5 rounded-xl text-sm font-semibold transition-all flex-1 justify-center border",
              selectedProvider === key
                ? "bg-accent/10 text-accent border-accent/30"
                : "bg-surface-secondary text-foreground-muted border-border hover:border-border-hover hover:text-foreground-secondary"
            )}
          >
            <img
              src={PROVIDER_LOGOS[key] || "/logos/gemini.png"}
              alt={info.label}
              className="w-6 h-6 rounded"
              style={{
                objectFit: "contain",
                filter: selectedProvider !== key ? "grayscale(0.5) opacity(0.5)" : "none",
              }}
            />
            {info.label}
          </button>
        ))}
      </div>
      <div className="relative">
        <select
          value={selectedModel}
          onChange={(e) => onModelChange(e.target.value)}
          className="w-full bg-surface-secondary border border-border rounded-xl px-4 py-3.5 text-sm font-medium text-foreground focus:border-accent/40 focus:outline-none transition-colors appearance-none cursor-pointer"
        >
          {models.map((m) => (
            <option key={m.id} value={m.id} style={{ background: "var(--bg-primary)", color: "var(--fg-primary)" }}>
              {m.name}
            </option>
          ))}
        </select>
        <ChevronDown className="absolute right-4 top-1/2 -translate-y-1/2 w-4 h-4 text-foreground-muted pointer-events-none" />
      </div>
    </div>
  )
}

export type { ProvidersMap, ProviderInfo, Model }
