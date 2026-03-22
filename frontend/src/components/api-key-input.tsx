"use client"

import { Eye, EyeOff } from "lucide-react"
import { useState } from "react"

interface Props {
  value: string
  onChange: (value: string) => void
  providerLabel: string
  provider: string
}

const API_KEY_LINKS: Record<string, { url: string; text: string; detail: string }> = {
  gemini: {
    url: "https://aistudio.google.com/apikey",
    text: "Get a free API key",
    detail: "from Google AI Studio – it takes 10 seconds (free tier available)",
  },
  groq: {
    url: "https://console.groq.com/keys",
    text: "Get a free API key",
    detail: "from Groq Console – generous free tier included",
  },
  claude: {
    url: "https://platform.claude.com/",
    text: "Get an API key",
    detail: "from the Anthropic Console",
  },
  openai: {
    url: "https://platform.openai.com/api-keys",
    text: "Get an API key",
    detail: "from the OpenAI Platform",
  },
}

export function ApiKeyInput({ value, onChange, providerLabel, provider }: Props) {
  const [show, setShow] = useState(false)
  const linkInfo = API_KEY_LINKS[provider] || API_KEY_LINKS.gemini

  return (
    <div className="space-y-3">
      <label className="text-sm font-medium text-foreground-secondary block">{providerLabel} API Key</label>
      <div className="flex gap-2">
        <input
          type={show ? "text" : "password"}
          value={value}
          onChange={(e) => onChange(e.target.value)}
          placeholder={`Enter your ${providerLabel} API key...`}
          className="flex-1 bg-surface-secondary border border-border rounded-xl px-4 py-3.5 text-sm text-foreground focus:border-accent/40 focus:outline-none transition-colors placeholder:text-foreground-muted"
        />
        <button
          onClick={() => setShow(!show)}
          className="bg-surface-secondary border border-border rounded-xl px-4 hover:bg-surface-tertiary transition-colors text-foreground-secondary"
        >
          {show ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
        </button>
      </div>
      <p className="text-xs text-foreground-muted">
        <a
          href={linkInfo.url}
          target="_blank"
          rel="noopener noreferrer"
          className="text-accent hover:underline"
        >
          {linkInfo.text}
        </a>{" "}
        {linkInfo.detail}
      </p>
      {value && (
        <p className="text-xs text-emerald-400">✓ Key set ({value.length} chars)</p>
      )}
    </div>
  )
}
