import apiClient from './apiClient'
import type { SignInRequest, User } from '@/entities/types'

export const authService = {
  /** null when nobody is signed in */
  async getUser(): Promise<User | null> {
    const response = await apiClient.get<{ user: User | null }>('/auth/session')
    return response.data.user
  },

  async signIn(request: SignInRequest): Promise<User> {
    const response = await apiClient.post<{ user: User }>('/auth/session', request)
    return response.data.user
  },

  async signOut(): Promise<void> {
    await apiClient.delete('/auth/session')
  },
}
