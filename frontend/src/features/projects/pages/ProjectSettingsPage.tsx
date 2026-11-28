import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useEffect, useState } from 'react'
import { useNavigate, useParams } from 'react-router-dom'
import { getErrorMessage } from '../../../shared/errors'
import { Slot } from '../../../shared/slots'
import type { Role } from '../../../shared/types'
import { Button, Input, Select, Spinner, TextArea, useToast } from '../../../shared/ui'
import { useUsers } from '../../../shared/useUsers'
import {
  addMember,
  changeRole,
  deleteProject,
  getProject,
  listMembers,
  removeMember,
  updateProject,
} from '../api'

const ROLES: Role[] = ['viewer', 'member', 'admin']

export default function ProjectSettingsPage() {
  const { id = '' } = useParams()
  const nav = useNavigate()
  const qc = useQueryClient()
  const { toast } = useToast()
  const project = useQuery({ queryKey: ['project', id], queryFn: () => getProject(id) })
  const members = useQuery({ queryKey: ['members', id], queryFn: () => listMembers(id) })
  const { nameOf } = useUsers((members.data ?? []).map((m) => m.user_id))
  const [name, setName] = useState('')
  const [description, setDescription] = useState('')
  const [newUser, setNewUser] = useState<number | null>(null)
  const [newRole, setNewRole] = useState<Role>('member')
  const isAdmin = project.data?.my_role === 'admin'

  useEffect(() => {
    if (project.data) {
      setName(project.data.name)
      setDescription(project.data.description)
    }
  }, [project.data])

  const run = useMutation({
    mutationFn: (fn: () => Promise<unknown>) => fn(),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['members', id] })
      qc.invalidateQueries({ queryKey: ['project', id] })
      qc.invalidateQueries({ queryKey: ['projects'] })
      qc.invalidateQueries({ queryKey: ['layout-project', id] })
    },
    onError: (e) => toast(getErrorMessage(e), 'error'),
  })

  if (project.isLoading || !project.data) return <Spinner />

  return (
    <div className="stack">
      <section className="card stack">
        <h2>Details</h2>
        <Input
          label="Name"
          value={name}
          disabled={!isAdmin}
          onChange={(e) => setName(e.target.value)}
        />
        <TextArea
          label="Description"
          value={description}
          disabled={!isAdmin}
          onChange={(e) => setDescription(e.target.value)}
        />
        {isAdmin && (
          <div className="row">
            <Button
              onClick={() =>
                run.mutate(async () => {
                  await updateProject(id, { name, description })
                  toast('Project saved')
                })
              }
            >
              Save
            </Button>
            <Button
              variant="danger"
              onClick={() =>
                run.mutate(async () => {
                  if (!window.confirm('Delete this project and its team?')) return
                  await deleteProject(id)
                  nav('/projects')
                })
              }
            >
              Delete project
            </Button>
          </div>
        )}
      </section>

      <section className="card stack">
        <h2>Members</h2>
        <table>
          <thead>
            <tr>
              <th>Name</th>
              <th>Role</th>
              <th />
            </tr>
          </thead>
          <tbody>
            {(members.data ?? []).map((m) => (
              <tr key={m.user_id}>
                <td>{nameOf(m.user_id)}</td>
                <td>
                  <select
                    className="plain"
                    aria-label={`Role of ${nameOf(m.user_id)}`}
                    value={m.role}
                    disabled={!isAdmin}
                    onChange={(e) => {
                      const role = e.target.value as Role // read now: the select is controlled
                      run.mutate(() => changeRole(id, m.user_id, role))
                    }}
                  >
                    {ROLES.map((r) => (
                      <option key={r}>{r}</option>
                    ))}
                  </select>
                </td>
                <td>
                  {isAdmin && (
                    <Button
                      variant="secondary"
                      aria-label={`Remove ${nameOf(m.user_id)}`}
                      onClick={() => run.mutate(() => removeMember(id, m.user_id))}
                    >
                      Remove
                    </Button>
                  )}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
        {isAdmin && (
          <div className="row">
            <Slot
              name="user-picker"
              value={newUser}
              onChange={setNewUser}
              allowEmpty={false}
              label="New member"
            />
            <Select
              aria-label="New member role"
              value={newRole}
              onChange={(e) => setNewRole(e.target.value as Role)}
            >
              {ROLES.map((r) => (
                <option key={r}>{r}</option>
              ))}
            </Select>
            <Button
              disabled={newUser === null}
              onClick={() =>
                run.mutate(async () => {
                  await addMember(id, newUser!, newRole)
                  setNewUser(null)
                })
              }
            >
              Add member
            </Button>
          </div>
        )}
      </section>
    </div>
  )
}
