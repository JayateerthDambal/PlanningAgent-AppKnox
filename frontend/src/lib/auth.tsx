"use client"

import { createContext, useContext, useState, useEffect, ReactNode } from "react"

// The one hardcoded account — keeping it simple as asked
export const DEFAULT_CREDENTIALS = {
  email: "planner@appknox.com",
  password: "plan123",
}

interface AuthUser {
  email: string
  name: string
}

interface AuthContextValue {
  user: AuthUser | null
  login: (email: string, password: string) => Promise<void>
  logout: () => void
}

const AuthContext = createContext<AuthContextValue | null>(null)

const SESSION_KEY = "planner_session"

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<AuthUser | null>(null)

  useEffect(() => {
    const stored = sessionStorage.getItem(SESSION_KEY)
    if (stored) setUser(JSON.parse(stored))
  }, [])

  const login = async (email: string, password: string) => {
    if (
      email.trim().toLowerCase() !== DEFAULT_CREDENTIALS.email ||
      password !== DEFAULT_CREDENTIALS.password
    ) {
      throw new Error("Invalid credentials")
    }

    const authedUser: AuthUser = { email, name: "Planner" }
    sessionStorage.setItem(SESSION_KEY, JSON.stringify(authedUser))
    setUser(authedUser)
  }

  const logout = () => {
    sessionStorage.removeItem(SESSION_KEY)
    setUser(null)
  }

  return <AuthContext.Provider value={{ user, login, logout }}>{children}</AuthContext.Provider>
}

export function useAuth() {
  const ctx = useContext(AuthContext)
  if (!ctx) throw new Error("useAuth must be used inside AuthProvider")
  return ctx
}
