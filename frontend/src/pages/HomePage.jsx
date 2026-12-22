import {
  Activity,
  ArrowRight,
  CheckCircle2,
  ClipboardCheck,
  Compass,
  FileCheck,
  FileSpreadsheet,
  GraduationCap,
  HeartPulse,
  Home,
  LayoutDashboard,
  ShieldCheck,
  Sprout,
  UserCheck,
  Users,
} from "lucide-react";
import { Link } from "react-router-dom";
import { GovEmblem, GovIllustration } from "../components/GovIllustration";
import LanguageSwitcher from "../components/LanguageSwitcher";
import { useAuth } from "../context/AuthContext";
import { useLanguage } from "../context/LanguageContext";

const PILLAR_ICONS = [UserCheck, Compass, ClipboardCheck, FileCheck, FileSpreadsheet, Activity];
const CATEGORY_ICONS = [GraduationCap, Sprout, HeartPulse, Home, Users, FileCheck];

export default function HomePage() {
  const { user, isAuthenticated } = useAuth();
  const { t } = useLanguage();

  return (
    <div className="min-h-screen bg-gov-bg text-slate-900 flex flex-col">
      {/* Top Official-Style Navigation Bar */}
      <header className="sticky top-0 z-30 border-b border-slate-200/80 bg-white/95 backdrop-blur">
        <div className="mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-3 px-4 py-3.5 sm:px-6 lg:px-8">
          <Link to="/" className="flex items-center gap-3">
            <GovEmblem className="h-10 w-10" />
            <div>
              <p className="text-[11px] font-bold uppercase tracking-wider text-gov-tealDark">
                {t.brandSubtitle}
              </p>
              <p className="text-sm font-bold leading-tight text-gov-navy sm:text-base">
                {t.brandTitle}
              </p>
            </div>
          </Link>

          <nav className="hidden items-center gap-6 text-xs font-semibold text-slate-600 lg:flex">
            <a href="#how-it-works" className="hover:text-gov-navy transition">
              {t.navHowItWorks}
            </a>
            <a href="#categories" className="hover:text-gov-navy transition">
              {t.navCategories}
            </a>
          </nav>

          <div className="flex flex-wrap items-center gap-2.5">
            <LanguageSwitcher />

            {isAuthenticated ? (
              <Link
                to="/dashboard"
                className="inline-flex items-center gap-1.5 rounded-lg bg-gov-navy px-4 py-2 text-xs font-semibold text-white shadow-sm hover:bg-gov-blue"
              >
                <LayoutDashboard className="h-3.5 w-3.5 text-teal-300" aria-hidden="true" />
                {t.btnGoDashboard}
              </Link>
            ) : (
              <>
                <Link
                  to="/login"
                  className="rounded-lg border border-slate-300 bg-white px-3.5 py-2 text-xs font-semibold text-gov-navy hover:bg-slate-50"
                >
                  {t.btnLogin}
                </Link>
                <Link
                  to="/register"
                  className="rounded-lg bg-gov-teal px-3.5 py-2 text-xs font-semibold text-white shadow-sm hover:bg-gov-tealDark"
                >
                  {t.btnCreateAccount}
                </Link>
              </>
            )}
          </div>
        </div>
      </header>

      <main className="flex-1">
        {/* Hero Section */}
        <section className="relative overflow-hidden bg-gradient-to-br from-gov-navy via-gov-blue to-gov-slate text-white">
          <div className="mx-auto grid max-w-7xl gap-10 px-4 py-12 sm:px-6 lg:grid-cols-12 lg:items-center lg:px-8 lg:py-16">
            {/* Left Column: Project Value Proposition */}
            <div className="lg:col-span-7 space-y-6">
              <span className="inline-flex items-center gap-2 rounded-full bg-white/10 px-3.5 py-1 text-xs font-semibold text-teal-200 ring-1 ring-white/20">
                <ShieldCheck className="h-4 w-4 text-teal-300" aria-hidden="true" />
                {t.heroBadge}
              </span>

              <h1 className="text-3xl font-extrabold tracking-tight text-white sm:text-4xl lg:text-5xl">
                {t.heroTitle}
              </h1>

              <p className="max-w-2xl text-sm leading-relaxed text-slate-200 sm:text-base">
                {t.heroDescription}
              </p>

              <div className="flex flex-wrap gap-3 pt-1">
                {isAuthenticated ? (
                  <Link
                    to="/dashboard"
                    className="inline-flex items-center gap-2 rounded-lg bg-gov-teal px-5 py-3 text-sm font-semibold text-white shadow-md hover:bg-gov-tealDark"
                  >
                    {t.ctaOpenDashboard}
                    <ArrowRight className="h-4 w-4" aria-hidden="true" />
                  </Link>
                ) : (
                  <>
                    <Link
                      to="/login"
                      className="inline-flex items-center gap-2 rounded-lg bg-gov-teal px-5 py-3 text-sm font-semibold text-white shadow-md hover:bg-gov-tealDark"
                    >
                      {t.ctaCitizenLogin}
                      <ArrowRight className="h-4 w-4" aria-hidden="true" />
                    </Link>
                    <Link
                      to="/register"
                      className="inline-flex items-center gap-2 rounded-lg border border-white/25 bg-white/10 px-5 py-3 text-sm font-semibold text-white hover:bg-white/20"
                    >
                      {t.btnCreateAccount}
                    </Link>
                  </>
                )}
                <a
                  href="#how-it-works"
                  className="inline-flex items-center gap-2 rounded-lg border border-white/20 px-5 py-3 text-sm font-semibold text-slate-100 hover:bg-white/10"
                >
                  {t.ctaExploreWorkflow}
                </a>
              </div>

              {/* Quick Trust Facts */}
              <div className="grid grid-cols-2 gap-3 pt-2 sm:grid-cols-3">
                {t.trustFacts.map((fact, idx) => (
                  <div
                    key={fact.title}
                    className={`rounded-xl bg-white/10 px-4 py-3 ring-1 ring-white/15 ${
                      idx === 2 ? "col-span-2 sm:col-span-1" : ""
                    }`}
                  >
                    <p className="text-xs font-bold text-teal-300">{fact.title}</p>
                    <p className="mt-0.5 text-[11px] text-slate-200">{fact.desc}</p>
                  </div>
                ))}
              </div>
            </div>

            {/* Right Column: Visual Showcase / Active Session Summary */}
            <div className="lg:col-span-5">
              {isAuthenticated ? (
                <div className="rounded-2xl bg-white p-6 text-slate-900 shadow-2xl ring-1 ring-white/20 space-y-5 sm:p-7">
                  <div className="flex items-center gap-3 border-b border-slate-100 pb-4">
                    <div className="flex h-11 w-11 items-center justify-center rounded-xl bg-emerald-100 text-emerald-700">
                      <CheckCircle2 className="h-6 w-6" aria-hidden="true" />
                    </div>
                    <div className="min-w-0">
                      <p className="text-xs font-semibold uppercase tracking-wider text-gov-tealDark">
                        {t.sessionLabel}
                      </p>
                      <h2 className="truncate text-lg font-bold text-gov-navy">
                        {t.welcomePrefix} {user?.full_name}
                      </h2>
                      <p className="truncate text-xs text-slate-500">{user?.email}</p>
                    </div>
                  </div>

                  <div className="grid grid-cols-2 gap-2.5 text-xs font-semibold">
                    <Link
                      to="/dashboard"
                      className="flex items-center gap-2 rounded-lg bg-gov-navy px-3.5 py-2.5 text-white hover:bg-gov-blue"
                    >
                      <LayoutDashboard className="h-4 w-4 text-teal-300" aria-hidden="true" />
                      {t.quickDashboard}
                    </Link>
                    <Link
                      to="/discover"
                      className="flex items-center gap-2 rounded-lg bg-gov-teal px-3.5 py-2.5 text-white hover:bg-gov-tealDark"
                    >
                      <Compass className="h-4 w-4" aria-hidden="true" />
                      {t.quickDiscover}
                    </Link>
                    <Link
                      to="/documents"
                      className="flex items-center gap-2 rounded-lg border border-slate-200 bg-slate-50 px-3.5 py-2.5 text-gov-navy hover:bg-slate-100"
                    >
                      <FileCheck className="h-4 w-4 text-gov-teal" aria-hidden="true" />
                      {t.quickDocuments}
                    </Link>
                    <Link
                      to="/tracking"
                      className="flex items-center gap-2 rounded-lg border border-slate-200 bg-slate-50 px-3.5 py-2.5 text-gov-navy hover:bg-slate-100"
                    >
                      <Activity className="h-4 w-4 text-gov-teal" aria-hidden="true" />
                      {t.quickTracking}
                    </Link>
                  </div>

                  <div className="rounded-xl bg-gov-navy p-3 flex justify-center">
                    <GovIllustration />
                  </div>
                </div>
              ) : (
                <div className="rounded-2xl border border-white/15 bg-white/10 p-6 backdrop-blur-sm shadow-2xl space-y-5">
                  <div className="flex justify-center">
                    <GovIllustration />
                  </div>
                  <div className="space-y-2 border-t border-white/15 pt-4 text-xs text-slate-200">
                    <p className="font-bold text-white text-sm">{t.showcaseTitle}</p>
                    <ul className="space-y-1.5">
                      {t.showcaseBullets.map((line) => (
                        <li key={line} className="flex items-center gap-2">
                          <CheckCircle2 className="h-4 w-4 shrink-0 text-teal-300" aria-hidden="true" />
                          {line}
                        </li>
                      ))}
                    </ul>
                  </div>
                </div>
              )}
            </div>
          </div>
        </section>

        {/* How It Works Section */}
        <section id="how-it-works" className="mx-auto max-w-7xl px-4 py-14 sm:px-6 lg:px-8">
          <div className="max-w-2xl">
            <p className="text-xs font-bold uppercase tracking-wider text-gov-tealDark">
              {t.workflowEyebrow}
            </p>
            <h2 className="mt-1.5 text-2xl font-bold text-gov-navy sm:text-3xl">
              {t.workflowTitle}
            </h2>
            <p className="mt-2 text-sm text-slate-600">{t.workflowDesc}</p>
          </div>

          <div className="mt-8 grid gap-5 sm:grid-cols-2 lg:grid-cols-3">
            {t.pillars.map((item, idx) => {
              const Icon = PILLAR_ICONS[idx] || UserCheck;
              return (
                <article
                  key={item.step}
                  className="rounded-2xl bg-white p-6 shadow-sm ring-1 ring-slate-200 transition hover:shadow-md"
                >
                  <div className="flex items-center justify-between">
                    <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-gov-teal/10 text-gov-tealDark">
                      <Icon className="h-5 w-5" aria-hidden="true" />
                    </div>
                    <span className="font-mono text-xs font-bold text-slate-400">
                      {t.stepPrefix} {item.step}
                    </span>
                  </div>
                  <h3 className="mt-4 text-base font-bold text-gov-navy">{item.title}</h3>
                  <p className="mt-1.5 text-xs leading-relaxed text-slate-600">
                    {item.description}
                  </p>
                </article>
              );
            })}
          </div>
        </section>

        {/* Supported Scheme Categories */}
        <section id="categories" className="border-y border-slate-200 bg-white">
          <div className="mx-auto max-w-7xl px-4 py-14 sm:px-6 lg:px-8">
            <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-end">
              <div>
                <p className="text-xs font-bold uppercase tracking-wider text-gov-tealDark">
                  {t.categoriesEyebrow}
                </p>
                <h2 className="mt-1.5 text-2xl font-bold text-gov-navy">{t.categoriesTitle}</h2>
              </div>
              <Link
                to={isAuthenticated ? "/discover" : "/register"}
                className="inline-flex items-center gap-1.5 text-xs font-semibold text-gov-teal hover:underline"
              >
                {isAuthenticated ? t.categoriesOpenDiscover : t.categoriesRegisterDiscover}
                <ArrowRight className="h-3.5 w-3.5" aria-hidden="true" />
              </Link>
            </div>

            <div className="mt-8 grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
              {t.categories.map((cat, idx) => {
                const Icon = CATEGORY_ICONS[idx] || GraduationCap;
                return (
                  <div
                    key={cat.name}
                    className="flex items-start gap-3.5 rounded-xl border border-slate-200 bg-slate-50/70 p-4"
                  >
                    <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-lg bg-gov-navy text-teal-300">
                      <Icon className="h-4 w-4" aria-hidden="true" />
                    </div>
                    <div>
                      <h3 className="text-sm font-bold text-gov-navy">{cat.name}</h3>
                      <p className="mt-0.5 text-xs text-slate-600">{cat.detail}</p>
                    </div>
                  </div>
                );
              })}
            </div>
          </div>
        </section>
      </main>

      {/* Footer */}
      <footer className="border-t border-slate-200 bg-white py-6 text-xs text-slate-500">
        <div className="mx-auto flex max-w-7xl flex-col items-center justify-between gap-3 px-4 sm:flex-row sm:px-6 lg:px-8">
          <p className="font-medium text-slate-600">{t.footerBrand}</p>
          <div className="flex items-center gap-4">
            <Link to="/login" className="hover:text-gov-navy">
              {t.footerSignIn}
            </Link>
            <Link to="/register" className="hover:text-gov-navy">
              {t.footerRegister}
            </Link>
            <Link to="/forgot-password" className="hover:text-gov-navy">
              {t.footerReset}
            </Link>
          </div>
        </div>
      </footer>
    </div>
  );
}
