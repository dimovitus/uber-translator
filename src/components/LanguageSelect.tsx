import type { Language } from '../lib/languages'

interface LanguageSelectProps {
  value: string
  onChange: (code: string) => void
  languages: Language[]
  label: string
}

export function LanguageSelect({ value, onChange, languages, label }: LanguageSelectProps) {
  return (
    <label className="flex flex-col gap-1.5">
      <span className="text-xs font-medium uppercase tracking-wide text-muted">{label}</span>
      <select
        value={value}
        onChange={(e) => onChange(e.target.value)}
        className="rounded-xl border border-border bg-surface px-3 py-2.5 text-sm font-medium text-foreground shadow-sm transition focus:border-accent focus:outline-none focus:ring-2 focus:ring-accent/30"
      >
        {languages.map((lang) => (
          <option key={lang.code} value={lang.code}>
            {lang.flag} {lang.name}
          </option>
        ))}
      </select>
    </label>
  )
}
