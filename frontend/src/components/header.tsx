"use client"

import { motion } from "framer-motion"
import { Sun, Moon } from "lucide-react"

interface Props {
  darkMode: boolean
  onToggleTheme: () => void
}

export function Header({ darkMode, onToggleTheme }: Props) {
  return (
    <motion.div
      initial={{ opacity: 0, y: 20 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.8 }}
      className="text-center mb-8 pt-6 relative"
    >
      {/* Dark/Light Toggle — top right */}
      <button
        onClick={onToggleTheme}
        className="absolute top-6 right-0 p-2.5 rounded-full border transition-all hover:scale-110 active:scale-95 bg-surface-secondary border-border text-foreground-secondary hover:text-accent hover:border-accent/30"
        title={darkMode ? "Switch to Light Mode" : "Switch to Dark Mode"}
      >
        {darkMode ? <Sun className="w-5 h-5" /> : <Moon className="w-5 h-5" />}
      </button>

      <h1 className="text-4xl md:text-5xl font-bold tracking-tight bg-clip-text text-transparent bg-gradient-to-r from-accent via-foreground to-purple-200 mb-2">
        Paper to <span className="text-accent">.ipynb</span>
      </h1>
      <p className="text-sm text-foreground-muted max-w-2xl mx-auto">
        Upload a research paper PDF — get a runnable Jupyter notebook
      </p>
    </motion.div>
  )
}
