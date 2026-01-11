import { useState, useCallback } from 'react'
import { useQuery } from '@tanstack/react-query'
import { search as searchApi } from '@/lib/api'
import type { SearchRequest, SearchResponse } from '@/types'

export function useSearch() {
  const [searchRequest, setSearchRequest] = useState<SearchRequest | null>(null)

  const { data, isLoading, error, refetch } = useQuery<SearchResponse>({
    queryKey: ['search', searchRequest],
    queryFn: () => searchApi(searchRequest!),
    enabled: !!searchRequest?.query,
  })

  const search = useCallback((request: SearchRequest) => {
    setSearchRequest(request)
  }, [])

  const reset = useCallback(() => {
    setSearchRequest(null)
  }, [])

  return {
    results: data,
    isLoading,
    error,
    search,
    reset,
    refetch,
  }
}
