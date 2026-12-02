// How a screen loads the theme: isDark + colors -> themed styles. No hex values in screens.
import React from 'react'
import { useTheme } from './ThemeContext'
import { createThemedStyles } from './styles'
import ThemeToggle from './ThemeToggle'

export default function ExamplePage() {
  const { colors, isDark } = useTheme()
  const styles = createThemedStyles(colors, isDark)
  return (
    <div style={styles.pageContainer}>
      <div style={styles.card}>
        <h1 style={styles.title}>Example</h1>
        <ThemeToggle />
      </div>
    </div>
  )
}
