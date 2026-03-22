"use client"

import { FileText, Trash2, Download } from "lucide-react"

export interface HistoryEntry {
  id: string
  title: string
  timestamp: number
  source: "upload" | "url"
  sourceLabel: string
  jobId?: string
}

interface Props {
  entries: HistoryEntry[]
  onClear: () => void
}

export function ConversionHistory({ entries, onClear }: Props) {
  if (entries.length === 0) return null

  return (
    <div className="bg-surface-secondary backdrop-blur-sm border border-border rounded-xl p-4 mt-6">
      <div className="flex items-center justify-between mb-3">
        <h3 className="text-sm font-semibold text-foreground-secondary">Recent Conversions</h3>
        <button
          onClick={onClear}
          className="text-xs text-foreground-muted hover:text-foreground-secondary flex items-center gap-1 transition-colors"
        >
          <Trash2 className="w-3 h-3" />
          Clear
        </button>
      </div>
      <div className="space-y-2">
        {entries.slice(0, 5).map((entry) => {
          const hasDownload = !!entry.jobId
          const safeTitle = (entry.title || "generated_notebook")
            .replace(/[^a-zA-Z0-9 _\-.,()]/g, "")
            .trim() || "generated_notebook"
          const downloadUrl = hasDownload
            ? `/api/download/${entry.jobId}?title=${encodeURIComponent(safeTitle)}`
            : undefined

          const Wrapper = hasDownload ? "a" : "div"
          const wrapperProps = hasDownload
            ? {
                href: downloadUrl,
                download: `${safeTitle}.ipynb`,
              }
            : {}

          return (
            <Wrapper
              key={entry.id}
              {...wrapperProps as any}
              className={`flex items-center gap-3 p-2 rounded-lg transition-colors no-underline ${
                hasDownload
                  ? "bg-surface-tertiary hover:bg-accent/10 cursor-pointer group"
                  : "bg-surface-tertiary"
              }`}
            >
              <FileText className="w-4 h-4 text-accent/60 shrink-0" />
              <div className="flex-1 min-w-0">
                <p className="text-xs text-foreground-secondary truncate">{entry.title}</p>
                <p className="text-[10px] text-foreground-muted">
                  {entry.sourceLabel} &middot;{" "}
                  {new Date(entry.timestamp).toLocaleDateString()}
                </p>
              </div>
              {hasDownload && (
                <Download className="w-3.5 h-3.5 text-foreground-muted group-hover:text-accent shrink-0 transition-colors" />
              )}
            </Wrapper>
          )
        })}
      </div>
    </div>
  )
}
