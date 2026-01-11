import type { Metadata } from 'next'
import './globals.css'

export const metadata: Metadata = {
  title: 'FYP Agentic AI Chatbot',
  description: 'AI-powered chatbot for FYP Management Portal',
}

export default function RootLayout({
  children,
}: {
  children: React.ReactNode
}) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  )
}

