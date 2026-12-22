import { Building2, Calendar, Eye, Hash } from "lucide-react";
import { Link } from "react-router-dom";
import { TrackingStatusBadge, VerificationSourceBadge } from "./TrackingStatusBadge";
import { useLanguage } from "../context/LanguageContext";

export default function ApplicationStatusCard({ item }) {
  const { tr } = useLanguage();
  return (
    <article className="flex flex-col justify-between rounded-xl bg-white p-5 shadow-sm ring-1 ring-slate-200 transition hover:ring-gov-teal/50">
      <div className="space-y-3">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <TrackingStatusBadge status={item.current_status} />
          <VerificationSourceBadge verificationStatus={item.verification_status} />
        </div>

        <div>
          <h2 className="text-base font-bold text-gov-navy">{item.scheme_name}</h2>
          {item.department && (
            <p className="mt-0.5 flex items-center gap-1.5 text-xs text-slate-600">
              <Building2 className="h-3.5 w-3.5 text-gov-teal shrink-0" aria-hidden="true" />
              {item.department}
            </p>
          )}
        </div>

        <dl className="grid grid-cols-1 gap-1.5 text-xs text-slate-600 sm:grid-cols-2">
          <div className="flex items-center gap-1.5">
            <Hash className="h-3.5 w-3.5 text-slate-400" aria-hidden="true" />
            <span> {tr("Ref:")} <strong className="text-gov-navy">{item.tracking_reference || tr("Not assigned")}</strong>
            </span>
          </div>
          <div className="flex items-center gap-1.5">
            <Calendar className="h-3.5 w-3.5 text-slate-400" aria-hidden="true" />
            <span> {tr("Submitted:")}{" "}
              {item.submission_date
                ? new Date(item.submission_date).toLocaleDateString()
                : tr("Not recorded")}
            </span>
          </div>
        </dl>

        {item.status_description && (
          <p className="rounded-lg bg-slate-50 px-3 py-2 text-xs text-slate-700">
            {item.status_description}
          </p>
        )}
      </div>

      <div className="mt-4 flex flex-wrap items-center justify-between gap-2 border-t border-slate-100 pt-3 text-xs">
        <span className="text-slate-500"> {tr("Updated:")} {new Date(item.updated_at).toLocaleString()}
        </span>
        <Link
          to={`/tracking/${item.application_id}`}
          className="inline-flex items-center gap-1.5 rounded-lg bg-gov-navy px-3.5 py-1.5 text-xs font-semibold text-white hover:bg-gov-blue"
        >
          <Eye className="h-3.5 w-3.5" aria-hidden="true" /> {tr("View Details")} </Link>
      </div>
    </article>
  );
}
