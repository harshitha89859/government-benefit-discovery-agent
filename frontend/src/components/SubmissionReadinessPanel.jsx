import {
  AlertCircle,
  AlertTriangle,
  CheckCircle2,
  Clock,
  Edit3,
  FileText,
  XCircle,
} from "lucide-react";
import { Link } from "react-router-dom";
import DocumentStatusBadge from "./DocumentStatusBadge";
import { useLanguage } from "../context/LanguageContext";

const READINESS_STYLES = {
  READY_FOR_SUBMISSION: {
    classes: "bg-emerald-50 text-emerald-800 ring-1 ring-emerald-200",
    banner: "border-emerald-200 bg-emerald-50/70",
    icon: CheckCircle2,
  },
  INCOMPLETE_APPLICATION: {
    classes: "bg-red-50 text-red-700 ring-1 ring-red-200",
    banner: "border-red-200 bg-red-50/70",
    icon: XCircle,
  },
  MISSING_REQUIRED_DOCUMENTS: {
    classes: "bg-amber-50 text-amber-800 ring-1 ring-amber-300",
    banner: "border-amber-200 bg-amber-50/70",
    icon: AlertTriangle,
  },
  PENDING_DOCUMENT_VERIFICATION: {
    classes: "bg-sky-50 text-sky-800 ring-1 ring-sky-200",
    banner: "border-sky-200 bg-sky-50/70",
    icon: Clock,
  },
  NEEDS_REVIEW: {
    classes: "bg-orange-50 text-orange-800 ring-1 ring-orange-200",
    banner: "border-orange-200 bg-orange-50/70",
    icon: AlertCircle,
  },
};

export function ReadinessBadge({ status, label }) {
  const { tr } = useLanguage();
  const cfg = READINESS_STYLES[status] || READINESS_STYLES.NEEDS_REVIEW;
  const Icon = cfg.icon;
  return (
    <span className={`inline-flex items-center gap-1.5 rounded-full px-3 py-1 text-xs font-bold ${cfg.classes}`}>
      <Icon className="h-3.5 w-3.5" aria-hidden="true" />
      {tr(label || status)}
    </span>
  );
}

export default function SubmissionReadinessPanel({ readiness }) {
  const { tr } = useLanguage();
  if (!readiness) return null;
  const cfg = READINESS_STYLES[readiness.readiness_status] || READINESS_STYLES.NEEDS_REVIEW;
  const visibleWarnings = (readiness.warnings || []).filter(
    (w) => !String(w).toLowerCase().includes("official application portal information is currently unavailable")
  );

  return (
    <section className={`rounded-xl border p-5 space-y-4 ${cfg.banner}`}>
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="text-base font-bold text-gov-navy"> {tr("2. Application Readiness Validation")} </h2>
          <p className="mt-0.5 text-xs text-slate-600">{readiness.disclaimer}</p>
        </div>
        <ReadinessBadge status={readiness.readiness_status} label={readiness.readiness_label} />
      </div>

      {/* Checklist Grid */}
      <div className="grid gap-3 text-xs sm:grid-cols-3">
        <div className="rounded-lg bg-white/80 p-3 ring-1 ring-slate-200">
          <p className="text-slate-500">{tr("Application Confirmation")}</p>
          <p className="mt-1 font-bold text-gov-navy">
            {readiness.is_application_confirmed ? tr("Confirmed") : tr("Needs Confirmation")}
          </p>
        </div>
        <div className="rounded-lg bg-white/80 p-3 ring-1 ring-slate-200">
          <p className="text-slate-500">{tr("Mandatory Form Fields")}</p>
          <p className="mt-1 font-bold text-gov-navy">
            {readiness.all_mandatory_fields_complete
              ? tr("All Completed")
              : `${readiness.missing_required_fields.length} Missing`}
          </p>
        </div>
        <div className="rounded-lg bg-white/80 p-3 ring-1 ring-slate-200">
          <p className="text-slate-500">{tr("Mandatory Documents")}</p>
          <p className="mt-1 font-bold text-gov-navy">
            {readiness.mandatory_docs_uploaded}/{readiness.mandatory_docs_total} {tr("Uploaded")} ({readiness.mandatory_docs_verified} {tr("Verified")})
            {readiness.mandatory_docs_missing > 0
              ? ` (${readiness.mandatory_docs_missing} Missing)`
              : ""}
          </p>
        </div>
      </div>

      {/* Blockers */}
      {readiness.blockers?.length > 0 && (
        <div className="rounded-lg border border-red-200 bg-white p-3.5 text-xs text-red-800 space-y-1.5">
          <p className="font-bold">{tr("Action Required Before Portal Submission:")}</p>
          <ul className="list-disc pl-5 space-y-0.5">
            {readiness.blockers.map((b, idx) => (
              <li key={idx}>{b}</li>
            ))}
          </ul>
        </div>
      )}

      {/* Warnings */}
      {visibleWarnings.length > 0 && (
        <div className="rounded-lg border border-amber-200 bg-white p-3.5 text-xs text-amber-900 space-y-1">
          <p className="font-bold">{tr("Advisory Notices:")}</p>
          <ul className="list-disc pl-5 space-y-0.5">
            {visibleWarnings.map((w, idx) => (
              <li key={idx}>{w}</li>
            ))}
          </ul>
        </div>
      )}

      {/* Fix Action Links */}
      <div className="flex flex-wrap gap-2">
        {(!readiness.is_application_confirmed || !readiness.all_mandatory_fields_complete) && (
          <Link
            to={`/applications/${readiness.application_id}`}
            className="inline-flex items-center gap-1.5 rounded-lg bg-gov-navy px-3.5 py-2 text-xs font-semibold text-white hover:bg-gov-blue"
          >
            <Edit3 className="h-3.5 w-3.5" aria-hidden="true" /> {tr("Fix Application")} </Link>
        )}
        <Link
          to={`/schemes/${readiness.scheme_id}/documents`}
          className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-3.5 py-2 text-xs font-semibold text-gov-navy hover:bg-slate-50"
        >
          <FileText className="h-3.5 w-3.5 text-gov-teal" aria-hidden="true" />
          {tr("Review Required Documents")}
        </Link>
      </div>

      {/* Required Documents Snapshot */}
      {readiness.document_items?.length > 0 && (
        <div className="rounded-lg bg-white/90 p-4 ring-1 ring-slate-200 space-y-2">
          <p className="text-xs font-bold text-gov-navy">{tr("Required Documents Summary")}</p>
          <ul className="divide-y divide-slate-100 text-xs">
            {readiness.document_items.map((doc, idx) => (
              <li
                key={`${doc.document_name}-${idx}`}
                className="flex flex-wrap items-center justify-between gap-2 py-2"
              >
                <span>
                  <strong className="text-slate-800">{doc.document_name}</strong>{" "}
                  <span className="text-slate-500">
                    ({tr(doc.is_mandatory ? "Mandatory" : "Optional")})
                  </span>
                  {doc.matched_document_title ? ` — ${doc.matched_document_title}` : ""}
                </span>
                <DocumentStatusBadge status={doc.status} />
              </li>
            ))}
          </ul>
        </div>
      )}
    </section>
  );
}
