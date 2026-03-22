"use client"

import { Upload, FileText } from "lucide-react"
import { useCallback } from "react"
import { motion, AnimatePresence } from "framer-motion"
import { cn } from "@/lib/utils"

interface Props {
  file: File | null
  onFileSelect: (file: File | null) => void
}

export function PdfUpload({ file, onFileSelect }: Props) {
  const handleDragOver = useCallback((e: React.DragEvent) => {
    e.preventDefault()
  }, [])

  const handleDrop = useCallback(
    (e: React.DragEvent) => {
      e.preventDefault()
      const f = e.dataTransfer.files?.[0]
      if (f && f.name.toLowerCase().endsWith(".pdf")) {
        onFileSelect(f)
      }
    },
    [onFileSelect]
  )

  return (
    <div
      onDragOver={handleDragOver}
      onDrop={handleDrop}
      onClick={() => document.getElementById("file-input")?.click()}
      className={cn(
        "border-2 border-dashed rounded-2xl p-12 transition-all duration-300 cursor-pointer w-full flex items-center justify-center",
        "bg-surface-secondary backdrop-blur-sm border-border hover:border-border-hover"
      )}
    >
      <input
        id="file-input"
        type="file"
        accept=".pdf"
        onChange={(e) => {
          const f = e.target.files?.[0]
          if (f) onFileSelect(f)
        }}
        className="hidden"
      />

      <AnimatePresence mode="wait">
        {!file ? (
          <motion.div
            key="empty"
            initial={{ opacity: 0, scale: 0.9 }}
            animate={{ opacity: 1, scale: 1 }}
            exit={{ opacity: 0, scale: 0.9 }}
            className="flex flex-col items-center text-center space-y-4"
          >
            <div className="w-16 h-16 rounded-full bg-surface-secondary flex items-center justify-center border border-border animate-float">
              <Upload className="w-8 h-8 text-accent" />
            </div>
            <div>
              <h3 className="text-lg font-semibold text-foreground mb-1">Drop your PDF here</h3>
              <p className="text-sm text-foreground-muted">or click to browse &middot; Max 30 MB</p>
            </div>
          </motion.div>
        ) : (
          <motion.div
            key="file"
            initial={{ opacity: 0, scale: 0.9 }}
            animate={{ opacity: 1, scale: 1 }}
            exit={{ opacity: 0, scale: 0.9 }}
            className="flex flex-col items-center text-center space-y-3 w-full px-8"
          >
            <div className="w-16 h-16 rounded-full bg-accent/20 flex items-center justify-center border border-accent/30">
              <FileText className="w-8 h-8 text-accent" />
            </div>
            <div className="w-full overflow-hidden">
              <h3 className="text-base font-medium text-foreground truncate">{file.name}</h3>
              <p className="text-sm text-accent mt-1">Ready to analyze</p>
            </div>
            <button
              onClick={(e) => {
                e.stopPropagation()
                onFileSelect(null)
              }}
              className="text-sm text-foreground-muted hover:text-foreground underline decoration-border hover:decoration-foreground transition-colors"
            >
              Remove file
            </button>
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  )
}
