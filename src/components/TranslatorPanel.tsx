import { useCallback, useEffect, useState } from 'react'
import { CopyButton } from './CopyButton'
import { LanguageSelect } from './LanguageSelect'
import { getLanguageByCode, getSourceLanguages, getTargetLanguages } from '../lib/languages'
import type { HistoryEntry } from '../hooks/useHistory'
import type { TranslationStatus } from '../hooks/useTranslation'

interface TranslatorPanelProps {
  status: TranslationStatus
  error: string | null
  detectedLanguage: string | null
  onTranslate: (
    sourceText: string,
    sourceLang: string,
    targetLang: string,
  ) => Promise<string | null>
  onSaveHistory: (entry: Omit<HistoryEntry, 'id' | 'timestamp'>) => void
  restoreEntry: HistoryEntry | null
  onRestoreHandled: () => void
}

export function TranslatorPanel({
  status,
  error,
  detectedLanguage,
  onTranslate,
  onSaveHistory,
  restoreEntry,
  onRestoreHandled,
}: TranslatorPanelProps) {
  const [sourceText, setSourceText] = useState('')
  const [translatedText, setTranslatedText] = useState('')
  const [sourceLang, setSourceLang] = useState('auto')
  const [targetLang, setTargetLang] = useState('en')

  useEffect(() => {
    if (!restoreEntry) return
    setSourceText(restoreEntry.sourceText)
    setTranslatedText(restoreEntry.translatedText)
    setSourceLang(restoreEntry.sourceLang)
    setTargetLang(restoreEntry.targetLang)
    onRestoreHandled()
  }, [restoreEntry, onRestoreHandled])

  const handleTranslate = useCallback(async () => {
    const result = await onTranslate(sourceText, sourceLang, targetLang)
    if (result !== null) {
      setTranslatedText(result)
      if (result && sourceText.trim()) {
        onSaveHistory({
          sourceText: sourceText.trim(),
          translatedText: result,
          sourceLang,
          targetLang,
        })
      }
    }
  }, [onTranslate, onSaveHistory, sourceText, sourceLang, targetLang])

  const handleSwap = () => {
    if (sourceLang === 'auto') {
      const detected = detectedLanguage ?? targetLang
      setSourceLang(targetLang)
      setTargetLang(detected === targetLang ? 'en' : detected)
    } else {
      setSourceLang(targetLang)
      setTargetLang(sourceLang)
    }
    setSourceText(translatedText)
    setTranslatedText(sourceText)
  }

  useEffect(() => {
    const handler = (e: KeyboardEvent) => {
      if (e.ctrlKey && e.key === 'Enter') {
        e.preventDefault()
        void handleTranslate()
      }
    }
    window.addEventListener('keydown', handler)
    return () => window.removeEventListener('keydown', handler)
  }, [handleTranslate])

  const detectedLabel = detectedLanguage
    ? getLanguageByCode(detectedLanguage)?.name ?? detectedLanguage
    : null

  return (
    <div className="flex flex-1 flex-col gap-4">
      <div className="flex flex-wrap items-end gap-3">
        <LanguageSelect
          label="Исходный язык"
          value={sourceLang}
          onChange={setSourceLang}
          languages={getSourceLanguages()}
        />

        <button
          type="button"
          onClick={handleSwap}
          className="mb-0.5 flex h-11 w-11 items-center justify-center rounded-xl border border-border bg-surface text-lg shadow-sm transition hover:bg-surface-hover hover:rotate-180 duration-300"
          title="Поменять языки"
        >
          ⇄
        </button>

        <LanguageSelect
          label="Целевой язык"
          value={targetLang}
          onChange={setTargetLang}
          languages={getTargetLanguages()}
        />

        <button
          type="button"
          onClick={() => void handleTranslate()}
          disabled={status === 'loading' || !sourceText.trim()}
          className="mb-0.5 ml-auto rounded-xl bg-accent px-6 py-2.5 text-sm font-semibold text-white shadow-md transition hover:bg-accent-hover disabled:cursor-not-allowed disabled:opacity-50"
        >
          {status === 'loading' ? 'Перевод…' : 'Перевести'}
        </button>
      </div>

      <p className="text-xs text-muted">
        Ctrl+Enter — быстрый перевод
        {sourceLang === 'auto' && detectedLabel && (
          <span className="ml-2">· Определён: {detectedLabel}</span>
        )}
      </p>

      <div className="grid flex-1 gap-4 lg:grid-cols-2">
        <div className="flex flex-col rounded-2xl border border-border bg-surface shadow-md">
          <div className="flex items-center justify-between border-b border-border px-4 py-2">
            <span className="text-sm font-medium text-muted">Исходный текст</span>
            <span className="text-xs text-muted">{sourceText.length} симв.</span>
          </div>
          <textarea
            value={sourceText}
            onChange={(e) => setSourceText(e.target.value)}
            placeholder="Введите или вставьте текст для перевода…"
            className="min-h-64 flex-1 resize-none bg-transparent px-4 py-3 text-base leading-relaxed text-foreground placeholder:text-muted/60 focus:outline-none"
          />
        </div>

        <div className="flex flex-col rounded-2xl border border-border bg-surface shadow-md">
          <div className="flex items-center justify-between border-b border-border px-4 py-2">
            <span className="text-sm font-medium text-muted">Перевод</span>
            <CopyButton text={translatedText} disabled={status === 'loading'} />
          </div>
          <div className="relative min-h-64 flex-1">
            {status === 'loading' && (
              <div className="absolute inset-0 flex items-center justify-center bg-surface/80">
                <div className="h-8 w-8 animate-spin rounded-full border-2 border-accent border-t-transparent" />
              </div>
            )}
            <textarea
              readOnly
              value={translatedText}
              placeholder="Здесь появится перевод…"
              className="min-h-64 w-full flex-1 resize-none bg-transparent px-4 py-3 text-base leading-relaxed text-foreground placeholder:text-muted/60 focus:outline-none"
            />
          </div>
        </div>
      </div>

      {error && (
        <div className="flex items-center justify-between rounded-xl border border-error/30 bg-error/10 px-4 py-3 text-sm text-error">
          <span>{error}</span>
          <button
            type="button"
            onClick={() => void handleTranslate()}
            className="ml-4 shrink-0 rounded-lg bg-error/20 px-3 py-1 font-medium transition hover:bg-error/30"
          >
            Повторить
          </button>
        </div>
      )}
    </div>
  )
}
