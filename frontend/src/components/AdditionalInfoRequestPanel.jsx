import { useState } from "react";
import { AlertTriangle, CheckCircle2, FileText, FileUp, Loader2 } from "lucide-react";
import { Link } from "react-router-dom";
import DocumentStatusBadge from "./DocumentStatusBadge";
import { useLanguage } from "../context/LanguageContext";

export default function AdditionalInfoRequestPanel({
  schemeId,
  additionalInfoRequest,
  relatedDocuments = [],
  onRecordAction,
  isSubmitting = false,
}) {
  const { tr } = useLanguage();
  const [actionNotes, setActionNotes] = useState("");
  const [validationErr, setValidationErr] = useState("");

  if (!additionalInfoRequest) return null;

  async function handleSubmit(e) {
    e.preventDefault();
    if (!actionNotes.trim() || actionNotes.trim().length < 3) {
      setValidationErr("Please describe the action or document you provided (min 3 characters).");
      return;
    }
    setValidationErr("");
    await onRecordAction(actionNotes.trim());
    setActionNotes("");
  }

  return (
    <section className="rounded-xl border border-amber-300 bg-amber-50 p-5 space-y-4">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <h2 className="flex items-center gap-2 text-base font-bold text-amber-900">
            <AlertTriangle className="h-5 w-5 text-amber-700" aria-hidden="true" /> {tr("Additional Information Requested")} </h2>
          {additionalInfoRequest.instructions && (
            <p className="mt-1.5 text-sm text-amber-900">{additionalInfoRequest.instructions}</p>
          )}
          {additionalInfoRequest.requested_document && (
            <p className="mt-1 text-xs font-semibold text-amber-800"> {tr("Requested Document / Info:")} {additionalInfoRequest.requested_document}
            </p>
          )}
        </div>

        <div className="flex flex-wrap gap-2">
          <Link
            to={`/schemes/${schemeId}/documents`}
            className="inline-flex items-center gap-1.5 rounded-lg bg-white px-3 py-1.5 text-xs font-semibold text-gov-navy ring-1 ring-amber-300 hover:bg-amber-100"
          >
            <FileText className="h-3.5 w-3.5 text-gov-teal" aria-hidden="true" /> {tr("Scheme Document Checklist")} </Link>
          <Link
            to="/documents/upload"
            className="inline-flex items-center gap-1.5 rounded-lg bg-gov-teal px-3 py-1.5 text-xs font-semibold text-white hover:bg-gov-tealDark"
          >
            <FileUp className="h-3.5 w-3.5" aria-hidden="true" /> {tr("Upload / Replace Document")} </Link>
        </div>
      </div>

      {relatedDocuments.length > 0 && (
        <div className="rounded-lg bg-white/80 p-3.5 ring-1 ring-amber-200 space-y-2">
          <p className="text-xs font-semibold text-gov-navy">{tr("Relevant Uploaded Documents:")}</p>
          <ul className="space-y-1.5 text-xs">
            {relatedDocuments.map((doc) => (
              <li key={doc.document_id} className="flex flex-wrap items-center justify-between gap-2">
                <Link
                  to={`/documents/${doc.document_id}`}
                  className="font-medium text-gov-blue hover:underline"
                >
                  {doc.document_title}
                </Link>
                <DocumentStatusBadge status={doc.status} />
              </li>
            ))}
          </ul>
        </div>
      )}

      {additionalInfoRequest.action_completed ? (
        <div className="flex items-start gap-2 rounded-lg border border-emerald-200 bg-emerald-50 p-3 text-xs text-emerald-800">
          <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0" aria-hidden="true" />
          <div>
            <p className="font-semibold">{tr("Citizen Action Recorded")}</p>
            <p className="mt-0.5">{additionalInfoRequest.action_notes}</p>
          </div>
        </div>
      ) : (
        <form onSubmit={handleSubmit} className="space-y-2 border-t border-amber-200 pt-3">
          <label htmlFor="additional-info-action" className="block text-xs font-semibold text-amber-900"> {tr("Record Action Taken (Citizen Reported)")} </label>
          <div className="flex flex-col gap-2 sm:flex-row">
            <input
              id="additional-info-action"
              type="text"
              value={actionNotes}
              onChange={(e) => {
                setActionNotes(e.target.value);
                setValidationErr("");
              }}
              placeholder="e.g., Uploaded updated Income Certificate and submitted on portal"
              className="flex-1 rounded-lg border border-amber-300 bg-white px-3 py-2 text-xs text-slate-900 focus:border-gov-teal focus:outline-none focus:ring-2 focus:ring-gov-teal/20"
            />
            <button
              type="submit"
              disabled={isSubmitting}
              className="inline-flex shrink-0 items-center justify-center gap-1.5 rounded-lg bg-gov-navy px-4 py-2 text-xs font-semibold text-white hover:bg-gov-blue disabled:opacity-60"
            >
              {isSubmitting && <Loader2 className="h-3.5 w-3.5 animate-spin" aria-hidden="true" />} {tr("Record Action Completed")} </button>
          </div>
          {validationErr && <p className="text-xs font-medium text-red-700">{validationErr}</p>}
        </form>
      )}
    </section>
  );
}
