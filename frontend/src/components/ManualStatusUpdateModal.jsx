import { useState } from "react";
import { Info, Loader2, X } from "lucide-react";
import { TRACKING_STATUS_OPTIONS } from "./TrackingStatusBadge";
import { useLanguage } from "../context/LanguageContext";

export default function ManualStatusUpdateModal({
  open,
  currentStatus,
  isBusy = false,
  onSubmit,
  onClose,
}) {
  const { tr } = useLanguage();
  const [newStatus, setNewStatus] = useState(currentStatus || "UNDER_REVIEW");
  const [description, setDescription] = useState("");
  const [requestedDoc, setRequestedDoc] = useState("");
  const [updateDate, setUpdateDate] = useState("");
  const [errMsg, setErrMsg] = useState("");

  if (!open) return null;

  async function handleSubmit(e) {
    e.preventDefault();
    if (!description.trim() || description.trim().length < 3) {
      setErrMsg("Enter a status note or portal observation (at least 3 characters).");
      return;
    }
    setErrMsg("");
    await onSubmit({
      new_status: newStatus,
      description: description.trim(),
      update_date: updateDate ? new Date(updateDate).toISOString() : null,
      requested_document:
        newStatus === "ADDITIONAL_INFORMATION_REQUIRED" && requestedDoc.trim()
          ? requestedDoc.trim()
          : null,
    });
  }

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/50 p-4"
      role="dialog"
      aria-modal="true"
      aria-labelledby="manual-status-modal-title"
    >
      <div className="w-full max-w-lg rounded-2xl bg-white p-6 shadow-xl ring-1 ring-slate-200 space-y-4">
        <div className="flex items-center justify-between border-b border-slate-100 pb-3">
          <h2 id="manual-status-modal-title" className="text-base font-bold text-gov-navy"> {tr("Record Official Portal Status Manually")} </h2>
          <button
            type="button"
            onClick={onClose}
            aria-label={tr("Close modal")}
            className="rounded-lg p-1 text-slate-400 hover:bg-slate-100 hover:text-slate-600"
          >
            <X className="h-5 w-5" aria-hidden="true" />
          </button>
        </div>

        <div className="flex items-start gap-2 rounded-lg border border-sky-200 bg-sky-50 p-3 text-xs text-sky-900">
          <Info className="mt-0.5 h-4 w-4 shrink-0 text-sky-700" aria-hidden="true" />
          <p>
            {tr("Manual updates are saved strictly as Citizen Reported unless verified by an administrator.")}
          </p>
        </div>

        <form onSubmit={handleSubmit} className="space-y-3">
          <div>
            <label htmlFor="manual-status-select" className="block text-xs font-medium text-slate-700"> {tr("Observed Status *")} </label>
            <select
              id="manual-status-select"
              value={newStatus}
              onChange={(e) => setNewStatus(e.target.value)}
              className="mt-1 w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm text-slate-900 focus:border-gov-teal focus:outline-none focus:ring-2 focus:ring-gov-teal/20"
            >
              {TRACKING_STATUS_OPTIONS.map((opt) => (
                <option key={opt.value} value={opt.value}>
                  {tr(opt.label)}
                </option>
              ))}
            </select>
          </div>

          {newStatus === "ADDITIONAL_INFORMATION_REQUIRED" && (
            <div>
              <label htmlFor="manual-req-doc" className="block text-xs font-medium text-slate-700"> {tr("Requested Document / Clarification (Optional)")} </label>
              <input
                id="manual-req-doc"
                type="text"
                value={requestedDoc}
                onChange={(e) => setRequestedDoc(e.target.value)}
                placeholder={tr("e.g., Updated Income Certificate")}
                className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm text-slate-900 focus:border-gov-teal focus:outline-none focus:ring-2 focus:ring-gov-teal/20"
              />
            </div>
          )}

          <div>
            <label htmlFor="manual-update-date" className="block text-xs font-medium text-slate-700"> {tr("Observed Date (Optional)")} </label>
            <input
              id="manual-update-date"
              type="date"
              value={updateDate}
              onChange={(e) => setUpdateDate(e.target.value)}
              className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm text-slate-900 focus:border-gov-teal focus:outline-none focus:ring-2 focus:ring-gov-teal/20"
            />
          </div>

          <div>
            <label htmlFor="manual-description" className="block text-xs font-medium text-slate-700"> {tr("Status Description / Portal Remarks *")} </label>
            <textarea
              id="manual-description"
              rows={3}
              value={description}
              onChange={(e) => {
                setDescription(e.target.value);
                setErrMsg("");
              }}
              placeholder={tr("Describe the status message displayed on the official portal...")}
              className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm text-slate-900 focus:border-gov-teal focus:outline-none focus:ring-2 focus:ring-gov-teal/20"
            />
          </div>

          {errMsg && <p className="text-xs font-medium text-red-600">{errMsg}</p>}

          <div className="flex justify-end gap-2 pt-2">
            <button
              type="button"
              onClick={onClose}
              className="rounded-lg border border-slate-300 px-4 py-2 text-xs font-semibold text-slate-700 hover:bg-slate-50"
            > {tr("Cancel")} </button>
            <button
              type="submit"
              disabled={isBusy}
              className="inline-flex items-center gap-1.5 rounded-lg bg-gov-teal px-4 py-2 text-xs font-semibold text-white hover:bg-gov-tealDark disabled:opacity-60"
            >
              {isBusy && <Loader2 className="h-3.5 w-3.5 animate-spin" aria-hidden="true" />} {tr("Save Citizen-Reported Update")} </button>
          </div>
        </form>
      </div>
    </div>
  );
}
