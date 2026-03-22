"use client"

import { useRef, useEffect } from "react"
import { motion } from "framer-motion"
import { Brain, Code2, Sparkles, CheckCircle2, ChevronDown } from "lucide-react"
import { cn } from "@/lib/utils"

interface Step {
  name: string
  detail: string
}

interface Activity {
  type: string
  label: string
  title: string
  content: Record<string, any>
}

interface Props {
  steps: Step[]
  currentStep: number
  completedSteps: boolean[]
  activities: Activity[]
  thinking: string
  thinkingExpanded: boolean
  onToggleThinking: () => void
}

const STEP_ICONS = [Brain, Code2, Sparkles, CheckCircle2]

const STEP_COLORS = [
  { active: "border-violet-400 bg-violet-500/20", icon: "text-violet-400", glow: "shadow-violet-500/30" },
  { active: "border-sky-400 bg-sky-500/20", icon: "text-sky-400", glow: "shadow-sky-500/30" },
  { active: "border-amber-400 bg-amber-500/20", icon: "text-amber-400", glow: "shadow-amber-500/30" },
  { active: "border-emerald-400 bg-emerald-500/20", icon: "text-emerald-400", glow: "shadow-emerald-500/30" },
]

function TagRow({ label, tags, color }: { label: string; tags: string[]; color: string }) {
  const filtered = tags.filter(Boolean)
  if (!filtered.length) return null

  const colorMap: Record<string, string> = {
    violet: "bg-violet-500/15 text-violet-300 border-violet-500/25",
    pink: "bg-pink-500/15 text-pink-300 border-pink-500/25",
    sky: "bg-sky-500/15 text-sky-300 border-sky-500/25",
    emerald: "bg-emerald-500/15 text-emerald-300 border-emerald-500/25",
    amber: "bg-amber-500/15 text-amber-300 border-amber-500/25",
    teal: "bg-teal-500/15 text-teal-300 border-teal-500/25",
    rose: "bg-rose-500/15 text-rose-300 border-rose-500/25",
  }

  return (
    <div className="flex items-start gap-2">
      <span className="text-[10px] text-white/25 uppercase tracking-widest w-14 shrink-0 pt-0.5 font-medium">
        {label}
      </span>
      <div className="flex flex-wrap gap-1">
        {filtered.map((tag, i) => (
          <span
            key={i}
            className={`text-[11px] px-2 py-0.5 rounded-full border ${colorMap[color] || colorMap.sky}`}
          >
            {tag}
          </span>
        ))}
      </div>
    </div>
  )
}

