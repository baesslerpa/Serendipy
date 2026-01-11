import { useState } from 'react'
import { Search, Loader2, FileText, Book, Table, File, Clock } from 'lucide-react'
import { useSearch } from '@/hooks/useSearch'
import { cn, truncateText } from '@/lib/utils'
import type { SearchResult } from '@/types'

const fileTypeIcons: Record<string, typeof FileText> = {
  pdf: FileText,
  md: FileText,
  markdown: FileText,
  epub: Book,
  csv: Table,
  txt: File,
}

function ResultCard({ result }: { result: SearchResult }) {
  const [showContext, setShowContext] = useState(false)
  const Icon = fileTypeIcons[result.file_path.split('.').pop() || ''] || File

  return (
    <div className="border rounded-lg p-4 hover:shadow-md transition-shadow">
      <div className="flex items-start justify-between gap-4">
        <div className="flex items-start gap-3 flex-1 min-w-0">
          <div className="flex-shrink-0 mt-1">
            <Icon className="h-5 w-5 text-muted-foreground" />
          </div>
          <div className="flex-1 min-w-0">
            <h3 className="font-medium truncate" title={result.file_name}>
              {result.file_name}
            </h3>
            {result.section_header && (
              <p className="text-sm text-muted-foreground truncate">
                {result.section_header}
              </p>
            )}
            <p className="text-xs text-muted-foreground mt-1">
              {result.page_number && `Page ${result.page_number} · `}
              Score: {(result.score * 100).toFixed(1)}%
            </p>
          </div>
        </div>
      </div>

      <div className="mt-3">
        {showContext && result.context_before && (
          <p className="text-sm text-muted-foreground mb-2 italic">
            ...{truncateText(result.context_before, 200)}
          </p>
        )}

        <p className="text-sm">
          {result.content.length > 400
            ? truncateText(result.content, 400)
            : result.content}
        </p>

        {showContext && result.context_after && (
          <p className="text-sm text-muted-foreground mt-2 italic">
            {truncateText(result.context_after, 200)}...
          </p>
        )}
      </div>

      <div className="mt-3 flex items-center gap-2">
        {(result.context_before || result.context_after) && (
          <button
            onClick={() => setShowContext(!showContext)}
            className="text-xs text-primary hover:underline"
          >
            {showContext ? 'Hide context' : 'Show context'}
          </button>
        )}
        <span className="text-xs text-muted-foreground">
          {result.file_path}
        </span>
      </div>
    </div>
  )
}

export function SearchPage() {
  const [query, setQuery] = useState('')
  const [searchType, setSearchType] = useState<'hybrid' | 'semantic' | 'keyword'>('hybrid')
  const { results, isLoading, search } = useSearch()

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault()
    if (query.trim()) {
      search({
        query: query.trim(),
        search_type: searchType,
        top_k: 20,
        rerank: true,
        include_context: true,
      })
    }
  }

  return (
    <div className="max-w-4xl mx-auto">
      <div className="text-center mb-8">
        <h1 className="text-3xl font-bold mb-2">Semantic Document Search</h1>
        <p className="text-muted-foreground">
          Search your documents using natural language
        </p>
      </div>

      <form onSubmit={handleSubmit} className="mb-8">
        <div className="flex gap-2">
          <div className="relative flex-1">
            <Search className="absolute left-3 top-1/2 -translate-y-1/2 h-5 w-5 text-muted-foreground" />
            <input
              type="text"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="Search for concepts, topics, or keywords..."
              className="w-full pl-10 pr-4 py-3 border rounded-lg bg-background focus:outline-none focus:ring-2 focus:ring-primary"
            />
          </div>
          <select
            value={searchType}
            onChange={(e) => setSearchType(e.target.value as typeof searchType)}
            className="px-4 py-3 border rounded-lg bg-background focus:outline-none focus:ring-2 focus:ring-primary"
          >
            <option value="hybrid">Hybrid</option>
            <option value="semantic">Semantic</option>
            <option value="keyword">Keyword</option>
          </select>
          <button
            type="submit"
            disabled={isLoading || !query.trim()}
            className={cn(
              'px-6 py-3 rounded-lg font-medium transition-colors',
              'bg-primary text-primary-foreground hover:bg-primary/90',
              'disabled:opacity-50 disabled:cursor-not-allowed'
            )}
          >
            {isLoading ? (
              <Loader2 className="h-5 w-5 animate-spin" />
            ) : (
              'Search'
            )}
          </button>
        </div>
      </form>

      {results && (
        <div>
          <div className="flex items-center gap-2 mb-4 text-sm text-muted-foreground">
            <Clock className="h-4 w-4" />
            <span>
              {results.total_results} results in {results.took_ms}ms
            </span>
          </div>

          <div className="space-y-4">
            {results.results.map((result) => (
              <ResultCard key={result.chunk_id} result={result} />
            ))}
          </div>

          {results.results.length === 0 && (
            <div className="text-center py-12 text-muted-foreground">
              <p>No results found for "{results.query}"</p>
              <p className="text-sm mt-2">Try different keywords or search type</p>
            </div>
          )}
        </div>
      )}

      {!results && !isLoading && (
        <div className="text-center py-12 text-muted-foreground">
          <Search className="h-12 w-12 mx-auto mb-4 opacity-20" />
          <p>Enter a search query to find documents</p>
        </div>
      )}
    </div>
  )
}
