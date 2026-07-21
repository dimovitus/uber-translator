import { useCallback, useEffect, useState } from 'react'

export interface HistoryEntry {
  id: string
  sourceText: string
  translatedText: string
  sourceLang: string
  targetLang: string
  timestamp: number
}

const STORAGE_KEY = 'uber-translator-history'
const MAX_ENTRIES = 20

function loadHistory(): HistoryEntry[] {
  try {
    const raw = localStorage.getItem(STORAGE_KEY)
    if (!raw) return []
    const parsed = JSON.parse(raw) as HistoryEntry[]
    return Array.isArray(parsed) ? parsed : []
  } catch {
    return []
  }
}

export function useHistory() {
  const [entries, setEntries] = useState<HistoryEntry[]>(() => loadHistory())

  useEffect(() => {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(entries))
  }, [entries])

  const addEntry = useCallback(
    (entry: Omit<HistoryEntry, 'id' | 'timestamp'>) => {
      const newEntry: HistoryEntry = {
        ...entry,
        id: crypto.randomUUID(),
        timestamp: Date.now(),
      }

      setEntries((prev) => {
        const duplicate = prev.find(
          (e) =>
            e.sourceText === entry.sourceText &&
            e.translatedText === entry.translatedText &&
            e.sourceLang === entry.sourceLang &&
            e.targetLang === entry.targetLang,
        )
        if (duplicate) {
          return [duplicate, ...prev.filter((e) => e.id !== duplicate.id)].slice(0, MAX_ENTRIES)
        }
        return [newEntry, ...prev].slice(0, MAX_ENTRIES)
      })
    },
    [],
  )

  const clearHistory = useCallback(() => {
    setEntries([])
  }, [])

  return { entries, addEntry, clearHistory }
}
