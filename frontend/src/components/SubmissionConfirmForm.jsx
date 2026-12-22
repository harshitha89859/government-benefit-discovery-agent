import { useState } from "react";
import { CheckCircle2, Info, Loader2, Upload } from "lucide-react";
import { useLanguage } from "../context/LanguageContext";

export default function SubmissionConfirmForm({
  defaultPortalName = "",
  initialRecord = null,
  isBusy = false,
  disabled = false,
  onSubmit,
  onCancelEdit = null,
}) {
  const { tr } = useLanguage();
  const [referenceNumber, setReferenceNumber] = useState(
    initialRecord?.reference_number || ""
  );
  const [submissionDate, setSubmissionDate] = useState(
    initialRecord?.submission_date
      ? initialRecord.submission_date.slice(0, 10)
      : new Date().toISOString().slice(0, 10)
  );
  const [portalName, setPortalName] = useState(
    initialRecord?.portal_name || defaultPortalName
  );
  const [notes, setNotes] = useState(initialRecord?.submission_notes || "");
  const [ackFile, setAckFile] = useState(null);
  const [validationErr, setValidationErr] = useState("");

  async function handleSubmit(e) {
    e.preventDefault();
    if (!referenceNumber.trim() || referenceNumber.trim().length < 3) {
      setValidationErr(tr("Enter a valid application reference number (at least 3 characters)."));
      return;
    }
    if (!submissionDate) {
      setValidationErr(tr("Select the submission date."));
      return;
    }
    if (new Date(submissionDate) > new Date()) {
      setValidationErr(tr("Submission date cannot be in the future."));
      return;
    }
    if (!portalName.trim() || portalName.trim().length < 2) {
      setValidationErr(tr("Enter the official portal name."));
      return;
    }

    setValidationErr("");
    await onSubmit({
      reference_number: referenceNumber.trim(),
      submission_date: `${submissionDate}T00:00:00Z`,
      portal_name: portalName.trim(),
      submission_notes: notes.trim() || null,
      acknowledgement_file: ackFile,
    });
  }

  return (
    <form onSubmit={handleSubmit} className="rounded-xl bg-white p-6 shadow-sm ring-1 ring-slate-200 space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-100 pb-3">
        <div>
          <h2 className="text-base font-bold text-gov-navy">
            {tr(initialRecord ? "Edit Recorded Submission Details" : "4. Record Official Portal Submission Details")}
          </h2>
          <p className="mt-0.5 text-xs text-slate-500">
            {tr("Complete this after finishing submission on the official government portal.")}
          </p>
        </div>
        <span className="rounded-full bg-slate-100 px-3 py-1 text-[11px] font-semibold text-slate-700 ring-1 ring-slate-300"> {tr("Citizen-Reported Submission")} </span>
      </div>

      <div className="flex items-start gap-2 rounded-lg border border-sky-200 bg-sky-50 p-3 text-xs text-sky-900">
        <Info className="mt-0.5 h-4 w-4 shrink-0 text-sky-700" aria-hidden="true" />
        <p>
          {tr("Records saved here are labeled Citizen-Reported Submission unless verified independently by an authorized official integration. Never enter fabricated reference numbers.")}
        </p>
      </div>

      <div className="grid gap-4 sm:grid-cols-2">
        <div>
          <label htmlFor="sub-ref-number" className="block text-xs font-semibold text-slate-700">
            {tr("Application Reference Number *")}
          </label>
          <input
            id="sub-ref-number"
            type="text"
            disabled={disabled}
            value={referenceNumber}
            onChange={(e) => {
              setReferenceNumber(e.target.value);
              setValidationErr("");
            }}
            placeholder="e.g., PMK-2026-881234"
            className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm text-slate-900 focus:border-gov-teal focus:outline-none focus:ring-2 focus:ring-gov-teal/20 disabled:bg-slate-100"
          />
        </div>

        <div>
          <label htmlFor="sub-date" className="block text-xs font-semibold text-slate-700">
            {tr("Submission Date *")}
          </label>
          <input
            id="sub-date"
            type="date"
            disabled={disabled}
            value={submissionDate}
            onChange={(e) => {
              setSubmissionDate(e.target.value);
              setValidationErr("");
            }}
            className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm text-slate-900 focus:border-gov-teal focus:outline-none focus:ring-2 focus:ring-gov-teal/20 disabled:bg-slate-100"
          />
        </div>

        <div className="sm:col-span-2">
          <label htmlFor="sub-portal-name" className="block text-xs font-semibold text-slate-700">
            {tr("Official Portal Name *")}
          </label>
          <input
            id="sub-portal-name"
            type="text"
            disabled={disabled}
            value={portalName}
            onChange={(e) => {
              setPortalName(e.target.value);
              setValidationErr("");
            }}
            className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm text-slate-900 focus:border-gov-teal focus:outline-none focus:ring-2 focus:ring-gov-teal/20 disabled:bg-slate-100"
          />
        </div>

        <div className="sm:col-span-2">
          <label htmlFor="sub-ack-file" className="block text-xs font-semibold text-slate-700">
            {tr("Optional Acknowledgement Receipt (PDF / JPG / PNG, stored privately in Document Vault)")}
          </label>
          <div className="mt-1 flex items-center gap-3 rounded-lg border border-dashed border-slate-300 bg-slate-50 p-3">
            <Upload className="h-4 w-4 text-gov-teal shrink-0" aria-hidden="true" />
            <input
              id="sub-ack-file"
              type="file"
              accept=".pdf,.jpg,.jpeg,.png"
              disabled={disabled}
              onChange={(e) => setAckFile(e.target.files?.[0] || null)}
              className="text-xs text-slate-700"
            />
          </div>
        </div>

        <div className="sm:col-span-2">
          <label htmlFor="sub-notes" className="block text-xs font-semibold text-slate-700">
            {tr("Additional Notes (Optional)")}
          </label>
          <textarea
            id="sub-notes"
            rows={2}
            disabled={disabled}
            value={notes}
            onChange={(e) => setNotes(e.target.value)}
            placeholder={tr("Optional portal acknowledgement remarks or CSC receipt details...")}
            className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm text-slate-900 focus:border-gov-teal focus:outline-none focus:ring-2 focus:ring-gov-teal/20 disabled:bg-slate-100"
          />
        </div>
      </div>

      {validationErr && <p className="text-xs font-medium text-red-600">{validationErr}</p>}

      <div className="flex flex-wrap justify-end gap-2">
        {onCancelEdit && (
          <button
            type="button"
            onClick={onCancelEdit}
            className="rounded-lg border border-slate-300 px-4 py-2 text-xs font-semibold text-slate-700 hover:bg-slate-50"
          > {tr("Cancel")} </button>
        )}
        <button
          type="submit"
          disabled={isBusy || disabled}
          className="inline-flex items-center gap-2 rounded-lg bg-gov-teal px-5 py-2.5 text-sm font-semibold text-white hover:bg-gov-tealDark disabled:opacity-60"
        >
          {isBusy ? (
            <Loader2 className="h-4 w-4 animate-spin" aria-hidden="true" />
          ) : (
            <CheckCircle2 className="h-4 w-4" aria-hidden="true" />
          )}
          {initialRecord ? "Save Updated Submission" : "Record Citizen-Reported Submission"}
        </button>
      </div>
    </form>
  );
}
