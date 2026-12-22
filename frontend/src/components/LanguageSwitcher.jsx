import { Globe } from "lucide-react";
import { useLanguage } from "../context/LanguageContext";

export default function LanguageSwitcher({ compact = false, dark = false }) {
  const { language, setLanguage, languages, tr } = useLanguage();

  return (
    <div
      role="group"
      aria-label={tr("Select portal language")}
      className={`inline-flex items-center gap-1 rounded-lg border p-0.5 text-xs ${
        dark
          ? "border-white/20 bg-white/10 text-slate-200"
          : "border-slate-300 bg-slate-50 text-slate-700"
      }`}
    >
      <Globe
        className={`ml-1.5 h-3.5 w-3.5 shrink-0 ${
          dark ? "text-teal-300" : "text-gov-tealDark"
        }`}
        aria-hidden="true"
      />
      {languages.map((item) => {
        const active = language === item.code;
        return (
          <button
            key={item.code}
            type="button"
            onClick={() => setLanguage(item.code)}
            aria-pressed={active}
            title={item.label}
            className={`rounded-md px-2 py-1 font-semibold transition ${
              active
                ? "bg-gov-teal text-white shadow-sm"
                : dark
                ? "text-slate-200 hover:bg-white/10"
                : "text-slate-700 hover:bg-white"
            }`}
          >
            {compact ? item.shortLabel : item.label}
          </button>
        );
      })}
    </div>
  );
}
