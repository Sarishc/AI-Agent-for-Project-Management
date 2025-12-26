import type { Metadata } from 'next'
import { Inter } from 'next/font/google'
import Link from 'next/link'
import { Sparkles, FolderKanban, MessageSquare, FileText, Home } from 'lucide-react'
import './globals.css'
import { ToastProvider } from '@/components/providers/ToastProvider'

const inter = Inter({ subsets: ['latin'] })

export const metadata: Metadata = {
  title: 'PM Agent - AI-Powered Project Management',
  description: 'AI-powered Project Management Agent for teams',
}

export default function RootLayout({
  children,
}: {
  children: React.ReactNode
}) {
  return (
    <html lang="en">
      <body className={inter.className}>
        <div className="min-h-screen bg-gradient-to-br from-gray-50 via-white to-blue-50 flex flex-col">
          <header className="bg-white/80 backdrop-blur-sm border-b border-gray-200 sticky top-0 z-50 shadow-sm">
            <div className="mx-auto max-w-7xl px-4 py-4 sm:px-6 lg:px-8">
              <div className="flex items-center justify-between">
                <Link href="/" className="flex items-center gap-2 group">
                  <div className="p-1.5 bg-gradient-to-br from-blue-600 to-purple-600 rounded-lg group-hover:scale-105 transition-transform">
                    <Sparkles className="h-5 w-5 text-white" />
                  </div>
                  <span className="text-2xl font-bold bg-gradient-to-r from-blue-600 to-purple-600 bg-clip-text text-transparent">
                    PM Agent
                  </span>
                </Link>
                <nav className="hidden md:flex items-center space-x-1">
                  <Link
                    href="/"
                    className="flex items-center gap-2 text-gray-600 hover:text-gray-900 hover:bg-gray-100 px-4 py-2 rounded-lg text-sm font-medium transition-colors"
                  >
                    <Home className="h-4 w-4" />
                    Home
                  </Link>
                  <Link
                    href="/projects"
                    className="flex items-center gap-2 text-gray-600 hover:text-gray-900 hover:bg-gray-100 px-4 py-2 rounded-lg text-sm font-medium transition-colors"
                  >
                    <FolderKanban className="h-4 w-4" />
                    Projects
                  </Link>
                  <Link
                    href="/slack"
                    className="flex items-center gap-2 text-gray-600 hover:text-gray-900 hover:bg-gray-100 px-4 py-2 rounded-lg text-sm font-medium transition-colors"
                  >
                    <MessageSquare className="h-4 w-4" />
                    Slack
                  </Link>
                  <a
                    href="http://localhost:8000/docs"
                    target="_blank"
                    rel="noopener noreferrer"
                    className="flex items-center gap-2 text-gray-600 hover:text-gray-900 hover:bg-gray-100 px-4 py-2 rounded-lg text-sm font-medium transition-colors"
                  >
                    <FileText className="h-4 w-4" />
                    API Docs
                  </a>
                </nav>
                <nav className="md:hidden flex items-center space-x-2">
                  <Link
                    href="/projects"
                    className="p-2 text-gray-600 hover:text-gray-900 hover:bg-gray-100 rounded-lg transition-colors"
                  >
                    <FolderKanban className="h-5 w-5" />
                  </Link>
                  <Link
                    href="/slack"
                    className="p-2 text-gray-600 hover:text-gray-900 hover:bg-gray-100 rounded-lg transition-colors"
                  >
                    <MessageSquare className="h-5 w-5" />
                  </Link>
                </nav>
              </div>
            </div>
          </header>
          <main className="mx-auto max-w-7xl px-4 py-8 sm:px-6 lg:px-8 flex-1 w-full">
            {children}
          </main>
          <footer className="bg-white/80 backdrop-blur-sm border-t border-gray-200 mt-auto">
            <div className="mx-auto max-w-7xl px-4 py-6 sm:px-6 lg:px-8">
              <div className="flex flex-col md:flex-row items-center justify-between gap-4">
                <p className="text-sm text-gray-600">
                  © 2024 PM Agent. Built with Next.js and FastAPI.
                </p>
                <div className="flex items-center gap-6 text-sm text-gray-600">
                  <a href="http://localhost:8000/docs" target="_blank" rel="noopener noreferrer" className="hover:text-gray-900 transition-colors">
                    API Documentation
                  </a>
                  <span className="text-gray-300">|</span>
                  <span className="flex items-center gap-1">
                    <span className="h-2 w-2 bg-green-500 rounded-full animate-pulse"></span>
                    System Online
                  </span>
                </div>
              </div>
            </div>
          </footer>
        </div>
        <ToastProvider />
      </body>
    </html>
  )
}
