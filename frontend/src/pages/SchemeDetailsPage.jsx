import { useEffect, useState } from "react";
import {
  ArrowLeft,
  Building2,
  Calendar,
  CheckCircle2,
  ClipboardList,
  FileText,
  Info,
  Loader2,
  MapPin,
  ShieldCheck,
  Sparkles,
} from "lucide-react";
import { useNavigate, useParams } from "react-router-dom";
import AlertBanner from "../components/AlertBanner";
import PortalShell from "../components/PortalShell";
import { extractApiErrorMessage } from "../services/api";
import { schemeService } from "../services/schemeService";
import { useLanguage } from "../context/LanguageContext";

export default function SchemeDetailsPage() {
  const { tr } = useLanguage();
  const { schemeId } = useParams();
  const navigate = useNavigate();

  const [scheme, setScheme] = useState(null);
  const [isLoading, setIsLoading] = useState(true);
  const [errorMsg, setErrorMsg] = useState("");

  useEffect(() => {
    let active = true;
    async function loadScheme() {
      setIsLoading(true);
      setErrorMsg("");
      try {
        const data = await schemeService.getSchemeDetails(schemeId);
        if (active) setScheme(data);
      } catch (error) {
        if (active) {
          setErrorMsg(extractApiErrorMessage(error, tr("Unable to load scheme details.")));
        }
      } finally {
        if (active) setIsLoading(false);
      }
    }
    loadScheme();
    return () => {
      active = false;
    };
  }, [schemeId]);

  return (
    <PortalShell>
      <div className="mx-auto max-w-4xl space-y-5">
        <button
          type="button"
          onClick={() => navigate("/discover")}
          className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-xs font-semibold text-slate-700 hover:bg-slate-50"
        >
          <ArrowLeft className="h-3.5 w-3.5" aria-hidden="true" /> {tr("Back to Discovery")} </button>

        {isLoading ? (
          <div className="flex flex-col items-center justify-center rounded-xl bg-white p-10 shadow-sm ring-1 ring-slate-200">
            <Loader2 className="h-7 w-7 animate-spin text-gov-teal" aria-hidden="true" />
            <p className="mt-2 text-sm text-slate-600">{tr("Loading scheme...")}</p>
          </div>
        ) : errorMsg ? (
          <AlertBanner variant="error" message={errorMsg} />
        ) : scheme ? (
          <>
            {/* Compact Hero Header */}
            <section className="rounded-2xl bg-gradient-to-r from-gov-navy via-gov-blue to-gov-slate p-6 text-white shadow-md">
              <div className="flex flex-wrap items-center gap-2">
                <span className="rounded-full bg-white/15 px-2.5 py-0.5 text-xs font-semibold text-teal-200">
                  {scheme.category}
                </span>
                <span className="inline-flex items-center gap-1 rounded-full bg-white/10 px-2.5 py-0.5 text-xs font-medium text-slate-100">
                  <MapPin className="h-3 w-3 text-teal-300" aria-hidden="true" />
                  {scheme.applicable_state || "Central / All India"}
                </span>
                {scheme.verification_status === "verified" && (
                  <span className="inline-flex items-center gap-1 rounded-full bg-gov-teal/30 px-2.5 py-0.5 text-xs font-semibold text-teal-100">
                    <ShieldCheck className="h-3 w-3" aria-hidden="true" />
                    {tr("Verified")}
                  </span>
                )}
              </div>

              <h1 className="mt-3 text-xl font-bold tracking-tight sm:text-2xl">
                {scheme.scheme_name}
              </h1>
              <p className="mt-1 flex items-center gap-1.5 text-xs text-slate-200">
                <Building2 className="h-3.5 w-3.5 text-teal-300 shrink-0" aria-hidden="true" />
                {scheme.department}
              </p>
              <p className="mt-3 text-sm text-slate-100 leading-relaxed">{scheme.description}</p>

              <div className="mt-5 flex flex-wrap items-center gap-3">
                <button
                  type="button"
                  onClick={() => navigate(`/eligibility/check/${scheme.id}?auto=1`)}
                  className="inline-flex items-center gap-2 rounded-lg bg-gov-teal px-4 py-2 text-xs font-semibold text-white shadow-sm transition hover:bg-gov-tealDark"
                >
                  <Sparkles className="h-3.5 w-3.5" aria-hidden="true" /> {tr("Check My Eligibility")} </button>
                <button
                  type="button"
                  onClick={() => navigate(`/schemes/${scheme.id}/documents`)}
                  className="inline-flex items-center gap-2 rounded-lg bg-white px-4 py-2 text-xs font-semibold text-gov-navy shadow-sm transition hover:bg-slate-100"
                >
                  <FileText className="h-3.5 w-3.5 text-gov-teal" aria-hidden="true" /> {tr("View Document Checklist")} </button>
                <button
                  type="button"
                  onClick={() => navigate(`/schemes/${scheme.id}/apply`)}
                  className="inline-flex items-center gap-2 rounded-lg bg-white/15 px-4 py-2 text-xs font-semibold text-white ring-1 ring-white/30 transition hover:bg-white/25"
                >
                  <ClipboardList className="h-3.5 w-3.5 text-teal-300" aria-hidden="true" /> {tr("Prepare Application (Auto-Fill)")} </button>
              </div>
            </section>

            {/* Quick Snapshot Grid */}
            <div className="grid gap-4 md:grid-cols-2">
              <DetailSection title={tr("Benefits & Target Group")} icon={CheckCircle2}>
                <ul className="space-y-2 text-sm text-slate-700">
                  <li>
                    <span className="font-semibold text-gov-navy">{tr("Benefits:")} </span>
                    {scheme.benefits}
                  </li>
                  <li>
                    <span className="font-semibold text-gov-navy">{tr("For:")} </span>
                    {scheme.target_beneficiaries}
                  </li>
                </ul>
              </DetailSection>

              <DetailSection title={tr("Eligibility Snapshot")} icon={ClipboardList}>
                <p className="text-sm text-slate-700">{scheme.eligibility_summary}</p>
                <ul className="mt-3 space-y-1 border-t border-slate-100 pt-2.5 text-xs text-slate-600">
                  {scheme.age_conditions && (
                    <li>
                      <strong className="text-slate-700">{tr("Age:")}</strong> {scheme.age_conditions}
                    </li>
                  )}
                  {scheme.income_conditions && (
                    <li>
                      <strong className="text-slate-700">{tr("Income:")}</strong> {scheme.income_conditions}
                    </li>
                  )}
                  {scheme.education_conditions && (
                    <li>
                      <strong className="text-slate-700">{tr("Education:")}</strong>{" "}
                      {scheme.education_conditions}
                    </li>
                  )}
                  {scheme.occupation_conditions && (
                    <li>
                      <strong className="text-slate-700">{tr("Occupation:")}</strong>{" "}
                      {scheme.occupation_conditions}
                    </li>
                  )}
                </ul>
              </DetailSection>

              <DetailSection title={tr("Documents Needed")} icon={FileText}>
                {scheme.documents?.length > 0 ? (
                  <ul className="space-y-1.5 text-xs">
                    {scheme.documents.map((doc) => (
                      <li
                        key={doc.id}
                        className="flex items-center justify-between gap-2 rounded-lg bg-slate-50 px-3 py-2"
                      >
                        <span className="font-medium text-gov-navy">{doc.document_name}</span>
                        <span
                          className={`shrink-0 rounded-full px-2 py-0.5 text-[11px] font-semibold ${
                            doc.is_mandatory
                              ? "bg-gov-navy/10 text-gov-navy"
                              : "bg-slate-200 text-slate-600"
                          }`}
                        >
                          {tr(doc.is_mandatory ? "Mandatory" : "Optional")}
                        </span>
                      </li>
                    ))}
                  </ul>
                ) : (
                  <p className="text-xs text-slate-600">{tr("Check official portal for document list.")}</p>
                )}
              </DetailSection>

              <DetailSection title={tr("How to Apply")} icon={ClipboardList}>
                <p className="text-sm text-slate-700">{scheme.application_procedure}</p>
                {scheme.last_verified_at && (
                  <div className="mt-3 border-t border-slate-100 pt-3 text-xs text-slate-500">
                    <span className="inline-flex items-center gap-1">
                      <Calendar className="h-3.5 w-3.5" aria-hidden="true" /> {tr("Verified")} {new Date(scheme.last_verified_at).toLocaleDateString()}
                    </span>
                  </div>
                )}
              </DetailSection>
            </div>
          </>
        ) : null}
      </div>
    </PortalShell>
  );
}

function DetailSection({ title, icon: Icon, children }) {
  const { tr } = useLanguage();
  return (
    <section className="rounded-xl bg-white p-5 shadow-sm ring-1 ring-slate-200">
      <div className="mb-2.5 flex items-center gap-2 border-b border-slate-100 pb-2">
        <Icon className="h-4 w-4 text-gov-teal" aria-hidden="true" />
        <h2 className="text-sm font-semibold text-gov-navy">{title}</h2>
      </div>
      {children}
    </section>
  );
}