function ThinkingStream({ thinking }: { thinking: string }) {
  const scrollRef = useRef<HTMLDivElement>(null)

  useEffect(() => {
    if (scrollRef.current) {
      scrollRef.current.scrollTop = scrollRef.current.scrollHeight
    }
  }, [thinking])

  if (!thinking) return null

  // Split thinking into lines and colorize
  const lines = thinking.split("\n").filter(Boolean)

  return (
    <motion.div
      initial={{ opacity: 0, y: 10 }}
      animate={{ opacity: 1, y: 0 }}
      className="rounded-xl overflow-hidden"
      style={{
        background: "linear-gradient(135deg, rgba(139,92,246,0.08), rgba(56,189,248,0.06), rgba(249,115,22,0.04))",
        border: "1px solid rgba(139,92,246,0.2)",
      }}
    >
      {/* Header */}
      <div className="flex items-center gap-2.5 px-4 py-3 border-b border-white/[0.06]"
        style={{ background: "rgba(139,92,246,0.06)" }}
      >
        <span className="relative flex h-2.5 w-2.5 shrink-0">
          <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-violet-400 opacity-75" />
          <span className="relative inline-flex rounded-full h-2.5 w-2.5 bg-violet-400" />
        </span>
        <span className="text-xs font-bold bg-gradient-to-r from-violet-300 via-sky-300 to-amber-300 bg-clip-text text-transparent">
          AI Thought Process
        </span>
        <div className="ml-auto flex gap-1">
          <span className="w-1.5 h-1.5 rounded-full bg-violet-400/60 animate-pulse" />
          <span className="w-1.5 h-1.5 rounded-full bg-sky-400/60 animate-pulse" style={{ animationDelay: "0.2s" }} />
          <span className="w-1.5 h-1.5 rounded-full bg-amber-400/60 animate-pulse" style={{ animationDelay: "0.4s" }} />
        </div>
      </div>

      {/* Streaming Content */}
      <div
        ref={scrollRef}
        className="px-4 py-3 max-h-[220px] overflow-y-auto space-y-1"
        style={{ scrollBehavior: "smooth" }}
      >
        {lines.map((line, i) => {
          const isRecent = i >= lines.length - 3
          const colors = [
            "text-violet-300/80",
            "text-sky-300/70",
            "text-teal-300/70",
            "text-amber-300/70",
            "text-pink-300/70",
            "text-emerald-300/70",
          ]
          const colorClass = isRecent
            ? colors[i % colors.length]
            : "text-white/30"

          return (
            <motion.p
              key={i}
              initial={isRecent ? { opacity: 0, x: -5 } : false}
              animate={{ opacity: 1, x: 0 }}
              className={cn(
                "text-[11px] leading-relaxed font-mono transition-colors duration-500",
                colorClass
              )}
            >
              {isRecent && (
                <span className="text-white/20 mr-1.5 select-none">›</span>
              )}
              {line}
            </motion.p>
          )
        })}
        <span className="inline-block w-1.5 h-3.5 bg-gradient-to-b from-violet-400 to-sky-400 animate-pulse rounded-sm ml-0.5 align-middle" />
      </div>
    </motion.div>
  )
}

