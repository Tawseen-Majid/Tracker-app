import { useQuery, useQueryClient } from '@tanstack/react-query'
import { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { Badge, Button, EmptyState, Spinner } from '../../../shared/ui'
import { listProjects } from '../api'
import { CreateProjectModal } from '../components/CreateProjectModal'

export default function ProjectsPage() {
  const nav = useNavigate()
  const qc = useQueryClient()
  const [creating, setCreating] = useState(false)
  const { data, isLoading } = useQuery({ queryKey: ['projects'], queryFn: listProjects })

  return (
    <div className="stack">
      <div className="row between">
        <h1>Projects</h1>
        <Button onClick={() => setCreating(true)}>New project</Button>
      </div>
      {isLoading && <Spinner />}
      {data && data.length === 0 && (
        <EmptyState title="No projects yet">Create one to start tracking tickets.</EmptyState>
      )}
      {data && data.length > 0 && (
        <table>
          <thead>
            <tr>
              <th>Key</th>
              <th>Name</th>
              <th>My role</th>
            </tr>
          </thead>
          <tbody>
            {data.map((p) => (
              <tr key={p.id}>
                <td>{p.key}</td>
                <td>
                  <Link to={`/projects/${p.id}/tickets`}>{p.name}</Link>
                </td>
                <td>
                  <Badge>{p.my_role}</Badge>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
      {creating && (
        <CreateProjectModal
          onClose={() => setCreating(false)}
          onCreated={(id) => {
            qc.invalidateQueries({ queryKey: ['projects'] })
            nav(`/projects/${id}/tickets`)
          }}
        />
      )}
    </div>
  )
}
