import { createContext, useContext, useEffect, useState } from 'react'
import { useQuery, useQueryClient } from '@tanstack/react-query'
import * as authApi from '../api/auth.js'
import { tokenStore } from '../api/client.js'

const AuthContext = createContext(null)

// Holds the token and the current user, and shares them with every component.
export function AuthProvider({ children }) {
  const queryClient = useQueryClient()
  const [token, setToken] = useState(() => tokenStore.get())

  const me = useQuery({
    queryKey: ['me'],
    queryFn: authApi.fetchMe,
    enabled: Boolean(token),
    staleTime: Infinity,
    retry: (failures, error) => error.status !== 401 && failures < 2,
  })

  function startSession({ access_token }) {
    queryClient.clear()
    tokenStore.set(access_token)
    setToken(access_token)
  }

  function logout() {
    tokenStore.clear()
    setToken(null)
    // Forget cached data, so the next user on this browser cannot see it.
    queryClient.clear()
  }

  const tokenRejected = me.error?.status === 401
  useEffect(() => {
    if (tokenRejected) logout()
  }, [tokenRejected])

  const value = {
    user: token ? me.data : undefined,
    isLoggedIn: Boolean(token),
    error: me.error,
    retry: me.refetch,
    signup: async (details) => startSession(await authApi.signup(details)),
    login: async (details) => startSession(await authApi.login(details)),
    logout,
  }

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}

export const useAuth = () => useContext(AuthContext)
