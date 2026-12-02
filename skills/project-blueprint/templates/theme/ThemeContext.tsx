// ThemeProvider + useTheme: light | dark | system, saved in localStorage.
import React, { createContext, useContext, useEffect, useState } from 'react'
import { lightColors, darkColors } from './styles'

export type ThemeMode = 'light' | 'dark' | 'system'

export interface ThemeColors {
  background: string; surface: string; surfaceSecondary: string
  text: string; textSecondary: string; textTertiary: string
  primary: string; primaryHover: string; primaryLight: string
  secondary: string; success: string; warning: string; error: string; info: string
  hover: string; focus: string; border: string; borderLight: string
  shadow: string; overlay: string
}

interface ThemeContextType {
  theme: ThemeMode
  isDark: boolean
  setTheme: (theme: ThemeMode) => void
  colors: ThemeColors
}

const ThemeContext = createContext<ThemeContextType | undefined>(undefined)
const STORAGE_KEY = 'theme'

export const ThemeProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [theme, setThemeState] = useState<ThemeMode>(
    () => (localStorage.getItem(STORAGE_KEY) as ThemeMode) || 'system',
  )
  const [isDark, setIsDark] = useState(false)

  useEffect(() => {
    const media = window.matchMedia('(prefers-color-scheme: dark)')
    const apply = () => {
      const dark = theme === 'system' ? media.matches : theme === 'dark'
      const palette = dark ? darkColors : lightColors
      setIsDark(dark)
      const root = document.documentElement
      Object.entries(palette).forEach(([key, value]) => root.style.setProperty(`--color-${key}`, value))
      root.style.background = palette.background
      root.style.color = palette.text
    }
    apply()
    if (theme !== 'system') return
    media.addEventListener('change', apply)
    return () => media.removeEventListener('change', apply)
  }, [theme])

  const setTheme = (next: ThemeMode) => {
    setThemeState(next)
    localStorage.setItem(STORAGE_KEY, next)
  }

  const colors = isDark ? darkColors : lightColors
  return <ThemeContext.Provider value={{ theme, isDark, setTheme, colors }}>{children}</ThemeContext.Provider>
}

export const useTheme = () => {
  const ctx = useContext(ThemeContext)
  if (!ctx) throw new Error('useTheme must be used within a ThemeProvider')
  return ctx
}
