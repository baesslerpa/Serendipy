// Search types
export interface SearchFilters {
  file_types?: string[]
  date_from?: string
  date_to?: string
  language?: string
}

export interface SearchRequest {
  query: string
  top_k?: number
  search_type?: 'semantic' | 'keyword' | 'hybrid'
  rerank?: boolean
  filters?: SearchFilters
  include_context?: boolean
}

export interface SearchResult {
  chunk_id: string
  document_id: string
  file_name: string
  file_path: string
  content: string
  context_before?: string
  context_after?: string
  score: number
  semantic_score?: number
  bm25_score?: number
  rerank_score?: number
  page_number?: number
  section_header?: string
  highlights?: string[]
}

export interface SearchResponse {
  query: string
  total_results: number
  took_ms: number
  results: SearchResult[]
}

// Document types
export interface DocumentInfo {
  document_id: string
  file_name: string
  file_path: string
  file_type: string
  page_count: number
  chunk_count: number
  title?: string
  author?: string
  language?: string
  indexed_at?: string
}

// Index types
export interface IndexRequest {
  paths: string[]
  recursive?: boolean
  force_reindex?: boolean
}

export interface IndexProgress {
  total_files: number
  processed: number
  failed: number
  current_file?: string
}

export interface IndexStatus {
  job_id: string
  status: 'queued' | 'processing' | 'completed' | 'failed'
  progress: IndexProgress
  errors?: Array<{ file: string; error: string }>
}

// Stats types
export interface Stats {
  total_documents: number
  total_chunks: number
  index_size_mb: number
  file_types: Record<string, number>
  languages: Record<string, number>
  last_indexed?: string
  embedding_model: string
  chroma_version: string
}

export interface HealthStatus {
  status: 'healthy' | 'degraded' | 'unhealthy'
  components: Record<string, string>
}
