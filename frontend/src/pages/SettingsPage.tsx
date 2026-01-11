import { useQuery } from '@tanstack/react-query'
import { Settings, Database, Cpu, HardDrive, CheckCircle, XCircle } from 'lucide-react'
import { getConfig, getHealth, getStats } from '@/lib/api'
import type { HealthStatus } from '@/types'

function HealthIndicator({ status }: { status: HealthStatus }) {
  const statusColors = {
    healthy: 'text-green-500',
    degraded: 'text-yellow-500',
    unhealthy: 'text-red-500',
  }

  return (
    <div className="border rounded-lg p-4">
      <h3 className="font-medium mb-3 flex items-center gap-2">
        <Database className="h-5 w-5" />
        System Health
      </h3>
      <div className="flex items-center gap-2 mb-4">
        {status.status === 'healthy' ? (
          <CheckCircle className={`h-5 w-5 ${statusColors[status.status]}`} />
        ) : (
          <XCircle className={`h-5 w-5 ${statusColors[status.status]}`} />
        )}
        <span className={`font-medium ${statusColors[status.status]}`}>
          {status.status.charAt(0).toUpperCase() + status.status.slice(1)}
        </span>
      </div>
      <div className="space-y-2">
        {Object.entries(status.components).map(([name, state]) => (
          <div key={name} className="flex items-center justify-between text-sm">
            <span className="text-muted-foreground capitalize">
              {name.replace('_', ' ')}
            </span>
            <span className={state === 'ok' ? 'text-green-500' : 'text-red-500'}>
              {state}
            </span>
          </div>
        ))}
      </div>
    </div>
  )
}

export function SettingsPage() {
  const { data: config } = useQuery({
    queryKey: ['config'],
    queryFn: getConfig,
  })

  const { data: health } = useQuery({
    queryKey: ['health'],
    queryFn: getHealth,
    refetchInterval: 30000, // Refresh every 30s
  })

  const { data: stats } = useQuery({
    queryKey: ['stats'],
    queryFn: getStats,
  })

  return (
    <div className="max-w-4xl mx-auto">
      <h1 className="text-2xl font-bold mb-6 flex items-center gap-2">
        <Settings className="h-6 w-6" />
        Settings
      </h1>

      <div className="grid gap-6">
        {/* Health Status */}
        {health && <HealthIndicator status={health} />}

        {/* Model Configuration */}
        <div className="border rounded-lg p-4">
          <h3 className="font-medium mb-3 flex items-center gap-2">
            <Cpu className="h-5 w-5" />
            Model Configuration
          </h3>
          {config && (
            <div className="space-y-2 text-sm">
              <div className="flex justify-between">
                <span className="text-muted-foreground">Embedding Model</span>
                <span className="font-mono">{config.embedding_model}</span>
              </div>
              <div className="flex justify-between">
                <span className="text-muted-foreground">Chunk Size</span>
                <span>{config.chunk_size} tokens</span>
              </div>
              <div className="flex justify-between">
                <span className="text-muted-foreground">Chunk Overlap</span>
                <span>{config.chunk_overlap} tokens</span>
              </div>
              <div className="flex justify-between">
                <span className="text-muted-foreground">Hybrid Search</span>
                <span>{config.use_hybrid_search ? 'Enabled' : 'Disabled'}</span>
              </div>
              <div className="flex justify-between">
                <span className="text-muted-foreground">Reranking</span>
                <span>{config.use_reranking ? 'Enabled' : 'Disabled'}</span>
              </div>
            </div>
          )}
        </div>

        {/* Storage Info */}
        <div className="border rounded-lg p-4">
          <h3 className="font-medium mb-3 flex items-center gap-2">
            <HardDrive className="h-5 w-5" />
            Storage
          </h3>
          {stats && (
            <div className="space-y-2 text-sm">
              <div className="flex justify-between">
                <span className="text-muted-foreground">Index Size</span>
                <span>{stats.index_size_mb.toFixed(2)} MB</span>
              </div>
              <div className="flex justify-between">
                <span className="text-muted-foreground">Total Documents</span>
                <span>{stats.total_documents}</span>
              </div>
              <div className="flex justify-between">
                <span className="text-muted-foreground">Total Chunks</span>
                <span>{stats.total_chunks}</span>
              </div>
              <div className="flex justify-between">
                <span className="text-muted-foreground">ChromaDB Version</span>
                <span>{stats.chroma_version}</span>
              </div>
            </div>
          )}
        </div>

        {/* Supported File Types */}
        {config && (
          <div className="border rounded-lg p-4">
            <h3 className="font-medium mb-3">Supported File Types</h3>
            <div className="flex flex-wrap gap-2">
              {config.supported_extensions.map((ext: string) => (
                <span
                  key={ext}
                  className="px-2 py-1 bg-muted rounded text-sm font-mono"
                >
                  {ext}
                </span>
              ))}
            </div>
          </div>
        )}

        {/* File Type Distribution */}
        {stats && Object.keys(stats.file_types).length > 0 && (
          <div className="border rounded-lg p-4">
            <h3 className="font-medium mb-3">File Type Distribution</h3>
            <div className="space-y-2">
              {Object.entries(stats.file_types).map(([type, count]) => (
                <div key={type} className="flex items-center gap-2">
                  <span className="text-sm text-muted-foreground w-20">
                    {type.toUpperCase()}
                  </span>
                  <div className="flex-1 bg-muted rounded-full h-2">
                    <div
                      className="bg-primary rounded-full h-2"
                      style={{
                        width: `${(count / stats.total_documents) * 100}%`,
                      }}
                    />
                  </div>
                  <span className="text-sm w-12 text-right">{count}</span>
                </div>
              ))}
            </div>
          </div>
        )}

        {/* Language Distribution */}
        {stats && Object.keys(stats.languages).length > 0 && (
          <div className="border rounded-lg p-4">
            <h3 className="font-medium mb-3">Language Distribution</h3>
            <div className="space-y-2">
              {Object.entries(stats.languages).map(([lang, count]) => (
                <div key={lang} className="flex items-center gap-2">
                  <span className="text-sm text-muted-foreground w-20">
                    {lang.toUpperCase()}
                  </span>
                  <div className="flex-1 bg-muted rounded-full h-2">
                    <div
                      className="bg-primary rounded-full h-2"
                      style={{
                        width: `${(count / stats.total_documents) * 100}%`,
                      }}
                    />
                  </div>
                  <span className="text-sm w-12 text-right">{count}</span>
                </div>
              ))}
            </div>
          </div>
        )}
      </div>
    </div>
  )
}
