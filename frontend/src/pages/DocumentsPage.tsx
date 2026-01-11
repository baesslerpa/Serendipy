import { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import {
  FileText,
  Book,
  Table,
  File,
  Trash2,
  FolderOpen,
  Loader2,
  RefreshCw,
} from 'lucide-react'
import { listDocuments, deleteDocument, startIndexing, getStats } from '@/lib/api'
import { cn, formatDate } from '@/lib/utils'
import type { DocumentInfo, Stats } from '@/types'

const fileTypeIcons: Record<string, typeof FileText> = {
  pdf: FileText,
  md: FileText,
  markdown: FileText,
  epub: Book,
  csv: Table,
  txt: File,
}

function DocumentCard({
  doc,
  onDelete,
}: {
  doc: DocumentInfo
  onDelete: () => void
}) {
  const Icon = fileTypeIcons[doc.file_type] || File

  return (
    <div className="border rounded-lg p-4 hover:shadow-md transition-shadow">
      <div className="flex items-start justify-between gap-4">
        <div className="flex items-start gap-3 flex-1 min-w-0">
          <div className="flex-shrink-0 mt-1">
            <Icon className="h-5 w-5 text-muted-foreground" />
          </div>
          <div className="flex-1 min-w-0">
            <h3 className="font-medium truncate" title={doc.file_name}>
              {doc.file_name}
            </h3>
            {doc.title && doc.title !== doc.file_name && (
              <p className="text-sm text-muted-foreground truncate">
                {doc.title}
              </p>
            )}
            <p className="text-xs text-muted-foreground mt-1">
              {doc.chunk_count} chunks
              {doc.page_count > 1 && ` · ${doc.page_count} pages`}
              {doc.language && ` · ${doc.language.toUpperCase()}`}
            </p>
          </div>
        </div>
        <button
          onClick={onDelete}
          className="p-2 text-muted-foreground hover:text-destructive transition-colors"
          title="Delete document"
        >
          <Trash2 className="h-4 w-4" />
        </button>
      </div>
      <p className="text-xs text-muted-foreground mt-2 truncate">
        {doc.file_path}
      </p>
    </div>
  )
}

function StatsCard({ stats }: { stats: Stats }) {
  return (
    <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mb-6">
      <div className="border rounded-lg p-4">
        <p className="text-2xl font-bold">{stats.total_documents}</p>
        <p className="text-sm text-muted-foreground">Documents</p>
      </div>
      <div className="border rounded-lg p-4">
        <p className="text-2xl font-bold">{stats.total_chunks}</p>
        <p className="text-sm text-muted-foreground">Chunks</p>
      </div>
      <div className="border rounded-lg p-4">
        <p className="text-2xl font-bold">{stats.index_size_mb.toFixed(1)} MB</p>
        <p className="text-sm text-muted-foreground">Index Size</p>
      </div>
      <div className="border rounded-lg p-4">
        <p className="text-2xl font-bold">
          {Object.keys(stats.file_types).length}
        </p>
        <p className="text-sm text-muted-foreground">File Types</p>
      </div>
    </div>
  )
}

export function DocumentsPage() {
  const [indexPath, setIndexPath] = useState('')
  const queryClient = useQueryClient()

  const { data: documents, isLoading: docsLoading } = useQuery({
    queryKey: ['documents'],
    queryFn: () => listDocuments(100, 0),
  })

  const { data: stats } = useQuery({
    queryKey: ['stats'],
    queryFn: getStats,
  })

  const deleteMutation = useMutation({
    mutationFn: deleteDocument,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['documents'] })
      queryClient.invalidateQueries({ queryKey: ['stats'] })
    },
  })

  const indexMutation = useMutation({
    mutationFn: (path: string) =>
      startIndexing({ paths: [path], recursive: true, force_reindex: false }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['documents'] })
      queryClient.invalidateQueries({ queryKey: ['stats'] })
      setIndexPath('')
    },
  })

  const handleIndex = (e: React.FormEvent) => {
    e.preventDefault()
    if (indexPath.trim()) {
      indexMutation.mutate(indexPath.trim())
    }
  }

  return (
    <div className="max-w-4xl mx-auto">
      <h1 className="text-2xl font-bold mb-6">Documents</h1>

      {stats && <StatsCard stats={stats} />}

      {/* Index new documents */}
      <div className="border rounded-lg p-4 mb-6">
        <h2 className="font-medium mb-3 flex items-center gap-2">
          <FolderOpen className="h-5 w-5" />
          Index Documents
        </h2>
        <form onSubmit={handleIndex} className="flex gap-2">
          <input
            type="text"
            value={indexPath}
            onChange={(e) => setIndexPath(e.target.value)}
            placeholder="Enter folder path to index..."
            className="flex-1 px-4 py-2 border rounded-lg bg-background focus:outline-none focus:ring-2 focus:ring-primary"
          />
          <button
            type="submit"
            disabled={indexMutation.isPending || !indexPath.trim()}
            className={cn(
              'px-4 py-2 rounded-lg font-medium transition-colors',
              'bg-primary text-primary-foreground hover:bg-primary/90',
              'disabled:opacity-50 disabled:cursor-not-allowed',
              'flex items-center gap-2'
            )}
          >
            {indexMutation.isPending ? (
              <Loader2 className="h-4 w-4 animate-spin" />
            ) : (
              <RefreshCw className="h-4 w-4" />
            )}
            Index
          </button>
        </form>
        {indexMutation.isError && (
          <p className="text-sm text-destructive mt-2">
            Error indexing documents. Check the path and try again.
          </p>
        )}
        {indexMutation.isSuccess && (
          <p className="text-sm text-green-600 mt-2">
            Indexing completed successfully!
          </p>
        )}
      </div>

      {/* Document list */}
      <div>
        <h2 className="font-medium mb-3">
          Indexed Documents ({documents?.length || 0})
        </h2>

        {docsLoading ? (
          <div className="flex items-center justify-center py-12">
            <Loader2 className="h-8 w-8 animate-spin text-muted-foreground" />
          </div>
        ) : documents && documents.length > 0 ? (
          <div className="space-y-3">
            {documents.map((doc) => (
              <DocumentCard
                key={doc.document_id}
                doc={doc}
                onDelete={() => {
                  if (confirm(`Delete "${doc.file_name}"?`)) {
                    deleteMutation.mutate(doc.document_id)
                  }
                }}
              />
            ))}
          </div>
        ) : (
          <div className="text-center py-12 text-muted-foreground border rounded-lg">
            <FileText className="h-12 w-12 mx-auto mb-4 opacity-20" />
            <p>No documents indexed yet</p>
            <p className="text-sm mt-2">
              Enter a folder path above to start indexing
            </p>
          </div>
        )}
      </div>
    </div>
  )
}
