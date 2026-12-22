import { ArrowLeft, CheckCircle2, Home, LockKeyhole } from "lucide-react";
import { Link } from "react-router-dom";
import { useLanguage } from "../context/LanguageContext";
import { GovEmblem, GovIllustration } from "./GovIllustration";
import LanguageSwitcher from "./LanguageSwitcher";

const PORTAL_HIGHLIGHTS = [
  "Single citizen portal for discovering central & state welfare schemes",
  "Secure digital identity with encrypted credentials & session protection",
  "Built for guided eligibility checks, document verification, and tracking",
];

export default function AuthLayout({ title, subtitle, children }) {
  const { t, tr } = useLanguage();

  return (
    <div className="min-h-screen bg-gov-bg flex flex-col">
      {/* Official top stripe */}
      <div className="bg-gov-navy text-slate-200 border-b border-white/10">
        <div className="mx-auto flex max-w-6xl flex-wrap items-center justify-between gap-2 px-4 py-2.5 text-xs sm:px-6">
          <Link
            to="/"
            className="flex items-center gap-2 font-medium tracking-wide text-white hover:text-teal-300 transition"
          >
            <Home className="h-3.5 w-3.5 text-gov-teal" aria-hidden="true" />
            {t.authTopPortal}
          </Link>
          <div className="flex flex-wrap items-center gap-3 text-slate-300">
            <LanguageSwitcher compact dark />
            <Link
              to="/"
              className="inline-flex items-center gap-1 font-semibold text-teal-300 hover:underline"
            >
              <ArrowLeft className="h-3 w-3" aria-hidden="true" />
              {t.authBackHome}
            </Link>
            <div className="hidden items-center gap-1.5 sm:flex">
              <LockKeyhole className="h-3.5 w-3.5 text-gov-teal" aria-hidden="true" />
              <span>{t.authProtected}</span>
            </div>
          </div>
        </div>
      </div>

      {/* Main two-column layout */}
      <main className="mx-auto flex w-full max-w-6xl flex-1 items-center px-4 py-8 sm:px-6 lg:py-12">
        <div className="grid w-full overflow-hidden rounded-2xl bg-white shadow-xl ring-1 ring-slate-200/80 lg:grid-cols-12">
          {/* Left branding & illustrative section */}
          <section className="relative flex flex-col justify-between bg-gradient-to-br from-gov-navy via-gov-blue to-gov-slate p-8 text-white lg:col-span-5 lg:p-10">
            <div>
              <div className="flex items-center gap-3">
                <GovEmblem className="h-11 w-11 bg-white/10 text-teal-300 ring-white/20" />
                <div>
                  <p className="text-xs font-semibold uppercase tracking-widest text-teal-300"> {tr("Public Benefit Platform")} </p>
                  <h1 className="text-xl font-bold tracking-tight text-white"> {tr("Government Benefit Discovery Agent")} </h1>
                </div>
              </div>

              <p className="mt-5 text-sm leading-relaxed text-slate-200"> {tr("An AI-powered citizen gateway helping you discover eligible government schemes, organize verification documents, and manage benefit applications securely.")} </p>

              <div className="my-7 flex justify-center">
                <GovIllustration />
              </div>

              <ul className="space-y-3 text-sm text-slate-100">
                {PORTAL_HIGHLIGHTS.map((item) => (
                  <li key={item} className="flex items-start gap-2.5">
                    <CheckCircle2
                      className="mt-0.5 h-4 w-4 shrink-0 text-teal-300"
                      aria-hidden="true"
                    />
                    <span className="text-slate-200">{tr(item)}</span>
                  </li>
                ))}
              </ul>
            </div>

            <div className="mt-8 border-t border-white/15 pt-4 text-xs text-slate-300"> {tr("Official Citizen Identity & Access Module • Secure Session Authentication")} </div>
          </section>

          {/* Right form section */}
          <section className="flex flex-col justify-center p-6 sm:p-10 lg:col-span-7">
            <div className="mx-auto w-full max-w-md">
              <div className="mb-6">
                <h2 className="text-2xl font-bold tracking-tight text-gov-navy">{title}</h2>
                {subtitle && <p className="mt-1.5 text-sm text-slate-600">{subtitle}</p>}
              </div>
              {children}
            </div>
          </section>
        </div>
      </main>
    </div>
  );
}
