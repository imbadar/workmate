import { createContext, useCallback, useContext, useEffect, useMemo, useState } from 'react'
import { api, setUnauthorizedHandler, tokenStore } from '../api/client'

const AuthContext = createContext(null)

export const homePath = (role) => `/${role}`

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null)
  const [loading, setLoading] = useState(Boolean(tokenStore.get())) // checking a saved login

  const logout = useCallback(() => {
    tokenStore.clear()
    setUser(null)
  }, [])

  // When the server says the token is no longer valid, log out everywhere
  useEffect(() => { setUnauthorizedHandler(logout) }, [logout])

  // On first load, check a saved token with the server
  useEffect(() => {
    if (!tokenStore.get()) return
    api.get('/auth/me')
      .then((json) => setUser(json.data))
      .catch(() => tokenStore.clear())
      .finally(() => setLoading(false))
  }, [])

  const startSession = (json) => {
    tokenStore.set(json.data.token)
    setUser(json.data.user)
    return json.data.user
  }

  const value = useMemo(() => ({
    user,
    loading,
    login: async (email, password) => startSession(await api.post('/auth/login', { email, password })),
    register: async (payload) => startSession(await api.post('/auth/register', payload)),
    refreshUser: async () => setUser((await api.get('/auth/me')).data), // e.g. after a payment
    logout,
  }), [user, loading, logout])

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}

export const useAuth = () => useContext(AuthContext)
