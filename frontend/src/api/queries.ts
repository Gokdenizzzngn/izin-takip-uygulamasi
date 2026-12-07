import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { api, type RequestKind } from './endpoints'
import type { RequestStatus, Scope } from './types'

/** Query keys share prefixes so one invalidation refreshes every dependent view. */
export const keys = {
  balance: ['balance'] as const,
  requests: ['requests'] as const,
  leave: (scope: Scope, status?: RequestStatus) => ['requests', 'leave', scope, status] as const,
  advance: (scope: Scope, status?: RequestStatus) =>
    ['requests', 'advance', scope, status] as const,
  team: ['team'] as const,
  dashboard: ['dashboard'] as const,
  users: ['users'] as const,
  userBalance: (id: number) => ['users', id, 'balance'] as const,
  adjustments: (id: number) => ['users', id, 'adjustments'] as const,
  holidays: (year?: number) => ['holidays', year] as const,
}

export const useMyBalance = () => useQuery({ queryKey: keys.balance, queryFn: api.myBalance })

export const useLeaveRequests = (scope: Scope, status?: RequestStatus) =>
  useQuery({ queryKey: keys.leave(scope, status), queryFn: () => api.leaveRequests(scope, status) })

export const useAdvanceRequests = (scope: Scope, status?: RequestStatus) =>
  useQuery({
    queryKey: keys.advance(scope, status),
    queryFn: () => api.advanceRequests(scope, status),
  })

export const useTeam = () => useQuery({ queryKey: keys.team, queryFn: api.team })
export const useDashboard = () => useQuery({ queryKey: keys.dashboard, queryFn: api.dashboard })

/** Anything that changes a request can change lists, balances, the team table and the dashboard. */
function useInvalidateRequests() {
  const qc = useQueryClient()
  return () =>
    Promise.all(
      [keys.requests, keys.balance, keys.team, keys.dashboard, keys.users].map((queryKey) =>
        qc.invalidateQueries({ queryKey }),
      ),
    )
}

export function useDecide() {
  const invalidate = useInvalidateRequests()
  return useMutation({
    mutationFn: (v: { kind: RequestKind; id: number; approve: boolean; note: string | null }) =>
      api.decide(v.kind, v.id, v.approve, v.note),
    onSuccess: invalidate,
  })
}

export function useCancel() {
  const invalidate = useInvalidateRequests()
  return useMutation({
    mutationFn: (v: { kind: RequestKind; id: number }) => api.cancel(v.kind, v.id),
    onSuccess: invalidate,
  })
}

export function useCreateLeave() {
  const invalidate = useInvalidateRequests()
  return useMutation({ mutationFn: api.createLeave, onSuccess: invalidate })
}

export function useCreateAdvance() {
  const invalidate = useInvalidateRequests()
  return useMutation({ mutationFn: api.createAdvance, onSuccess: invalidate })
}

export function useAdminMutation<A, R>(fn: (args: A) => Promise<R>) {
  const invalidate = useInvalidateRequests()
  const qc = useQueryClient()
  return useMutation({
    mutationFn: fn,
    onSuccess: () => Promise.all([invalidate(), qc.invalidateQueries({ queryKey: ['holidays'] })]),
  })
}
