'use client'

import { useEffect, useState } from 'react'
import Link from 'next/link'
import { 
  ArrowRight, 
  CheckCircle2, 
  AlertCircle, 
  TrendingUp, 
  FolderKanban,
  Activity,
  Clock,
  BarChart3,
  Sparkles,
  Zap
} from 'lucide-react'
import { apiClient } from '@/lib/api'
import type { HealthStatus, Project } from '@/types/api'
import { Button } from '@/components/ui/Button'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/Card'
import { LoadingSpinner } from '@/components/ui/LoadingSpinner'

export default function Home() {
  const [health, setHealth] = useState<HealthStatus | null>(null)
  const [projects, setProjects] = useState<Project[]>([])
  const [loading, setLoading] = useState(true)
  const [projectsLoading, setProjectsLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    const checkHealth = async () => {
      try {
        setLoading(true)
        const data = await apiClient.healthCheck()
        setHealth(data)
        setError(null)
      } catch (err) {
        setError(err instanceof Error ? err.message : 'Failed to fetch health status')
      } finally {
        setLoading(false)
      }
    }

    const loadProjects = async () => {
      try {
        setProjectsLoading(true)
        const data = await apiClient.getProjects()
        setProjects(data.slice(0, 6)) // Show top 6 projects
      } catch (err) {
        // Silently fail - projects are optional on home page
      } finally {
        setProjectsLoading(false)
      }
    }

    checkHealth()
    loadProjects()
  }, [])

  const getStatusColor = (status: string) => {
    switch (status) {
      case 'healthy':
        return 'text-green-600 bg-green-50 border-green-200'
      case 'degraded':
        return 'text-yellow-600 bg-yellow-50 border-yellow-200'
      default:
        return 'text-red-600 bg-red-50 border-red-200'
    }
  }

  const getServiceStatus = (service: string, status: string) => {
    return status === 'healthy' 
      ? <CheckCircle2 className="h-4 w-4 text-green-600" />
      : <AlertCircle className="h-4 w-4 text-red-600" />
  };

  return (
    <div className="space-y-8">
      {/* Hero Section */}
      <div className="bg-gradient-to-br from-blue-50 via-white to-purple-50 rounded-2xl p-8 md:p-12 border border-blue-100">
        <div className="flex items-start justify-between">
          <div className="flex-1">
            <div className="flex items-center gap-3 mb-4">
              <div className="p-2 bg-blue-600 rounded-lg">
                <Sparkles className="h-6 w-6 text-white" />
              </div>
              <h1 className="text-4xl md:text-5xl font-bold text-gray-900">
                PM Agent
              </h1>
            </div>
            <p className="text-xl text-gray-600 mb-6 max-w-2xl">
              AI-powered project management assistant that helps you track progress, 
              identify risks, and automate insights for better decision-making.
            </p>
            <div className="flex flex-wrap gap-4">
              <Link href="/projects">
                <Button size="lg" className="group">
                  View Projects
                  <ArrowRight className="ml-2 h-4 w-4 group-hover:translate-x-1 transition-transform" />
                </Button>
              </Link>
              <Link href="/projects">
                <Button size="lg" variant="outline">
                  Create Project
                </Button>
              </Link>
            </div>
          </div>
        </div>
      </div>

      {/* Stats Grid */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
        {/* API Status Card */}
        <Card className="border-l-4 border-l-blue-500">
          <CardHeader className="pb-3">
            <div className="flex items-center justify-between">
              <CardTitle className="text-base font-semibold text-gray-700 flex items-center gap-2">
                <Activity className="h-5 w-5 text-blue-600" />
                API Status
              </CardTitle>
            </div>
          </CardHeader>
          <CardContent>
            {loading ? (
              <div className="flex items-center gap-2">
                <LoadingSpinner size="sm" />
                <span className="text-sm text-gray-600">Checking...</span>
              </div>
            ) : error ? (
              <div className="flex items-center gap-2">
                <AlertCircle className="h-5 w-5 text-red-600" />
                <span className="text-sm text-red-600">Connection Error</span>
              </div>
            ) : health ? (
              <div className="space-y-3">
                <div className={`inline-flex items-center gap-2 px-3 py-1.5 rounded-lg border text-sm font-medium ${getStatusColor(health.status)}`}>
                  {health.status === 'healthy' ? (
                    <CheckCircle2 className="h-4 w-4" />
                  ) : (
                    <AlertCircle className="h-4 w-4" />
                  )}
                  {health.status.charAt(0).toUpperCase() + health.status.slice(1)}
                </div>
                <div className="text-xs text-gray-500 space-y-1">
                  <div>Version: {health.version}</div>
                  <div>Environment: {health.environment}</div>
                </div>
              </div>
            ) : null}
          </CardContent>
        </Card>

        {/* Projects Count */}
        <Card className="border-l-4 border-l-purple-500">
          <CardHeader className="pb-3">
            <CardTitle className="text-base font-semibold text-gray-700 flex items-center gap-2">
              <FolderKanban className="h-5 w-5 text-purple-600" />
              Projects
            </CardTitle>
          </CardHeader>
          <CardContent>
            {projectsLoading ? (
              <div className="flex items-center gap-2">
                <LoadingSpinner size="sm" />
                <span className="text-sm text-gray-600">Loading...</span>
              </div>
            ) : (
              <div>
                <div className="text-3xl font-bold text-gray-900">{projects.length}</div>
                <div className="text-sm text-gray-600 mt-1">Active projects</div>
              </div>
            )}
          </CardContent>
        </Card>

        {/* Quick Actions */}
        <Card className="border-l-4 border-l-green-500">
          <CardHeader className="pb-3">
            <CardTitle className="text-base font-semibold text-gray-700 flex items-center gap-2">
              <Zap className="h-5 w-5 text-green-600" />
              Quick Actions
            </CardTitle>
          </CardHeader>
          <CardContent>
            <div className="space-y-2">
              <Link href="/projects" className="block">
                <Button variant="ghost" size="sm" className="w-full justify-start">
                  <FolderKanban className="h-4 w-4 mr-2" />
                  Manage Projects
                </Button>
              </Link>
              <a 
                href="http://localhost:8000/docs" 
                target="_blank" 
                rel="noopener noreferrer"
                className="block"
              >
                <Button variant="ghost" size="sm" className="w-full justify-start">
                  <BarChart3 className="h-4 w-4 mr-2" />
                  API Documentation
                </Button>
              </a>
            </div>
          </CardContent>
        </Card>
      </div>

      {/* Features Section */}
      <div>
        <h2 className="text-2xl font-bold text-gray-900 mb-6">Key Features</h2>
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
          <Card className="hover:shadow-lg transition-shadow">
            <CardHeader>
              <div className="p-2 bg-blue-100 rounded-lg w-fit mb-2">
                <Sparkles className="h-6 w-6 text-blue-600" />
              </div>
              <CardTitle className="text-lg">AI-Powered Insights</CardTitle>
            </CardHeader>
            <CardContent>
              <p className="text-sm text-gray-600">
                Get intelligent risk detection and automated analysis of your project data 
                to identify blockers before they impact delivery.
              </p>
            </CardContent>
          </Card>

          <Card className="hover:shadow-lg transition-shadow">
            <CardHeader>
              <div className="p-2 bg-purple-100 rounded-lg w-fit mb-2">
                <BarChart3 className="h-6 w-6 text-purple-600" />
              </div>
              <CardTitle className="text-lg">Smart Reports</CardTitle>
            </CardHeader>
            <CardContent>
              <p className="text-sm text-gray-600">
                Generate comprehensive status reports with highlights, blockers, risks, 
                and next steps powered by AI analysis.
              </p>
            </CardContent>
          </Card>

          <Card className="hover:shadow-lg transition-shadow">
            <CardHeader>
              <div className="p-2 bg-green-100 rounded-lg w-fit mb-2">
                <Activity className="h-6 w-6 text-green-600" />
              </div>
              <CardTitle className="text-lg">Real-time Tracking</CardTitle>
            </CardHeader>
            <CardContent>
              <p className="text-sm text-gray-600">
                Monitor project progress, task status, and team activity with 
                real-time updates and notifications.
              </p>
            </CardContent>
          </Card>

          <Card className="hover:shadow-lg transition-shadow">
            <CardHeader>
              <div className="p-2 bg-orange-100 rounded-lg w-fit mb-2">
                <TrendingUp className="h-6 w-6 text-orange-600" />
              </div>
              <CardTitle className="text-lg">Action Proposals</CardTitle>
            </CardHeader>
            <CardContent>
              <p className="text-sm text-gray-600">
                Receive AI-suggested actions to improve project outcomes, 
                with human-in-the-loop approval workflow.
              </p>
            </CardContent>
          </Card>

          <Card className="hover:shadow-lg transition-shadow">
            <CardHeader>
              <div className="p-2 bg-indigo-100 rounded-lg w-fit mb-2">
                <FolderKanban className="h-6 w-6 text-indigo-600" />
              </div>
              <CardTitle className="text-lg">Integration Ready</CardTitle>
            </CardHeader>
            <CardContent>
              <p className="text-sm text-gray-600">
                Connect with GitHub, Slack, and other tools to automatically 
                sync data and streamline workflows.
              </p>
            </CardContent>
          </Card>

          <Card className="hover:shadow-lg transition-shadow">
            <CardHeader>
              <div className="p-2 bg-pink-100 rounded-lg w-fit mb-2">
                <Clock className="h-6 w-6 text-pink-600" />
              </div>
              <CardTitle className="text-lg">Automated Workflows</CardTitle>
            </CardHeader>
            <CardContent>
              <p className="text-sm text-gray-600">
                Set up automated syncs, reports, and notifications to 
                keep your team informed without manual effort.
              </p>
            </CardContent>
          </Card>
        </div>
      </div>

      {/* Recent Projects */}
      {projects.length > 0 && (
        <div>
          <div className="flex items-center justify-between mb-6">
            <h2 className="text-2xl font-bold text-gray-900">Recent Projects</h2>
            <Link href="/projects">
              <Button variant="outline" size="sm">
                View All
                <ArrowRight className="ml-2 h-4 w-4" />
              </Button>
            </Link>
          </div>
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
            {projects.map((project) => (
              <Link key={project.id} href={`/projects/${project.id}`}>
                <Card hover className="h-full cursor-pointer group">
                  <CardHeader>
                    <div className="flex items-start justify-between">
                      <div className="flex-1">
                        <CardTitle className="group-hover:text-blue-600 transition-colors">
                          {project.name}
                        </CardTitle>
                        {project.description && (
                          <p className="text-sm text-gray-600 mt-2 line-clamp-2">
                            {project.description}
                          </p>
                        )}
                      </div>
                    </div>
                  </CardHeader>
                  <CardContent>
                    <div className="flex items-center gap-2 text-xs text-gray-500">
                      <Clock className="h-3 w-3" />
                      Updated {new Date(project.updated_at).toLocaleDateString()}
                    </div>
                  </CardContent>
                </Card>
              </Link>
            ))}
          </div>
        </div>
      )}

      {/* Service Status Details */}
      {health && health.checks && Object.keys(health.checks).length > 0 && (
        <Card>
          <CardHeader>
            <CardTitle className="text-lg flex items-center gap-2">
              <Activity className="h-5 w-5 text-blue-600" />
              Service Status
            </CardTitle>
          </CardHeader>
          <CardContent>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              {Object.entries(health.checks).map(([service, status]) => (
                <div 
                  key={service} 
                  className="flex items-center justify-between p-3 bg-gray-50 rounded-lg"
                >
                  <div className="flex items-center gap-3">
                    {getServiceStatus(service, status)}
                    <span className="text-sm font-medium text-gray-700 capitalize">
                      {service.replace(/_/g, ' ')}
                    </span>
                  </div>
                  <span className={`text-xs font-medium px-2 py-1 rounded ${
                    status === 'healthy' 
                      ? 'bg-green-100 text-green-700' 
                      : 'bg-red-100 text-red-700'
                  }`}>
                    {status}
                  </span>
                </div>
              ))}
            </div>
          </CardContent>
        </Card>
      )}
    </div>
  )
}
