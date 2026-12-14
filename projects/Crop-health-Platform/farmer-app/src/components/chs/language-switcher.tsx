import { Languages } from "lucide-react";
import { LANGS, useLang, type Lang } from "@/lib/i18n";
import { cn } from "@/lib/utils";

export function LanguageSwitcher({ variant = "pill" }: { variant?: "pill" | "inline" }) {
  const { lang, setLang } = useLang();

  if (variant === "inline") {
    return (
      <div
        role="radiogroup"
        aria-label="Interface language"
        className="grid grid-cols-3 gap-2"
      >
        {LANGS.map((l) => (
          <button
            key={l.code}
            role="radio"
            aria-checked={lang === l.code}
            onClick={() => setLang(l.code)}
            className={cn(
              "rounded-lg border px-3 py-3 text-center transition-colors",
              lang === l.code
                ? "border-primary bg-primary-soft text-primary"
                : "border-border bg-surface text-foreground",
            )}
          >
            <span className="block text-base font-semibold">{l.native}</span>
            <span className="block text-[11px] text-muted-foreground">{l.label}</span>
          </button>
        ))}
      </div>
    );
  }

  return (
    <div className="inline-flex items-center gap-1 rounded-full border border-border bg-surface p-0.5">
      <Languages className="ml-2 size-3.5 text-muted-foreground" aria-hidden />
      {LANGS.map((l) => (
        <button
          key={l.code}
          aria-label={`Switch language to ${l.label}`}
          aria-pressed={lang === l.code}
          onClick={() => setLang(l.code as Lang)}
          className={cn(
            "rounded-full px-2.5 py-1 text-xs font-semibold transition-colors",
            lang === l.code
              ? "bg-primary text-primary-foreground"
              : "text-muted-foreground hover:text-foreground",
          )}
        >
          {l.code.toUpperCase()}
        </button>
      ))}
    </div>
  );
}
