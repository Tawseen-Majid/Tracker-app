import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useState } from 'react'
import { getErrorMessage } from '../../../shared/errors'
import { Button, TextArea, useToast } from '../../../shared/ui'
import { useUsers } from '../../../shared/useUsers'
import { describe } from '../activityText'
import {
  addComment,
  deleteComment,
  editComment,
  getMe,
  getProject,
  listComments,
  ticketActivity,
} from '../api'

export function TicketExtras({ ticketId, projectId }: { ticketId: number; projectId: number }) {
  const qc = useQueryClient()
  const { toast } = useToast()
  const [body, setBody] = useState('')
  const [editing, setEditing] = useState<{ id: number; body: string } | null>(null)

  const me = useQuery({ queryKey: ['me'], queryFn: getMe })
  const project = useQuery({
    queryKey: ['project', String(projectId)],
    queryFn: () => getProject(projectId),
  })
  const comments = useQuery({
    queryKey: ['comments', ticketId],
    queryFn: () => listComments(ticketId),
  })
  const activity = useQuery({
    queryKey: ['activity', ticketId],
    queryFn: () => ticketActivity(ticketId),
  })
  const { nameOf } = useUsers([
    ...(comments.data ?? []).map((c) => c.author_id),
    ...(activity.data ?? []).flatMap((a) => [a.actor_id, a.payload.assignee_id, a.payload.user_id]),
  ])

  const role = project.data?.my_role
  const canWrite = role === 'member' || role === 'admin'
  const refresh = () => {
    qc.invalidateQueries({ queryKey: ['comments', ticketId] })
    qc.invalidateQueries({ queryKey: ['activity', ticketId] })
  }
  const run = useMutation({
    mutationFn: (fn: () => Promise<unknown>) => fn(),
    onSuccess: refresh,
    onError: (e) => toast(getErrorMessage(e), 'error'),
  })

  return (
    <div className="stack">
      <section className="card stack">
        <h2>Comments</h2>
        {comments.data?.length === 0 && <div className="muted">No comments yet.</div>}
        {comments.data?.map((c) => (
          <div key={c.id} className="comment">
            <div className="muted">
              {nameOf(c.author_id)} · {new Date(c.created_at).toLocaleString()}
              {c.edited_at && ' (edited)'}
            </div>
            {editing?.id === c.id ? (
              <div className="stack">
                <TextArea
                  aria-label="Edit comment"
                  value={editing.body}
                  onChange={(e) => setEditing({ id: c.id, body: e.target.value })}
                />
                <div className="row">
                  <Button
                    onClick={() =>
                      run.mutate(async () => {
                        await editComment(c.id, editing.body)
                        setEditing(null)
                      })
                    }
                  >
                    Save comment
                  </Button>
                  <Button variant="secondary" onClick={() => setEditing(null)}>
                    Cancel
                  </Button>
                </div>
              </div>
            ) : (
              <div>{c.body}</div>
            )}
            {editing?.id !== c.id && (
              <div className="row">
                {c.author_id === me.data?.id && (
                  <Button variant="link" onClick={() => setEditing({ id: c.id, body: c.body })}>
                    Edit
                  </Button>
                )}
                {(c.author_id === me.data?.id || role === 'admin') && (
                  <Button variant="link" onClick={() => run.mutate(() => deleteComment(c.id))}>
                    Delete
                  </Button>
                )}
              </div>
            )}
          </div>
        ))}
        {canWrite && (
          <form
            className="stack"
            onSubmit={(e) => {
              e.preventDefault()
              if (!body.trim()) return
              run.mutate(async () => {
                await addComment(ticketId, body)
                setBody('')
              })
            }}
          >
            <TextArea
              label="Add a comment"
              value={body}
              onChange={(e) => setBody(e.target.value)}
            />
            <Button>Comment</Button>
          </form>
        )}
      </section>

      <section className="card stack">
        <h2>Activity</h2>
        <ul className="timeline">
          {activity.data?.map((a) => (
            <li key={a.id}>
              {describe(a, nameOf)}{' '}
              <span className="muted">· {new Date(a.created_at).toLocaleString()}</span>
            </li>
          ))}
        </ul>
      </section>
    </div>
  )
}
