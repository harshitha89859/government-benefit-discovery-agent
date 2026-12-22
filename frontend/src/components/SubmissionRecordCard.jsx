import { useState } from "react";
import {
  Activity,
  Building2,
  Calendar,
  CheckCircle2,
  Download,
  Edit3,
  Hash,
} from "lucide-react";
import { Link } from "react-router-dom";
import { documentService } from "../services/documentService";
import { useLanguage } from "../context/LanguageContext";

export default function SubmissionRecordCard({ record, onEdit }) {
  const { tr } = useLanguage();
  const [downloadErr, setDownloadErr] = useState("");

  if (!record) return null;

  async function handleDownloadReceipt() {
    if (!record.acknowledgement_file_id) return;
    setDownloadErr("");
    try {
      const blob = await documentService.downloadMyDocumentBlob(
        record.acknowledgement_file_id,
        false
      );
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = record.acknowledgement_filename || `receipt-${record.reference_number}.pdf`;
      document.body.appendChild(a);
      a.click();
      a.remove();
      URL.revokeObjectURL(url);
    } catch {
      setDownloadErr("Unable to download private acknowledgement receipt.");
    }
  }

  return (
    <section className="rounded-2xl border border-emerald-200 bg-white p-6 shadow-sm space-y-4">
      <div className="flex flex-wrap items-start justify-between gap-3 border-b border-slate-100 pb-4">
        <div>
          <div className="flex flex-wrap items-center gap-2">
            <span className="inline-flex items-center gap-1.5 rounded-full bg-emerald-50 px-3 py-1 text-xs font-bold text-emerald-700 ring-1 ring-emerald-200">
              <CheckCircle2 className="h-3.5 w-3.5" aria-hidden="true" />
              {record.confirmation_label}
            </span>
          </div>
          <h2 className="mt-2 text-lg font-bold text-gov-navy">{record.scheme_name}</h2>
          <p className="flex items-center gap-1.5 text-xs text-slate-600">
            <Building2 className="h-3.5 w-3.5 text-gov-teal" aria-hidden="true" />
            {record.portal_name}
          </p>
        </div>

        <div className="flex flex-wrap gap-2">
          {onEdit && (
            <button
              type="button"
              onClick={onEdit}
              className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 px-3.5 py-2 text-xs font-semibold text-gov-navy hover:bg-slate-50"
            >
              <Edit3 className="h-3.5 w-3.5" aria-hidden="true" /> {tr("Edit Recorded Details")} </button>
          )}
          <Link
            to={`/tracking/${record.application_id}`}
            className="inline-flex items-center gap-1.5 rounded-lg bg-gov-navy px-4 py-2 text-xs font-semibold text-white hover:bg-gov-blue"
          >
            <Activity className="h-3.5 w-3.5 text-teal-300" aria-hidden="true" /> {tr("Track Application Status")} </Link>
        </div>
      </div>

      <dl className="grid gap-4 text-xs sm:grid-cols-3">
        <div className="rounded-lg bg-slate-50 p-3">
          <dt className="flex items-center gap-1 text-slate-500">
            <Hash className="h-3.5 w-3.5" aria-hidden="true" /> {tr("Reference Number")} </dt>
          <dd className="mt-1 font-bold text-gov-navy">{record.reference_number}</dd>
        </div>
        <div className="rounded-lg bg-slate-50 p-3">
          <dt className="flex items-center gap-1 text-slate-500">
            <Calendar className="h-3.5 w-3.5" aria-hidden="true" /> {tr("Submission Date")} </dt>
          <dd className="mt-1 font-bold text-gov-navy">
            {new Date(record.submission_date).toLocaleDateString()}
          </dd>
        </div>
        <div className="rounded-lg bg-slate-50 p-3">
          <dt className="text-slate-500">{tr("Recorded At")}</dt>
          <dd className="mt-1 font-bold text-gov-navy">
            {new Date(record.submission_recorded_at).toLocaleString()}
          </dd>
        </div>
      </dl>

      {record.submission_notes && (
        <p className="rounded-lg bg-slate-50 p-3 text-xs text-slate-700">
          <strong>{tr("Notes:")}</strong> {record.submission_notes}
        </p>
      )}

      {record.acknowledgement_file_id && (
        <div className="flex flex-wrap items-center justify-between gap-2 rounded-lg border border-slate-200 bg-slate-50 px-4 py-3 text-xs">
          <span>
            <strong>{tr("Acknowledgement Receipt:")}</strong>{" "}
            {record.acknowledgement_filename || "Private receipt file"}
          </span>
          <button
            type="button"
            onClick={handleDownloadReceipt}
            className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-3 py-1.5 font-semibold text-gov-navy hover:bg-slate-100"
          >
            <Download className="h-3.5 w-3.5 text-gov-teal" aria-hidden="true" /> {tr("Download Private Receipt")} </button>
        </div>
      )}

      {downloadErr && <p className="text-xs font-medium text-red-600">{downloadErr}</p>}
    </section>
  );
}
