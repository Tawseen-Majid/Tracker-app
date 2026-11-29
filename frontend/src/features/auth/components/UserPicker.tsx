import { useQuery } from '@tanstack/react-query'
import { http } from '../../../app/http'
import type { User } from '../../../shared/types'

type Props = {
  value: number | null
  onChange: (userId: number | null) => void
  /** When set, only members of that project are offered. */
  projectId?: number | string
  allowEmpty?: boolean
  label?: string
  disabled?: boolean
}

export function UserPicker({
  value,
  onChange,
  projectId,
  allowEmpty = true,
  label = 'User',
  disabled,
}: Props) {
  const { data: users = [] } = useQuery({
    queryKey: ['user-picker', projectId ?? 'all'],
    queryFn: async (): Promise<User[]> => {
      if (projectId !== undefined) {
        const members = (await http.get<{ user_id: number }[]>(`/projects/${projectId}/members`))
          .data
        if (!members.length) return []
        const ids = members.map((m) => m.user_id).join(',')
        return (await http.get<User[]>('/users', { params: { ids } })).data
      }
      return (await http.get<User[]>('/users', { params: { q: '' } })).data
    },
  })
  return (
    <select
      className="plain"
      aria-label={label}
      value={value ?? ''}
      disabled={disabled}
      onChange={(e) => onChange(e.target.value ? Number(e.target.value) : null)}
    >
      {allowEmpty && <option value="">Unassigned</option>}
      {!allowEmpty && value === null && <option value="">Select a user…</option>}
      {users.map((u) => (
        <option key={u.id} value={u.id}>
          {u.name} ({u.email})
        </option>
      ))}
    </select>
  )
}