export function ProgressDisplay({
  steps,
  currentStep,
  completedSteps,
  activities,
  thinking,
  thinkingExpanded,
  onToggleThinking,
}: Props) {
  return (
    <div className="space-y-5">
      {/* Progress Steps */}
      <div className="space-y-3 pl-4 border-l-2 border-white/5">
        {steps.map((step, index) => {
          const Icon = STEP_ICONS[index]
          const isActive = index + 1 === currentStep
          const isCompleted = completedSteps[index]
          const colors = STEP_COLORS[index]

          return (
            <motion.div
              key={index}
              initial={{ opacity: 0, x: -20 }}
              animate={{
                opacity: isActive || isCompleted ? 1 : 0.4,
                x: 0,
              }}
              className="flex items-start gap-3"
            >
              <div
                className={cn(
                  "w-8 h-8 rounded-full flex items-center justify-center shrink-0 border-2 transition-all",
                  isCompleted && "bg-emerald-500 border-emerald-400 shadow-lg shadow-emerald-500/30",
                  isActive && !isCompleted && cn(colors.active, "shadow-lg", colors.glow),
                  !isActive && !isCompleted && "border-white/10 bg-white/5"
                )}
              >
                {isCompleted ? (
                  <CheckCircle2 className="w-5 h-5 text-white" />
                ) : (
                  <Icon className={cn("w-4 h-4", isActive ? colors.icon : "text-white/30")} />
                )}
              </div>
              <div className="pt-0.5">
                <h4
                  className={cn(
                    "font-semibold text-sm transition-colors",
                    isActive ? "text-white" : isCompleted ? "text-emerald-300" : "text-white/40"
                  )}
                >
                  {step.name}
                  {isActive && (
                    <span className="ml-2 inline-flex items-center gap-1 text-[10px] font-medium px-2 py-0.5 rounded-full bg-white/10 text-white/60">
                      <span className="w-1 h-1 rounded-full bg-accent animate-pulse" /> In progress
                    </span>
                  )}
                </h4>
                {step.detail && (
                  <p className={cn(
                    "text-xs mt-0.5",
                    isActive ? "text-white/60" : "text-white/40"
                  )}>
                    {step.detail}
                  </p>
                )}
              </div>
            </motion.div>
          )
        })}
      </div>

      {/* Thinking Stream — always visible, colorful */}
      <ThinkingStream thinking={thinking} />

      {/* Activity Cards */}
      {activities.map((activity, index) => {
        const activityColors: Record<string, { bg: string; border: string; label: string; icon: string }> = {
          analysis: {
            bg: "bg-violet-500/[0.06]",
            border: "border-violet-500/20",
            label: "text-violet-400",
            icon: "🔬",
          },
          design: {
            bg: "bg-sky-500/[0.06]",
            border: "border-sky-500/20",
            label: "text-sky-400",
            icon: "🏗️",
          },
          cells: {
            bg: "bg-emerald-500/[0.06]",
            border: "border-emerald-500/20",
            label: "text-emerald-400",
            icon: "📓",
          },
        }
        const ac = activityColors[activity.type] || activityColors.analysis

        return (
          <motion.div
            key={index}
            initial={{ opacity: 0, y: 10, scale: 0.98 }}
            animate={{ opacity: 1, y: 0, scale: 1 }}
            transition={{ type: "spring", stiffness: 200 }}
            className={cn("rounded-xl p-4 border", ac.bg, ac.border)}
          >
            <div className="flex items-center gap-2 mb-2">
              <span className="text-sm">{ac.icon}</span>
              <span className={cn("text-[11px] font-bold uppercase tracking-wider", ac.label)}>
                {activity.label}
              </span>
            </div>
            <h4 className="text-sm font-semibold text-white mb-2">{activity.title}</h4>

            {activity.type === "analysis" && (
              <div className="space-y-2">
                {activity.content.authors && (
                  <p className="text-xs text-white/40">{activity.content.authors}</p>
                )}
                {activity.content.abstract_summary && (
                  <p className="text-xs text-white/60 leading-relaxed">
                    {activity.content.abstract_summary}
                  </p>
                )}
                {activity.content.insight && (
                  <p className="text-xs italic" style={{ color: "rgba(167, 139, 250, 0.7)" }}>
                    &ldquo;{activity.content.insight}&rdquo;
                  </p>
                )}
                <div className="mt-3 pt-3 border-t border-white/5 space-y-1.5">
                  <TagRow label="Field" tags={activity.content.research_field ? [activity.content.research_field] : []} color="violet" />
                  <TagRow label="Goals" tags={activity.content.key_contributions || []} color="pink" />
                  <TagRow label="Methods" tags={activity.content.algorithm_names || []} color="sky" />
                  <TagRow label="Layers" tags={activity.content.key_layers || []} color="teal" />
                  <TagRow label="Metrics" tags={activity.content.metrics || []} color="emerald" />
                  <TagRow label="Data" tags={activity.content.dataset_name ? [activity.content.dataset_name] : []} color="amber" />
                </div>
              </div>
            )}

            {activity.type === "design" && (
              <div className="mt-2 pt-2 border-t border-white/5 space-y-1.5">
                <TagRow label="Arch" tags={activity.content.model_type ? [activity.content.model_type] : []} color="sky" />
                <TagRow label="Dim" tags={activity.content.embed_dim ? [`dim=${activity.content.embed_dim}`] : []} color="teal" />
                <TagRow label="Layers" tags={activity.content.num_layers ? [`${activity.content.num_layers} layers`] : []} color="violet" />
                <TagRow label="Heads" tags={activity.content.num_heads ? [`${activity.content.num_heads} heads`] : []} color="pink" />
              </div>
            )}

            {activity.type === "cells" && (
              <div className="flex items-center gap-3 mt-1">
                <span className="text-xs px-2.5 py-1 rounded-full bg-emerald-500/15 text-emerald-300 border border-emerald-500/20 font-semibold">
                  {activity.content.num_cells} cells
                </span>
                <span className="text-xs px-2.5 py-1 rounded-full bg-sky-500/15 text-sky-300 border border-sky-500/20 font-semibold">
                  {activity.content.code_cells} code
                </span>
              </div>
            )}
          </motion.div>
        )
      })}
    </div>
  )
}
