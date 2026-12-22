import { useEffect, useState } from "react";
import {
  AlertTriangle,
  ArrowLeft,
  CheckCircle2,
  ClipboardList,
  Eye,
  FileText,
  FileUp,
  Loader2,
} from "lucide-react";
import { Link, useNavigate, useParams } from "react-router-dom";
import AlertBanner from "../components/AlertBanner";
import DocumentStatusBadge from "../components/DocumentStatusBadge";
import PortalShell from "../components/PortalShell";
import { formatFileSize } from "../data/documentOptions";
import { extractApiErrorMessage } from "../services/api";
import { documentService } from "../services/documentService";
import { useLanguage } from "../context/LanguageContext";

export default function SchemeDocumentChecklistPage() {
  const { tr } = useLanguage();
  const { schemeId } = useParams();
  const navigate = useNavigate();

  const [checklist, setChecklist] = useState(null);
  const [isLoading, setIsLoading] = useState(true);
  const [errorMsg, setErrorMsg] = useState("");

  useEffect(() => {
    let active = true;
    async function loadChecklist() {
      setIsLoading(true);
      setErrorMsg("");
      try {
        const data = await documentService.getSchemeChecklist(schemeId);
        if (active) setChecklist(data);
      } catch (error) {
        if (active) {
          setErrorMsg(extractApiErrorMessage(error, tr("Unable to load scheme document checklist.")));
        }
      } finally {
        if (active) setIsLoading(false);
      }
    }
    loadChecklist();
    return () => {
      active = false;
    };
  }, [schemeId]);

  const comp = checklist?.completion;

  return (
    <PortalShell>
      <div className="mx-auto max-w-5xl space-y-6">
        <button
          type="button"
          onClick={() => navigate(`/schemes/${schemeId}`)}
          className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-xs font-semibold text-slate-700 hover:bg-slate-50"
        >
          <ArrowLeft className="h-3.5 w-3.5" aria-hidden="true" /> {tr("Back to Scheme Details")} </button>

        <AlertBanner variant="error" message={errorMsg} onDismiss={() => setErrorMsg("")} />

        {isLoading ? (
          <div className="flex flex-col items-center justify-center rounded-xl bg-white p-12 shadow-sm ring-1 ring-slate-200">
            <Loader2 className="h-7 w-7 animate-spin text-gov-teal" aria-hidden="true" />
            <p className="mt-3 text-sm text-slate-600">{tr("Loading document checklist...")}</p>
          </div>
        ) : checklist ? (
          <>
            {/* Header & Completion Bar */}
            <section className="rounded-2xl bg-gradient-to-r from-gov-navy via-gov-blue to-gov-slate p-6 text-white shadow-md">
              <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
                <div>
                  <span className="inline-flex items-center gap-1.5 rounded-full bg-gov-teal/20 px-3 py-1 text-xs font-semibold text-teal-200 ring-1 ring-teal-300/30">
                    <ClipboardList className="h-3.5 w-3.5" aria-hidden="true" /> {tr("Scheme Document Checklist")} </span>
                  <h1 className="mt-2.5 text-2xl font-bold">{checklist.scheme_name}</h1>
                  <p className="mt-1 text-xs text-slate-200"> {tr("Mandatory completion counts verified, non-expired documents only.")} </p>
                </div>

                <div className="flex flex-wrap items-center gap-3">
                  <div className="rounded-xl bg-white/10 px-4 py-3 text-right ring-1 ring-white/15">
                    <p className="text-xs text-teal-200">{tr("Mandatory Readiness")}</p>
                    <p className="text-2xl font-bold">{comp?.completion_percentage ?? 0}%</p>
                  </div>
                  <Link
                    to={`/schemes/${schemeId}/apply`}
                    className="inline-flex items-center gap-1.5 rounded-lg bg-gov-teal px-4 py-2.5 text-xs font-semibold text-white shadow-sm hover:bg-gov-tealDark"
                  >
                    <FileText className="h-3.5 w-3.5" aria-hidden="true" /> {tr("Prepare Application")} </Link>
                </div>
              </div>

              <div className="mt-4 h-2.5 w-full overflow-hidden rounded-full bg-white/20">
                <div
                  className="h-full rounded-full bg-gov-teal transition-all"
                  style={{ width: `${comp?.completion_percentage ?? 0}%` }}
                />
              </div>

              <div className="mt-3 flex flex-wrap gap-4 text-xs text-slate-200">
                <span> {tr("Uploaded:")} <strong>{comp?.uploaded_count ?? 0}</strong>
                </span>
                <span> {tr("Verified:")} <strong>{comp?.verified_count ?? 0}</strong>
                </span>
                <span> {tr("Mandatory Verified:")}{" "}
                  <strong>
                    {comp?.mandatory_verified ?? 0}/{comp?.mandatory_total ?? 0}
                  </strong>
                </span>
                {comp?.mandatory_missing > 0 && (
                  <span className="text-amber-300 font-semibold"> {tr("Missing / Action Needed:")} {comp.mandatory_missing} {tr("mandatory")} </span>
                )}
              </div>
            </section>

            {/* Mandatory Documents */}
            <ChecklistSection
              title={`Mandatory Documents (${checklist.mandatory_documents.length})`}
              items={checklist.mandatory_documents}
              schemeId={schemeId}
              highlightMissing
            />

            {/* Optional Documents */}
            <ChecklistSection
              title={`Optional / Supporting Documents (${checklist.optional_documents.length})`}
              items={checklist.optional_documents}
              schemeId={schemeId}
              highlightMissing={false}
            />
          </>
        ) : null}
      </div>
    </PortalShell>
  );
}

