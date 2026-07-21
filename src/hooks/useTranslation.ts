import { useCallback, useState } from 'react'
import { translateText, TranslateError } from '../lib/translate'

export type TranslationStatus = 'idle' | 'loading' | 'success' | 'error'

interface UseTranslationResult {
  status: TranslationStatus
  error: string | null
  detectedLanguage: string | null
  translate: (text: string, source: string, target: string) => Promise<string | null>
  reset: () => void
}

export function useTranslation(): UseTranslationResult {
  const [status, setStatus] = useState<TranslationStatus>('idle')
  const [error, setError] = useState<string | null>(null)
  const [detectedLanguage, setDetectedLanguage] = useState<string | null>(null)

  const translate = useCallback(
    async (text: string, source: string, target: string): Promise<string | null> => {
      const trimmed = text.trim()
      if (!trimmed) {
        setStatus('idle')
        setError(null)
        setDetectedLanguage(null)
        return ''
      }

      if (source !== 'auto' && source === target) {
        setStatus('error')
        setError('Исходный и целевой языки совпадают')
        return null
      }

      setStatus('loading')
      setError(null)

      try {
        const result = await translateText({
          q: trimmed,
          source,
          target,
        })

        setDetectedLanguage(result.detectedLanguage?.language ?? null)
        setStatus('success')
        return result.translatedText
      } catch (err) {
        const message =
          err instanceof TranslateError
            ? err.message
            : 'Не удалось выполнить перевод. Проверьте подключение к интернету.'
        setError(message)
        setStatus('error')
        return null
      }
    },
    [],
  )

  const reset = useCallback(() => {
    setStatus('idle')
    setError(null)
    setDetectedLanguage(null)
  }, [])

  return { status, error, detectedLanguage, translate, reset }
}
