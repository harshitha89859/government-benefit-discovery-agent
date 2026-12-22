import { Clock } from "lucide-react";
import { TrackingStatusBadge, VerificationSourceBadge } from "./TrackingStatusBadge";
import { useLanguage } from "../context/LanguageContext";

export default function ApplicationTimeline({ entries = [] }) {
  const { tr } = useLanguage();
  if (entries.length === 0) {
    return (
      <div className="rounded-xl border border-dashed border-slate-300 bg-slate-50 p-6 text-center text-xs text-slate-500"> {tr("No timeline events have been recorded yet.")} </div>
    );
  }

  return (
    <ol className="relative space-y-5 border-l-2 border-slate-200 pl-5">
      {entries.map((entry) => (
        <li key={entry.id} className="relative">
          <span
            className="absolute -left-[27px] top-1 flex h-4 w-4 items-center justify-center rounded-full bg-gov-teal ring-4 ring-white"
            aria-hidden="true"
          />
          <div className="rounded-xl border border-slate-200 bg-slate-50/70 p-4 space-y-2">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div className="flex flex-wrap items-center gap-2">
                <span className="text-sm font-bold text-gov-navy">{entry.event_title}</span>
                <TrackingStatusBadge status={entry.new_status} />
                <VerificationSourceBadge verificationStatus={entry.verification_status} />
              </div>
              <span className="inline-flex items-center gap-1 text-xs text-slate-500">
                <Clock className="h-3.5 w-3.5" aria-hidden="true" />
                {new Date(entry.timestamp).toLocaleString()}
              </span>
            </div>

            {entry.description && (
              <p className="text-xs leading-relaxed text-slate-700">{entry.description}</p>
            )}

            <p className="text-[11px] text-slate-500"> {tr("Source:")} <strong>{entry.update_source}</strong>
              {entry.previous_status ? ` • Previous: ${entry.previous_status}` : ""}
            </p>
          </div>
        </li>
      ))}
    </ol>
  );
}
