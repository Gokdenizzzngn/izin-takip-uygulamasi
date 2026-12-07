import type { AnyRequest } from '../api/types'
/** Newest first across both request kinds. */
export function mergeRequests(...lists: (AnyRequest[] | undefined)[]): AnyRequest[] {
  return lists.flatMap((l) => l ?? []).sort((a, b) => b.created_at.localeCompare(a.created_at))
}
