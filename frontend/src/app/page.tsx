"use client"

import { useState, useCallback, useEffect, useRef } from "react"
import { motion, AnimatePresence } from "framer-motion"
import { Loader2, Zap, Code2, Download } from "lucide-react"
import { cn } from "@/lib/utils"

import { Header } from "@/components/header"
import { ApiKeyInput } from "@/components/api-key-input"
import { PdfUpload } from "@/components/pdf-upload"
import { UrlInput } from "@/components/url-input"
import { PlatformSelector, type ProvidersMap } from "@/components/platform-selector"
import { ConfigOptions } from "@/components/config-options"
import { ProgressDisplay } from "@/components/progress-display"
import { ResultActions } from "@/components/result-actions"
import { ConversionHistory, type HistoryEntry } from "@/components/conversion-history"
import { TrendingPapers } from "@/components/trending-papers"

const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000"

interface Activity {
  type: string
  label: string
  title: string
  content: Record<string, any>
}

export default function Home() {
  // ── Provider / Model state ──
  const [providers, setProviders] = useState<ProvidersMap>({
    gemini: {
      label: "Google Gemini",
      models: [
        { id: "gemini-2.5-pro", name: "Gemini 2.5 Pro" },
        { id: "gemini-2.5-flash", name: "Gemini 2.5 Flash" },
        { id: "gemini-2.0-flash", name: "Gemini 2.0 Flash" },
      ],
      default: "gemini-2.5-pro",
    },
    claude: {
      label: "Anthropic Claude",
      models: [
        { id: "claude-sonnet-4-20250514", name: "Claude Sonnet 4" },
        { id: "claude-3-5-sonnet-20241022", name: "Claude 3.5 Sonnet" },
      ],
      default: "claude-sonnet-4-20250514",
    },
    groq: {
      label: "Groq",
      models: [
        { id: "llama-3.3-70b-versatile", name: "Llama 3.3 70B Versatile" },
        { id: "llama-3.1-8b-instant", name: "Llama 3.1 8B Instant" },
      ],
      default: "llama-3.3-70b-versatile",
    },
  })
  const [provider, setProvider] = useState("gemini")
  const [model, setModel] = useState("gemini-2.5-pro")
  const [computeMode, setComputeMode] = useState("cpu")
  const [framework, setFramework] = useState("pytorch")
  const [difficulty, setDifficulty] = useState("intermediate")
  const [darkMode, setDarkMode] = useState(true)

  // ── Inputs ──
  const [selectedFile, setSelectedFile] = useState<File | null>(null)
  const [url, setUrl] = useState("")
  const [apiKey, setApiKey] = useState("")
  const urlRef = useRef<HTMLInputElement>(null)
  const trendingRef = useRef<HTMLDivElement>(null)

  // ── State ──
  const [isGenerating, setIsGenerating] = useState(false)
  const [error, setError] = useState("")
  const [steps, setSteps] = useState<Array<{ name: string; detail: string }>>([])
  const [currentStep, setCurrentStep] = useState(0)
  const [completedSteps, setCompletedSteps] = useState<boolean[]>([false, false, false, false])
  const [thinking, setThinking] = useState("")
  const [thinkingExpanded, setThinkingExpanded] = useState(false)
  const [activities, setActivities] = useState<Activity[]>([])

  // ── Results ──
  const [draftJobId, setDraftJobId] = useState("")
  const [finalJobId, setFinalJobId] = useState("")
  const [paperTitle, setPaperTitle] = useState("")

  // ── History ──
  const [history, setHistory] = useState<HistoryEntry[]>([])

  // ── Load providers from backend + localStorage ──
  useEffect(() => {
    // Fetch providers from backend
    fetch(`${API_URL}/api/providers`)
      .then((r) => r.json())
      .then((data) => {
        if (data && Object.keys(data).length > 0) setProviders(data)
      })
      .catch(() => {})

    // Load saved key and history
    const savedKey = localStorage.getItem("gemini_api_key")
    if (savedKey) setApiKey(savedKey)
    try {
      const saved = JSON.parse(localStorage.getItem("conversion_history") || "[]")
      setHistory(saved)
    } catch {}
  }, [])

  // ── Provider switch ──
  const switchProvider = (newProvider: string) => {
    setProvider(newProvider)
    setModel(providers[newProvider]?.default || providers[newProvider]?.models?.[0]?.id || "")
  }

  const handleApiKeyChange = (key: string) => {
    setApiKey(key)
    localStorage.setItem("gemini_api_key", key)
  }

  const addToHistory = useCallback(
    (title: string, jobId?: string) => {
      const entry: HistoryEntry = {
        id: Date.now().toString(),
        title,
        timestamp: Date.now(),
        source: url.trim() ? "url" : "upload",
        sourceLabel: url.trim() || selectedFile?.name || "Unknown",
        jobId,
      }
      setHistory((prev) => {
        const updated = [entry, ...prev].slice(0, 20)
        localStorage.setItem("conversion_history", JSON.stringify(updated))
        return updated
      })
    },
    [url, selectedFile]
  )

  const handleProgress = useCallback((data: any) => {
    const { step, detail, extra } = data

    setCurrentStep((prev) => {
      if (step > prev) {
        setThinking("")
        setThinkingExpanded(false)
      }
      return step
    })

    setSteps((prev) => {
      const next = [...prev]
      next[step - 1] = { ...next[step - 1], detail }
      return next
    })

    setCompletedSteps((prev) => {
      const next = [...prev]
      for (let i = 0; i < step - 1; i++) next[i] = true
      return next
    })

    if (extra) {
      if (extra.type === "analysis") {
        setPaperTitle(extra.title || "")
        setActivities((prev) => [
          ...prev,
          { type: "analysis", label: "Paper Analysis", title: extra.title, content: extra },
        ])
      } else if (extra.type === "design") {
        setActivities((prev) => [
          ...prev,
          { type: "design", label: "Architecture", title: extra.notebook_title || "Plan", content: extra },
        ])
      } else if (extra.type === "cells_generated") {
        setActivities((prev) => [
          ...prev,
          {
            type: "cells",
            label: "Notebook Generated",
            title: `${extra.num_cells} cells (${extra.code_cells} code)`,
            content: extra,
          },
        ])
      }
    }
  }, [])

  const handleGenerate = async (overrideUrl?: string) => {
    const effectiveUrl = overrideUrl || url.trim()

    if (!selectedFile && !effectiveUrl && !apiKey.trim()) {
      setError("Please provide a PDF (upload or URL) and your API key")
      return
    }
    if (!selectedFile && !effectiveUrl) {
      setError("Please upload a PDF or paste a URL")
      return
    }
    if (!apiKey.trim()) {
      setError("Please enter your API key")
      return
    }

    setIsGenerating(true)
    setError("")
    setDraftJobId("")
    setFinalJobId("")
    setPaperTitle("")
    setActivities([])
    setThinking("")
    setCurrentStep(0)
    setSteps([
      { name: "Analyze paper", detail: "" },
      { name: "Design implementation", detail: "" },
      { name: "Generate notebook", detail: "" },
      { name: "Validate code", detail: "" },
    ])
    setCompletedSteps([false, false, false, false])

    const formData = new FormData()
    formData.append("api_key", apiKey.trim())
    formData.append("provider", provider)
    formData.append("model", model)
    formData.append("framework", framework)
    formData.append("difficulty", difficulty)
    formData.append("compute_mode", computeMode)

    let endpoint = `${API_URL}/api/convert`
    if (effectiveUrl) {
      endpoint = `${API_URL}/api/convert-url`
      formData.append("url", effectiveUrl)
    } else if (selectedFile) {
      formData.append("file", selectedFile)
    }

    try {
      const response = await fetch(endpoint, { method: "POST", body: formData })
      if (!response.ok) {
        if (response.status === 429) throw new Error("Rate limit reached. Please try again later.")
        if (response.status === 413) throw new Error("PDF too large. Maximum is 30 MB.")
        const text = await response.text()
        throw new Error(text || `Server error (${response.status})`)
      }

      const reader = response.body?.getReader()
      const decoder = new TextDecoder()
      if (!reader) throw new Error("Failed to read response")

      let buffer = ""

      while (true) {
        const { done, value } = await reader.read()
        if (done) break

        buffer += decoder.decode(value, { stream: true })
        const parts = buffer.split("\n\n")
        buffer = parts.pop() || ""

        for (const part of parts) {
          if (part.startsWith("event: thinking")) {
            const dataLine = part.split("\n").find((l) => l.startsWith("data: "))
            if (dataLine) {
              const data = JSON.parse(dataLine.slice(6))
              setThinking((prev) => (prev + data.text).slice(-2000))
            }
          } else if (part.startsWith("event: progress")) {
            const dataLine = part.split("\n").find((l) => l.startsWith("data: "))
            if (dataLine) handleProgress(JSON.parse(dataLine.slice(6)))
          } else if (part.startsWith("event: draft_ready")) {
            const dataLine = part.split("\n").find((l) => l.startsWith("data: "))
            if (dataLine) setDraftJobId(JSON.parse(dataLine.slice(6)).job_id)
          } else if (part.startsWith("event: complete")) {
            const dataLine = part.split("\n").find((l) => l.startsWith("data: "))
            if (dataLine) {
              const data = JSON.parse(dataLine.slice(6))
              setFinalJobId(data.job_id)
              setCompletedSteps([true, true, true, true])
              setIsGenerating(false)
              setThinking("")

              const analysisActivity = activities.find((a) => a.type === "analysis")
              addToHistory(analysisActivity?.title || selectedFile?.name || effectiveUrl || "Converted Paper", data.job_id)
            }
          } else if (part.startsWith("event: error")) {
            const dataLine = part.split("\n").find((l) => l.startsWith("data: "))
            if (dataLine) throw new Error(JSON.parse(dataLine.slice(6)).error)
          }
        }
      }
    } catch (err: any) {
      setError(err.message || "Connection lost. Please try again.")
      setIsGenerating(false)
    }
  }

  const handleTrendingConvert = (pdfUrl: string) => {
    setUrl(pdfUrl)
    setSelectedFile(null)
    window.scrollTo({ top: 0, behavior: "smooth" })
  }

  const hasInput = !!(selectedFile || url.trim())
  const canGenerate = hasInput && !!apiKey.trim() && !isGenerating
  const providerLabel = providers[provider]?.label || provider

  const frameworkLabel = framework === "pytorch" ? "PyTorch" : framework === "tensorflow" ? "TensorFlow" : "JAX"

  return (
    <div className={`min-h-screen overflow-x-hidden relative font-sans transition-colors duration-300 ${darkMode ? "" : "light"}`} style={{ background: "var(--bg-primary)", color: "var(--fg-primary)" }}>
      {/* Background */}
      <div className="fixed inset-0 pointer-events-none overflow-hidden">
        <div className="absolute top-[-10%] left-[-10%] w-[40%] h-[40%] rounded-full blur-[120px] animate-pulse-glow" style={{ background: "var(--glow-1)" }} />
        <div className="absolute bottom-[-10%] right-[-10%] w-[40%] h-[40%] rounded-full blur-[120px] animate-pulse-glow" style={{ background: "var(--glow-1)" }} />
        <div className="absolute top-[40%] left-[50%] -translate-x-1/2 w-[60%] h-[60%] rounded-full blur-[150px]" style={{ background: "var(--glow-2)" }} />
      </div>

      <div className="container mx-auto px-4 pt-16 pb-6 relative z-10 max-w-6xl">
        <Header darkMode={darkMode} onToggleTheme={() => setDarkMode((p) => !p)} />

        {/* Trending Papers Scroll Button */}
        <div className="text-center mb-10">
          <button
            onClick={() => trendingRef.current?.scrollIntoView({ behavior: "smooth" })}
            className="px-5 py-2 rounded-full text-sm font-medium bg-surface-secondary border border-border text-foreground-muted hover:text-accent hover:border-accent/30 transition-all"
          >
            📈 Trending Papers ↓
          </button>
        </div>

        {/* Main Grid */}
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          {/* Left: Inputs */}
          <motion.div
            initial={{ opacity: 0, x: -20 }}
            animate={{ opacity: 1, x: 0 }}
            transition={{ delay: 0.2 }}
            className="space-y-6"
          >
            <PdfUpload
              file={selectedFile}
              onFileSelect={(f) => {
                setSelectedFile(f)
                if (f) setUrl("")
                setError("")
                setDraftJobId("")
                setFinalJobId("")
              }}
            />

            {/* OR Divider */}
            <div className="flex items-center gap-3 text-foreground-muted text-sm">
              <div className="flex-1 h-px bg-border" />
              <span>OR</span>
              <div className="flex-1 h-px bg-border" />
            </div>

            <UrlInput
              ref={urlRef}
              value={url}
              onChange={(v) => {
                setUrl(v)
                if (v.trim()) setSelectedFile(null)
                setError("")
                setDraftJobId("")
                setFinalJobId("")
              }}
            />

            <PlatformSelector
              providers={providers}
              selectedProvider={provider}
              selectedModel={model}
              onProviderChange={switchProvider}
              onModelChange={setModel}
            />

            <ApiKeyInput
              value={apiKey}
              onChange={handleApiKeyChange}
              providerLabel={providerLabel}
              provider={provider}
            />

            <ConfigOptions
              computeMode={computeMode}
              framework={framework}
              difficulty={difficulty}
              onComputeModeChange={setComputeMode}
              onFrameworkChange={setFramework}
              onDifficultyChange={setDifficulty}
            />

            {/* Generate Button */}
            <button
              onClick={() => handleGenerate()}
              disabled={!canGenerate}
              className={cn(
                "w-full rounded-xl transition-all duration-300 relative overflow-hidden group p-[2px]",
                "bg-gradient-to-r from-[#ffd78a] via-accent to-[#ffa8ff]",
                isGenerating
                  ? "shadow-xl shadow-accent/40 animate-pulse cursor-not-allowed"
                  : !canGenerate
                  ? "opacity-50 cursor-not-allowed"
                  : "hover:shadow-xl hover:shadow-accent/40 active:scale-[0.98]"
              )}
            >
              <div
                style={{ background: "var(--bg-primary)" }}
                className={cn(
                  "w-full h-full rounded-xl flex items-center justify-center gap-3 font-semibold text-base py-3",
                  canGenerate ? "text-foreground" : "text-foreground-muted"
                )}
              >
                {isGenerating ? (
                  <>
                    <Loader2 className="w-5 h-5 animate-spin" />
                    Generating Notebook...
                  </>
                ) : (
                  <>
                    <Zap className="w-5 h-5" />
                    Generate .ipynb
                  </>
                )}
              </div>
            </button>

            {/* Error */}
            <AnimatePresence>
              {error && (
                <motion.div
                  initial={{ opacity: 0, y: -10 }}
                  animate={{ opacity: 1, y: 0 }}
                  exit={{ opacity: 0 }}
                  className="bg-red-500/10 border border-red-500/50 rounded-lg p-4"
                >
                  <p className="text-sm text-red-300">{error}</p>
                </motion.div>
              )}
            </AnimatePresence>

            {/* History */}
            <ConversionHistory
              entries={history}
              onClear={() => {
                setHistory([])
                localStorage.removeItem("conversion_history")
              }}
            />
          </motion.div>

          {/* Right: Progress & Results */}
          <motion.div
            initial={{ opacity: 0, x: 20 }}
            animate={{ opacity: 1, x: 0 }}
            transition={{ delay: 0.4 }}
          >
            <div className="rounded-2xl p-[2px] bg-gradient-to-r from-[#ffd78a] via-accent to-[#ffa8ff] shadow-2xl sticky top-8">
              <div className="rounded-[14px] backdrop-blur-xl overflow-hidden min-h-[600px] relative" style={{ background: "var(--bg-primary)" }}>
                <AnimatePresence mode="wait">
                  {/* Empty State */}
                  {!isGenerating && !finalJobId && (
                    <motion.div
                      key="empty"
                      initial={{ opacity: 0 }}
                      animate={{ opacity: 1 }}
                      exit={{ opacity: 0 }}
                      className="absolute inset-0 flex flex-col items-center justify-center p-8 text-center"
                    >
                      <div className="w-20 h-20 rounded-full border-2 border-dashed border-border flex items-center justify-center mb-4">
                        <Code2 className="w-10 h-10 text-foreground-muted" />
                      </div>
                      <p className="text-lg font-light text-foreground-muted">
                        Generated .ipynb will appear here
                      </p>
                    </motion.div>
                  )}

                  {/* Generating */}
                  {isGenerating && (
                    <motion.div
                      key="loading"
                      initial={{ opacity: 0 }}
                      animate={{ opacity: 1 }}
                      exit={{ opacity: 0 }}
                      className="p-8 overflow-y-auto max-h-[700px]"
                    >
                      <ProgressDisplay
                        steps={steps}
                        currentStep={currentStep}
                        completedSteps={completedSteps}
                        activities={activities}
                        thinking={thinking}
                        thinkingExpanded={thinkingExpanded}
                        onToggleThinking={() => setThinkingExpanded((p) => !p)}
                      />

                      {/* Draft download */}
                      {draftJobId && currentStep === 4 && (
                        <motion.div
                          initial={{ opacity: 0, y: 10 }}
                          animate={{ opacity: 1, y: 0 }}
                          className="mt-4 bg-[#ffd78a]/10 border border-[#ffd78a]/30 rounded-lg p-4"
                        >
                          <p className="text-xs text-[#ffd78a] font-semibold mb-2">
                            Draft ready — download while validation runs
                          </p>
                          <a
                            href={`${API_URL}/api/download/${draftJobId}`}
                            download
                            className="inline-flex items-center gap-2 bg-[#ffd78a]/20 hover:bg-[#ffd78a]/30 text-[#ffd78a] px-4 py-2 rounded-lg text-sm font-medium transition-colors"
                          >
                            <Download className="w-4 h-4" />
                            Download Draft
                          </a>
                        </motion.div>
                      )}
                    </motion.div>
                  )}

                  {/* Done */}
                  {finalJobId && !isGenerating && (
                    <motion.div
                      key="done"
                      initial={{ opacity: 0 }}
                      animate={{ opacity: 1 }}
                      exit={{ opacity: 0 }}
                      className="absolute inset-0"
                    >
                      <ResultActions jobId={finalJobId} apiUrl={API_URL} paperTitle={paperTitle} />
                    </motion.div>
                  )}
                </AnimatePresence>
              </div>
            </div>
          </motion.div>
        </div>

        {/* Footer */}
        <motion.div
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          transition={{ delay: 0.6 }}
          className="text-center mt-16 text-xs text-foreground-muted"
        >
          Powered by {providerLabel} &middot; Real {frameworkLabel} implementations &middot; Bring your own API key
        </motion.div>

        {/* Trending Papers */}
        <div ref={trendingRef}>
          <TrendingPapers onConvert={handleTrendingConvert} />
        </div>
      </div>
    </div>
  )
}
