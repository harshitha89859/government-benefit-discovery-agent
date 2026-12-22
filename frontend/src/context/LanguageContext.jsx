import { createContext, useCallback, useContext, useEffect, useMemo, useState } from "react";
import { PHRASE_MAP } from "../i18n/phrases";
import { SUPPORTED_LANGUAGES, TRANSLATIONS } from "../i18n/translations";

const STORAGE_KEY = "gov_portal_lang";

const LOWERCASE_PHRASE_MAP = Object.fromEntries(
  Object.entries(PHRASE_MAP).map(([key, val]) => [key.toLowerCase(), val])
);

const LanguageContext = createContext(null);

function readInitialLanguage() {
  try {
    if (typeof window !== "undefined" && window.localStorage) {
      const saved = window.localStorage.getItem(STORAGE_KEY);
      if (saved && TRANSLATIONS[saved]) {
        return saved;
      }
    }
  } catch {
    /* Ignore storage access errors in restricted environments */
  }
  return "en";
}

export function translatePhrase(text, language = "en") {
  if (text === null || text === undefined) return "";
  const str = String(text);
  if (language === "en") return str;

  const normalized = str.replace(/\s+/g, " ").trim();
  if (!normalized) return str;

  const exact = PHRASE_MAP[normalized]?.[language] || LOWERCASE_PHRASE_MAP[normalized.toLowerCase()]?.[language];
  if (exact) return exact;

  // Handle common trailing/leading punctuation cleanly (e.g., "Name:", "All Roles")
  if (normalized.endsWith(":")) {
    const withoutColon = normalized.slice(0, -1).trim();
    const match =
      PHRASE_MAP[withoutColon]?.[language] ||
      LOWERCASE_PHRASE_MAP[withoutColon.toLowerCase()]?.[language];
    if (match) return `${match}:`;
  }

  return str;
}

export function LanguageProvider({ children }) {
  const [language, setLanguageState] = useState(readInitialLanguage);

  useEffect(() => {
    if (typeof document !== "undefined") {
      document.documentElement.lang = language;
    }
  }, [language]);

  const setLanguage = useCallback((nextCode) => {
    if (!TRANSLATIONS[nextCode]) return;
    setLanguageState(nextCode);
    try {
      if (typeof window !== "undefined" && window.localStorage) {
        window.localStorage.setItem(STORAGE_KEY, nextCode);
      }
    } catch {
      /* Ignore storage access errors */
    }
  }, []);

  const tr = useCallback((text) => translatePhrase(text, language), [language]);

  const value = useMemo(
    () => ({
      language,
      setLanguage,
      tr,
      t: TRANSLATIONS[language] || TRANSLATIONS.en,
      languages: SUPPORTED_LANGUAGES,
    }),
    [language, setLanguage, tr]
  );

  return <LanguageContext.Provider value={value}>{children}</LanguageContext.Provider>;
}

export function useLanguage() {
  const ctx = useContext(LanguageContext);
  const [fallbackLang, setFallbackLang] = useState("en");

  const fallbackTr = useCallback(
    (text) => translatePhrase(text, fallbackLang),
    [fallbackLang]
  );

  if (ctx) {
    return ctx;
  }

  return {
    language: fallbackLang,
    setLanguage: (code) => {
      if (TRANSLATIONS[code]) setFallbackLang(code);
    },
    tr: fallbackTr,
    t: TRANSLATIONS[fallbackLang] || TRANSLATIONS.en,
    languages: SUPPORTED_LANGUAGES,
  };
}
