// Light / Dark / System dropdown.
import React, { useState } from 'react'
import { Moon, Sun, Monitor } from 'lucide-react'
import { useTheme, type ThemeMode } from './ThemeContext'

const OPTIONS: { mode: ThemeMode; label: string; Icon: typeof Sun }[] = [
  { mode: 'light', label: 'Light', Icon: Sun },
  { mode: 'dark', label: 'Dark', Icon: Moon },
  { mode: 'system', label: 'System', Icon: Monitor },
]

const ThemeToggle: React.FC = () => {
  const { theme, setTheme, colors } = useTheme()
  const [open, setOpen] = useState(false)
  const Current = OPTIONS.find((o) => o.mode === theme)!.Icon

  return (
    <div style={{ position: 'relative', display: 'inline-block' }}>
      <button
        aria-label="Change theme"
        onClick={() => setOpen(!open)}
        style={{
          width: 40, height: 40, borderRadius: 12, cursor: 'pointer',
          border: `2px solid ${colors.border}`, background: colors.surface, color: colors.text,
        }}
      >
        <Current size={20} />
      </button>
      {open && (
        <div
          style={{
            position: 'absolute', top: '100%', right: 0, marginTop: 8, minWidth: 140, zIndex: 1100,
            background: colors.surface, border: `1px solid ${colors.border}`, borderRadius: 12,
            boxShadow: `0 8px 25px ${colors.shadow}`, overflow: 'hidden',
          }}
        >
          {OPTIONS.map(({ mode, label, Icon }) => (
            <div
              key={mode}
              onClick={() => { setTheme(mode); setOpen(false) }}
              style={{
                display: 'flex', alignItems: 'center', gap: 8, padding: '12px 16px', cursor: 'pointer',
                color: theme === mode ? colors.primary : colors.text,
                background: theme === mode ? colors.primaryLight : colors.surface,
              }}
            >
              <Icon size={16} /> {label}
            </div>
          ))}
        </div>
      )}
    </div>
  )
}

export default ThemeToggle
