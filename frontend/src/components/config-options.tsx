"use client"

import { cn } from "@/lib/utils"

interface Props {
  computeMode: string
  framework: string
  difficulty: string
  onComputeModeChange: (v: string) => void
  onFrameworkChange: (v: string) => void
  onDifficultyChange: (v: string) => void
}

const COMPUTE_MODES = [
  { id: "cpu", label: "CPU", logo: "/logos/cpu.png", desc: "Toy / simplified notebook" },
  { id: "gpu", label: "GPU", logo: "/logos/gpu.png", desc: "Full architecture notebook" },
]

const FRAMEWORKS = [
  { id: "pytorch", label: "PyTorch", logo: "/logos/pytorch.webp" },
  { id: "tensorflow", label: "TensorFlow", logo: "/logos/tensorflow.png" },
  { id: "jax", label: "JAX", logo: "/logos/jax.png" },
]

const DIFFICULTIES = [
  { id: "beginner", label: "Beginner", color: "#3fb950" },
  { id: "intermediate", label: "Intermediate", color: "#e5a913" },
  { id: "advanced", label: "Advanced", color: "#f85149" },
]

export function ConfigOptions({
  computeMode,
  framework,
  difficulty,
  onComputeModeChange,
  onFrameworkChange,
  onDifficultyChange,
}: Props) {
  return (
    <div className="space-y-5">
      {/* Compute Mode */}
      <div className="space-y-3">
        <label className="text-sm font-medium text-foreground-secondary block">Compute Mode</label>
        <div className="flex gap-2">
          {COMPUTE_MODES.map((m) => (
            <button
              key={m.id}
              onClick={() => onComputeModeChange(m.id)}
              className={cn(
                "flex-1 flex flex-col items-center justify-center gap-1.5 py-3.5 rounded-xl text-sm font-semibold transition-all border",
                computeMode === m.id
                  ? "bg-accent/10 text-accent border-accent/30"
                  : "bg-surface-secondary text-foreground-muted border-border hover:border-border-hover hover:text-foreground-secondary"
              )}
            >
              <div className="flex items-center gap-2">
                <img
                  src={m.logo}
                  alt={m.label}
                  className="w-6 h-6 rounded"
                  style={{
                    objectFit: "contain",
                    filter: computeMode !== m.id ? "grayscale(0.5) opacity(0.5)" : "none",
                  }}
                />
                {m.label}
              </div>
              <span className={cn(
                "text-[10px] font-normal",
                computeMode === m.id ? "text-accent/60" : "text-foreground-muted/60"
              )}>
                {m.desc}
              </span>
            </button>
          ))}
        </div>
      </div>

      {/* Framework */}
      <div className="space-y-3">
        <label className="text-sm font-medium text-foreground-secondary block">Framework</label>
        <div className="flex gap-2">
          {FRAMEWORKS.map((f) => (
            <button
              key={f.id}
              onClick={() => onFrameworkChange(f.id)}
              className={cn(
                "flex-1 flex items-center justify-center gap-2.5 py-3.5 rounded-xl text-sm font-semibold transition-all border",
                framework === f.id
                  ? "bg-accent/10 text-accent border-accent/30"
                  : "bg-surface-secondary text-foreground-muted border-border hover:border-border-hover hover:text-foreground-secondary"
              )}
            >
              <img
                src={f.logo}
                alt={f.label}
                className="w-5 h-5 rounded"
                style={{
                  objectFit: "contain",
                  filter: framework !== f.id ? "grayscale(0.5) opacity(0.5)" : "none",
                }}
              />
              {f.label}
            </button>
          ))}
        </div>
      </div>

      {/* Difficulty */}
      <div className="space-y-3">
        <label className="text-sm font-medium text-foreground-secondary block">Difficulty</label>
        <div className="flex gap-2">
          {DIFFICULTIES.map((d) => (
            <button
              key={d.id}
              onClick={() => onDifficultyChange(d.id)}
              className={cn(
                "flex-1 py-3.5 rounded-xl text-sm font-semibold transition-all border",
                difficulty === d.id
                  ? "border-opacity-30"
                  : "bg-surface-secondary text-foreground-muted border-border hover:border-border-hover hover:text-foreground-secondary"
              )}
              style={
                difficulty === d.id
                  ? {
                      background: `${d.color}12`,
                      color: d.color,
                      borderColor: `${d.color}40`,
                    }
                  : undefined
              }
            >
              {d.label}
            </button>
          ))}
        </div>
      </div>
    </div>
  )
}
