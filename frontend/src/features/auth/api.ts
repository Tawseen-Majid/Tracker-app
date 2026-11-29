import { http, setToken } from '../../app/http'
import type { User } from '../../shared/types'

export type Credentials = { email: string; password: string }

export async function login(c: Credentials): Promise<User> {
  const { data } = await http.post('/auth/login', c)
  setToken(data.access_token)
  return data.user
}

export async function register(b: Credentials & { name: string }): Promise<void> {
  await http.post('/auth/register', b)
}

export const getMe = async () => (await http.get<User>('/users/me')).data

export const updateMe = async (b: { name?: string; password?: string; old_password?: string }) =>
  (await http.patch<User>('/users/me', b)).data

export const searchUsers = async (q: string) =>
  (await http.get<User[]>('/users', { params: { q } })).data
