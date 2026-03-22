"use client"

import { useState, useEffect } from "react"
import { motion } from "framer-motion"
import { cn } from "@/lib/utils"
import { ExternalLink, BookOpen, Star } from "lucide-react"

const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000"
const PERIODS = ["daily", "weekly", "monthly", "all"] as const

interface Paper {
  id: string
  title: string
  summary: string
  authors: string[]
  publishedAt: string
  thumbnail: string
  upvotes: number
  github_stars: number
  tags: string[]
  pdf_url: string
}

interface Props {
  onConvert: (pdfUrl: string) => void
}

export function TrendingPapers({ onConvert }: Props) {
  const [period, setPeriod] = useState<string>("daily")
  const [papers, setPapers] = useState<Paper[]>([])
  const [loading, setLoading] = useState(false)

  useEffect(() => {
    setLoading(true)
    fetch(`${API_URL}/api/trending?period=${period}&limit=9`)
      .then((r) => r.json())
      .then((data) => setPapers(Array.isArray(data) ? data : []))
      .catch(() => setPapers([]))
      .finally(() => setLoading(false))
  }, [period])

  return (
    <section className="mt-20 pb-12">
      {/* Header */}
      <div className="flex flex-col sm:flex-row items-center justify-between gap-4 mb-8">
        <div className="flex items-center gap-3">
          <h2 className="text-2xl font-bold text-foreground">Trending Papers</h2>
          <span className="flex items-center gap-1.5 text-xs font-semibold px-3 py-1 rounded-full bg-amber-500/10 text-amber-400 border border-amber-500/20">
            <img src="/logos/huggingface.png" alt="HF" className="w-4 h-4" /> HuggingFace
          </span>
        </div>
        <div className="flex gap-1 bg-surface-secondary rounded-full p-1 border border-border">
          {PERIODS.map((p) => (
            <button
              key={p}
              onClick={() => setPeriod(p)}
              className={cn(
                "px-4 py-2 text-sm font-medium rounded-full transition-all",
                period === p
                  ? "bg-accent/15 text-accent border border-accent/25"
                  : "text-foreground-muted hover:text-foreground-secondary border border-transparent"
              )}
            >
              {p === "all" ? "All Time" : p.charAt(0).toUpperCase() + p.slice(1)}
            </button>
          ))}
        </div>
      </div>

      {/* Papers Grid */}
      {loading ? (
        <div className="text-center py-16 text-foreground-muted">
          <div className="w-6 h-6 border-2 border-accent/30 border-t-accent rounded-full animate-spin mx-auto mb-3" />
          Loading papers…
        </div>
      ) : papers.length === 0 ? (
        <div className="text-center py-16 text-foreground-muted">No papers found for this period.</div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5">
          {papers.map((paper, i) => (
            <motion.div
              key={paper.id || i}
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: i * 0.05 }}
              className="bg-surface-secondary border border-border rounded-xl overflow-hidden hover:border-border-hover transition-all hover:translate-y-[-2px] hover:shadow-xl flex flex-col"
            >
              {/* Thumbnail */}
              {paper.thumbnail && (
                <div className="h-44 overflow-hidden bg-surface-tertiary border-b border-border">
                  <img
                    src={paper.thumbnail}
                    alt={paper.title}
                    className="w-full h-full object-cover opacity-90 hover:opacity-100 transition-opacity"
                  />
                </div>
              )}

              {/* Content */}
              <div className="p-5 flex-1 flex flex-col gap-3">
                {/* Tags */}
                <div className="flex flex-wrap gap-1.5">
                  {paper.publishedAt && (
                    <span className="text-[11px] px-2 py-0.5 rounded-full bg-sky-500/10 text-sky-500 border border-sky-500/20">
                      {paper.publishedAt.slice(0, 10)}
                    </span>
                  )}
                  {(paper.tags || []).slice(0, 2).map((tag) => (
                    <span key={tag} className="text-[11px] px-2 py-0.5 rounded-full bg-amber-500/10 text-amber-500 border border-amber-500/20">
                      {tag}
                    </span>
                  ))}
                  {paper.github_stars > 0 && (
                    <span className="text-[11px] px-2 py-0.5 rounded-full bg-yellow-500/10 text-yellow-600 border border-yellow-500/20 flex items-center gap-1">
                      <Star className="w-3 h-3" /> {paper.github_stars}
                    </span>
                  )}
                </div>

                {/* Title */}
                <h3 className="text-sm font-bold text-foreground leading-snug line-clamp-2">
                  {paper.title}
                </h3>

                {/* Authors */}
                <p className="text-xs text-foreground-muted line-clamp-1">
                  {(paper.authors || []).join(", ")}
                </p>

                {/* Summary */}
                <p className="text-xs text-foreground-secondary leading-relaxed line-clamp-3 flex-1">
                  {paper.summary}
                </p>

                {/* Buttons */}
                <div className="flex gap-2 mt-auto pt-2">
                  <a
                    href={`https://huggingface.co/papers/${paper.id}`}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="flex-1 flex items-center justify-center gap-1.5 py-2.5 rounded-lg text-xs font-semibold bg-surface-tertiary border border-border text-foreground-muted hover:text-foreground-secondary hover:border-border-hover transition-all no-underline"
                  >
                    <ExternalLink className="w-3.5 h-3.5" /> HF Paper
                  </a>
                  <button
                    onClick={() => {
                      const pdfUrl = paper.pdf_url || `https://arxiv.org/pdf/${paper.id}`
                      onConvert(pdfUrl)
                    }}
                    className="flex-1 flex items-center justify-center gap-1.5 py-2.5 rounded-lg text-xs font-semibold bg-accent/10 border border-accent/25 text-accent hover:bg-accent/20 transition-all"
                  >
                    <BookOpen className="w-3.5 h-3.5" /> Convert to Notebook
                  </button>
                </div>
              </div>
            </motion.div>
          ))}
        </div>
      )}
    </section>
  )
}
