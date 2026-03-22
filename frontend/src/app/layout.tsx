import type { Metadata } from "next"
import "./globals.css"

export const metadata: Metadata = {
  title: "Paper to .ipynb",
  description: "Convert research papers into runnable Jupyter notebooks powered by Gemini AI",
}

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body className="antialiased">{children}</body>
    </html>
  )
}
