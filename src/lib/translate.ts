export interface TranslateRequest {
  q: string
  source: string
  target: string
}

export interface TranslateResponse {
  translatedText: string
  detectedLanguage?: {
    language: string
    confidence: number
  }
}

export class TranslateError extends Error {
  constructor(message: string) {
    super(message)
    this.name = 'TranslateError'
  }
}

async function translateWithLibreTranslate({
  q,
  source,
  target,
}: TranslateRequest): Promise<TranslateResponse> {
  const body: Record<string, string> = {
    q,
    source,
    target,
    format: 'text',
  }

  const apiKey = import.meta.env.VITE_LIBRETRANSLATE_API_KEY
  if (apiKey) {
    body.api_key = apiKey
  }

  const response = await fetch('/api/translate', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  })

  if (!response.ok) {
    let message = `Ошибка LibreTranslate (${response.status})`
    try {
      const errorBody = (await response.json()) as { error?: string }
      if (errorBody.error) message = errorBody.error
    } catch {
      // ignore parse errors
    }
    throw new TranslateError(message)
  }

  const data = (await response.json()) as {
    translatedText: string
    detectedLanguage?: { language: string; confidence: number }
  }

  return {
    translatedText: data.translatedText,
    detectedLanguage: data.detectedLanguage,
  }
}

async function translateWithMyMemory({
  q,
  source,
  target,
}: TranslateRequest): Promise<TranslateResponse> {
  const langpair =
    source === 'auto' ? `autodetect|${target}` : `${source}|${target}`

  const url = new URL('https://api.mymemory.translated.net/get')
  url.searchParams.set('q', q)
  url.searchParams.set('langpair', langpair)

  const response = await fetch(url.toString())

  if (!response.ok) {
    throw new TranslateError(`Ошибка перевода (${response.status})`)
  }

  const data = (await response.json()) as {
    responseStatus: number
    responseDetails?: string
    responseData: {
      translatedText: string
      detectedLanguage?: string
    }
  }

  if (data.responseStatus !== 200) {
    throw new TranslateError(data.responseDetails || 'Не удалось выполнить перевод')
  }

  const detected = data.responseData.detectedLanguage

  return {
    translatedText: data.responseData.translatedText,
    detectedLanguage: detected
      ? { language: detected, confidence: 1 }
      : undefined,
  }
}

export async function translateText(request: TranslateRequest): Promise<TranslateResponse> {
  const apiKey = import.meta.env.VITE_LIBRETRANSLATE_API_KEY

  if (apiKey) {
    try {
      return await translateWithLibreTranslate(request)
    } catch (err) {
      if (err instanceof TranslateError && err.message.includes('API key')) {
        throw err
      }
      // fall through to MyMemory on LibreTranslate failure
    }
  }

  return translateWithMyMemory(request)
}
