// Palettes + themed style factory. The only place with colour values.
import type { CSSProperties } from 'react'
import type { ThemeColors } from './ThemeContext'

export const lightColors: ThemeColors = {
  background: '#f0f2f5', surface: '#ffffff', surfaceSecondary: '#f8f9fa',
  text: '#1a202c', textSecondary: '#4a5568', textTertiary: '#a0aec0',
  primary: '#4f46e5', primaryHover: '#4338ca', primaryLight: 'rgba(79, 70, 229, 0.1)',
  secondary: '#0891b2', success: '#10b981', warning: '#f59e0b', error: '#ef4444', info: '#3b82f6',
  hover: '#f8f9fa', focus: 'rgba(79, 70, 229, 0.2)', border: '#e2e8f0', borderLight: '#f1f5f9',
  shadow: 'rgba(0, 0, 0, 0.05)', overlay: 'rgba(0, 0, 0, 0.5)',
}

export const darkColors: ThemeColors = {
  background: '#111827', surface: '#1f2937', surfaceSecondary: '#374151',
  text: '#f9fafb', textSecondary: '#d1d5db', textTertiary: '#9ca3af',
  primary: '#818cf8', primaryHover: '#a78bfa', primaryLight: 'rgba(129, 140, 248, 0.1)',
  secondary: '#22d3ee', success: '#34d399', warning: '#fbbf24', error: '#f87171', info: '#60a5fa',
  hover: '#374151', focus: 'rgba(129, 140, 248, 0.2)', border: '#374151', borderLight: '#4b5563',
  shadow: 'rgba(0, 0, 0, 0.2)', overlay: 'rgba(0, 0, 0, 0.7)',
}

// Screens call this once: const styles = createThemedStyles(colors, isDark)
export const createThemedStyles = (colors: ThemeColors, isDark: boolean) => ({
  pageContainer: { background: colors.background, minHeight: '100vh', padding: '20px' } as CSSProperties,
  card: {
    background: colors.surface, border: `1px solid ${colors.border}`, borderRadius: '16px',
    padding: '24px', boxShadow: `0 10px 30px ${colors.shadow}`,
  } as CSSProperties,
  title: { fontSize: '28px', fontWeight: 700, color: colors.text } as CSSProperties,
  label: { fontSize: '14px', fontWeight: 500, color: colors.textSecondary } as CSSProperties,
  button: {
    background: colors.primary, color: '#fff', border: 'none', borderRadius: '10px',
    padding: '10px 16px', cursor: 'pointer',
  } as CSSProperties,
  // isDark is for the few cases a colour token cannot express (e.g. image filters).
  imageFilter: (isDark ? 'brightness(0.85)' : 'none') as string,
})
