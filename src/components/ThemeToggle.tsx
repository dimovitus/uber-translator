import type { Theme } from '../hooks/useTheme'

interface ThemeToggleProps {
  theme: Theme
  onCycle: () => void
}

const labels: Record<Theme, string> = {
  system: 'Системная',
  light: 'Светлая',
  dark: 'Тёмная',
}

const icons: Record<Theme, string> = {
  system: '💻',
  light: '☀️',
  dark: '🌙',
}

export function ThemeToggle({ theme, onCycle }: ThemeToggleProps) {
  return (
    <button
      type="button"
      onClick={onCycle}
      className="flex items-center gap-2 rounded-xl border border-border bg-surface px-3 py-2 text-sm font-medium text-foreground shadow-sm transition hover:bg-surface-hover"
      title="Переключить тему"
    >
      <span>{icons[theme]}</span>
      <span className="hidden sm:inline">{labels[theme]}</span>
    </button>
  )
}
