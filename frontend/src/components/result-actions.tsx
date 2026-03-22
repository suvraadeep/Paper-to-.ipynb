"use client"

import { motion } from "framer-motion"
import { Download, CheckCircle2 } from "lucide-react"

interface Props {
  jobId: string
  apiUrl: string
  paperTitle: string
}

export function ResultActions({ jobId, apiUrl, paperTitle }: Props) {
  const safeTitle = (paperTitle || "generated_notebook")
    .replace(/[^a-zA-Z0-9 _\-.,()]/g, "")
    .trim() || "generated_notebook"
  const filename = `${safeTitle}.ipynb`

  // Same-origin URL via Next.js API proxy — guaranteed to respect download attribute
  const downloadUrl = `/api/download/${jobId}?title=${encodeURIComponent(safeTitle)}`

  return (
    <motion.div
      initial={{ opacity: 0, scale: 0.9 }}
      animate={{ opacity: 1, scale: 1 }}
      className="flex flex-col items-center justify-center p-8 text-center h-full"
    >
      <motion.div
        initial={{ scale: 0 }}
        animate={{ scale: 1 }}
        transition={{ delay: 0.2, type: "spring" }}
        className="w-20 h-20 rounded-full bg-accent/20 flex items-center justify-center border-2 border-accent mb-6"
      >
        <CheckCircle2 className="w-10 h-10 text-accent" />
      </motion.div>
      <h2 className="text-2xl font-bold text-foreground mb-2">Notebook Ready!</h2>
      <p className="text-foreground-secondary mb-6">All cells validated successfully</p>
      <a
        href={downloadUrl}
        download={filename}
        className="flex items-center justify-center gap-2 bg-foreground hover:opacity-90 px-8 py-3.5 rounded-lg font-semibold transition-all active:scale-95 shadow-lg min-w-[260px] no-underline"
        style={{ color: "var(--bg-primary)" }}
      >
        <Download className="w-5 h-5" />
        Download .ipynb
      </a>
    </motion.div>
  )
}
