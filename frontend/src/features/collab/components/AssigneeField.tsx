import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { getErrorMessage } from '../../../shared/errors'
import { Slot } from '../../../shared/slots'
import { Avatar, Spinner, useToast } from '../../../shared/ui'
import { useUsers } from '../../../shared/useUsers'
import { getAssignee, setAssignee } from '../api'

/**
 * Registered in slot ticket-assignee-field: assign or unassign a ticket. Tickets renders it on the
 * ticket page; the picker itself comes from Auth through the user-picker slot.
 */
export function AssigneeField({
  ticketId,
  projectId,
  disabled,
}: {
  ticketId: number
  projectId: number
  disabled?: boolean
}) {
  const qc = useQueryClient()
  const { toast } = useToast()
  const assignee = useQuery({
    queryKey: ['assignee', ticketId],
    queryFn: () => getAssignee(ticketId),
  })
  const current = assignee.data?.assignee_id ?? null
  const { nameOf } = useUsers([current])
  const change = useMutation({
    mutationFn: (userId: number | null) => setAssignee(ticketId, userId),
    onSuccess: (_, userId) => {
      toast(userId === null ? 'Ticket unassigned' : 'Assignee updated')
      qc.invalidateQueries({ queryKey: ['assignee', ticketId] })
      qc.invalidateQueries({ queryKey: ['activity', ticketId] })
      qc.invalidateQueries({ queryKey: ['project-assignees'] })
      qc.invalidateQueries({ queryKey: ['my-assigned'] })
    },
    onError: (e) => toast(getErrorMessage(e), 'error'),
  })

  if (assignee.isLoading) return <Spinner />
  return (
    <div className="assignee-field">
      {current !== null && <Avatar name={nameOf(current)} size={32} />}
      <Slot
        name="user-picker"
        projectId={projectId}
        value={current}
        label="Assignee"
        disabled={disabled || change.isPending}
        onChange={(uid: number | null) => change.mutate(uid)}
      />
    </div>
  )
}
