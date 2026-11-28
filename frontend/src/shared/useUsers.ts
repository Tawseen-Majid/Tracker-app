import { useQuery } from '@tanstack/react-query'
import { http } from '../app/http'
import type { User } from './types'

/** Fetches users by id (GET /users?ids=) and returns a lookup map. */
export function useUsers(ids: (number | null | undefined)[]) {
  const unique = [...new Set(ids.filter((x): x is number => typeof x === 'number'))].sort(
    (a, b) => a - b,
  )
  const q = useQuery({
    queryKey: ['users', unique.join(',')],
    enabled: unique.length > 0,
    queryFn: async () =>
      (await http.get<User[]>('/users', { params: { ids: unique.join(',') } })).data,
  })
  const map = new Map<number, User>((q.data ?? []).map((u) => [u.id, u]))
  return {
    users: map,
    nameOf: (id?: number | null) => (id ? (map.get(id)?.name ?? `User ${id}`) : ''),
  }
}
