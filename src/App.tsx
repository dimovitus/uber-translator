import { useCallback, useState } from 'react'
import { Header } from './components/Header'
import { HistoryPanel } from './components/HistoryPanel'
import { ThemeToggle } from './components/ThemeToggle'
import { TranslatorPanel } from './components/TranslatorPanel'
import { useHistory } from './hooks/useHistory'
import { useTheme } from './hooks/useTheme'
import { useTranslation } from './hooks/useTranslation'
import type { HistoryEntry } from './hooks/useHistory'

export default function App() {
  const { theme, cycleTheme } = useTheme()
  const { status, error, detectedLanguage, translate } = useTranslation()
  const { entries, addEntry, clearHistory } = useHistory()
  const [historyOpen, setHistoryOpen] = useState(false)
  const [restoreEntry, setRestoreEntry] = useState<HistoryEntry | null>(null)

  const handleHistorySelect = useCallback((entry: HistoryEntry) => {
    setRestoreEntry(entry)
    setHistoryOpen(false)
  }, [])

  return (
    <div className="min-h-screen bg-background text-foreground">
      <div className="mx-auto flex min-h-screen max-w-7xl">
        <main className="flex flex-1 flex-col px-4 py-8 sm:px-6 lg:px-8">
          <div className="mb-6 flex items-center justify-end gap-2">
            <ThemeToggle theme={theme} onCycle={cycleTheme} />
            <button
              type="button"
              onClick={() => setHistoryOpen((v) => !v)}
              className="rounded-xl border border-border bg-surface px-3 py-2 text-sm font-medium shadow-sm transition hover:bg-surface-hover lg:hidden"
            >
              {historyOpen ? '✕ Закрыть' : `📜 История (${entries.length})`}
            </button>
          </div>

          <Header />

          <TranslatorPanel
            status={status}
            error={error}
            detectedLanguage={detectedLanguage}
            onTranslate={translate}
            onSaveHistory={addEntry}
            restoreEntry={restoreEntry}
            onRestoreHandled={() => setRestoreEntry(null)}
          />
        </main>

        <HistoryPanel
          entries={entries}
          onSelect={handleHistorySelect}
          onClear={clearHistory}
          open={historyOpen}
          onClose={() => setHistoryOpen(false)}
        />
      </div>
    </div>
  )
}
