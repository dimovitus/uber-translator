import { getLanguageByCode } from '../lib/languages'
import type { HistoryEntry } from '../hooks/useHistory'

interface HistoryPanelProps {
  entries: HistoryEntry[]
  onSelect: (entry: HistoryEntry) => void
  onClear: () => void
  open: boolean
  onClose: () => void
}

function formatTime(timestamp: number): string {
  return new Intl.DateTimeFormat('ru-RU', {
    hour: '2-digit',
    minute: '2-digit',
    day: 'numeric',
    month: 'short',
  }).format(new Date(timestamp))
}

export function HistoryPanel({ entries, onSelect, onClear, open, onClose }: HistoryPanelProps) {
  return (
    <>
      <aside
        className={`fixed inset-y-0 right-0 z-10 w-80 transform border-l border-border bg-surface shadow-2xl transition-transform duration-300 lg:static lg:translate-x-0 lg:shadow-none ${
          open ? 'translate-x-0' : 'translate-x-full lg:translate-x-0'
        }`}
      >
        <div className="flex h-full flex-col">
          <div className="flex items-center justify-between border-b border-border px-4 py-4">
            <h2 className="text-lg font-semibold">История</h2>
            {entries.length > 0 && (
              <button
                type="button"
                onClick={onClear}
                className="text-xs font-medium text-muted transition hover:text-error"
              >
                Очистить
              </button>
            )}
          </div>

          <div className="flex-1 overflow-y-auto p-3">
            {entries.length === 0 ? (
              <p className="px-2 py-8 text-center text-sm text-muted">
                Здесь появятся ваши последние переводы
              </p>
            ) : (
              <ul className="space-y-2">
                {entries.map((entry) => {
                  const source = getLanguageByCode(entry.sourceLang)
                  const target = getLanguageByCode(entry.targetLang)
                  return (
                    <li key={entry.id}>
                      <button
                        type="button"
                        onClick={() => onSelect(entry)}
                        className="w-full rounded-xl border border-border bg-background p-3 text-left transition hover:border-accent/40 hover:bg-surface-hover"
                      >
                        <div className="mb-1 flex items-center justify-between text-xs text-muted">
                          <span>
                            {source?.flag} {source?.name ?? entry.sourceLang} → {target?.flag}{' '}
                            {target?.name ?? entry.targetLang}
                          </span>
                          <span>{formatTime(entry.timestamp)}</span>
                        </div>
                        <p className="line-clamp-2 text-sm text-foreground">{entry.sourceText}</p>
                        <p className="mt-1 line-clamp-2 text-sm text-muted">{entry.translatedText}</p>
                      </button>
                    </li>
                  )
                })}
              </ul>
            )}
          </div>
        </div>
      </aside>

      {open && (
        <button
          type="button"
          aria-label="Закрыть историю"
          onClick={onClose}
          className="fixed inset-0 z-[5] bg-black/30 lg:hidden"
        />
      )}
    </>
  )
}