function ChecklistSection({ title, items, schemeId, highlightMissing }) {
  const { tr } = useLanguage();
  return (
    <section className="rounded-xl bg-white p-6 shadow-sm ring-1 ring-slate-200">
      <h2 className="mb-4 flex items-center gap-2 text-base font-semibold text-gov-navy">
        <FileText className="h-4 w-4 text-gov-teal" aria-hidden="true" />
        {title}
      </h2>

      {items.length === 0 ? (
        <p className="text-xs text-slate-500">{tr("No items in this section.")}</p>
      ) : (
        <div className="space-y-3">
          {items.map((item) => {
            const req = item.requirement;
            const uploadParams = new URLSearchParams({
              type: req.document_type,
              title: req.document_name,
              schemeId,
            }).toString();

            return (
              <div
                key={req.id}
                className={`flex flex-col justify-between gap-3 rounded-xl border p-4 sm:flex-row sm:items-center ${
                  highlightMissing && item.is_missing
                    ? "border-amber-200 bg-amber-50/40"
                    : "border-slate-200 bg-slate-50/50"
                }`}
              >
                <div className="space-y-1">
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="font-semibold text-gov-navy">{req.document_name}</span>
                    <span
                      className={`rounded-full px-2 py-0.5 text-[11px] font-semibold ${
                        req.is_mandatory
                          ? "bg-gov-navy/10 text-gov-navy"
                          : "bg-slate-200 text-slate-700"
                      }`}
                    >
                      {tr(req.is_mandatory ? "Mandatory" : "Optional")}
                    </span>
                    <DocumentStatusBadge status={item.status} />
                  </div>
                  {req.description && <p className="text-xs text-slate-600">{req.description}</p>}
                  {req.instructions && (
                    <p className="text-xs text-slate-500">
                      <strong>{tr("Instructions:")}</strong> {req.instructions} (Formats:{" "}
                      {req.accepted_formats.join(", ").toUpperCase()} • Max{" "}
                      {formatFileSize(req.maximum_file_size)})
                    </p>
                  )}
                  {item.rejection_reason && (
                    <p className="flex items-center gap-1 text-xs font-medium text-red-700">
                      <AlertTriangle className="h-3.5 w-3.5" aria-hidden="true" />
                      {item.rejection_reason}
                    </p>
                  )}
                </div>

                <div className="flex shrink-0 items-center gap-2">
                  {item.matched_document_id && (
                    <Link
                      to={`/documents/${item.matched_document_id}`}
                      className="inline-flex items-center gap-1 rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-xs font-semibold text-gov-navy hover:bg-slate-50"
                    >
                      <Eye className="h-3.5 w-3.5" aria-hidden="true" /> {tr("View")} </Link>
                  )}
                  {(!item.matched_document_id || item.is_missing) && (
                    <Link
                      to={
                        item.matched_document_id
                          ? `/documents/${item.matched_document_id}/replace?schemeId=${schemeId}`
                          : `/documents/upload?${uploadParams}`
                      }
                      className="inline-flex items-center gap-1 rounded-lg bg-gov-teal px-3 py-1.5 text-xs font-semibold text-white hover:bg-gov-tealDark"
                    >
                      <FileUp className="h-3.5 w-3.5" aria-hidden="true" />
                      {tr(item.matched_document_id ? "Upload Replacement" : "Upload")}
                    </Link>
                  )}
                  {item.is_satisfied && (
                    <span className="inline-flex items-center gap-1 text-xs font-semibold text-gov-tealDark">
                      <CheckCircle2 className="h-4 w-4" aria-hidden="true" /> {tr("Ready")} </span>
                  )}
                </div>
              </div>
            );
          })}
        </div>
      )}
    </section>
  );
}
