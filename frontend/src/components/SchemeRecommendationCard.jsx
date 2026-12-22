import {
  ArrowRight,
  Building2,
  MapPin,
  ShieldCheck,
  Sparkles,
} from "lucide-react";
import { Link } from "react-router-dom";
import { useLanguage } from "../context/LanguageContext";

function conciseText(text, maxLength = 115) {
  if (!text) return "";
  const cleaned = text.trim().replace(/\s+/g, " ");
  if (cleaned.length <= maxLength) return cleaned;
  const sliced = cleaned.slice(0, maxLength);
  const lastSpace = sliced.lastIndexOf(" ");
  return `${(lastSpace > 40 ? sliced.slice(0, lastSpace) : sliced).trim()}...`;
}

export default function SchemeRecommendationCard({ scheme }) {
  const { tr } = useLanguage();
  const schemeId = scheme.scheme_id || scheme.id;
  const isVerified = scheme.verification_status === "verified";
  const stateLabel = scheme.applicable_state || "All India";
  const highlightNote = scheme.why_recommended || scheme.match_reason;

  return (
    <article className="flex flex-col justify-between rounded-xl bg-white p-5 shadow-sm ring-1 ring-slate-200 transition hover:shadow-md">
      <div className="space-y-3">
        {/* Compact Header Badges */}
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div className="flex flex-wrap items-center gap-1.5">
            <span className="rounded-full bg-gov-navy/10 px-2.5 py-0.5 text-xs font-semibold text-gov-navy">
              {scheme.category}
            </span>
            <span className="inline-flex items-center gap-1 rounded-full bg-slate-100 px-2.5 py-0.5 text-xs font-medium text-slate-700">
              <MapPin className="h-3 w-3 text-gov-teal" aria-hidden="true" />
              {tr(stateLabel)}
            </span>
          </div>

          {isVerified && (
            <span className="inline-flex items-center gap-1 rounded-full bg-teal-50 px-2.5 py-0.5 text-xs font-semibold text-gov-tealDark ring-1 ring-teal-200">
              <ShieldCheck className="h-3 w-3" aria-hidden="true" />
              {tr("Verified")}
            </span>
          )}
          {scheme.eligibility_match === "occupation_match" && (
            <span className="inline-flex items-center gap-1 rounded-full bg-indigo-50 px-2.5 py-0.5 text-xs font-semibold text-indigo-700 ring-1 ring-indigo-200">
              {tr("Occupation Match")}
            </span>
          )}
        </div>

        {/* Title & Department */}
        <div>
          <h3 className="text-base font-bold leading-snug text-gov-navy">{scheme.scheme_name}</h3>
          <p className="mt-0.5 flex items-center gap-1.5 text-xs text-slate-500">
            <Building2 className="h-3.5 w-3.5 shrink-0 text-slate-400" aria-hidden="true" />
            <span className="truncate">{scheme.department}</span>
          </p>
        </div>

        {/* Short Match Pill */}
        {highlightNote && (
          <p className="flex items-start gap-1.5 rounded-lg bg-teal-50/80 px-3 py-2 text-xs text-gov-tealDark">
            <Sparkles className="mt-0.5 h-3.5 w-3.5 shrink-0" aria-hidden="true" />
            <span>{conciseText(highlightNote, 120)}</span>
          </p>
        )}

        {/* Short & Sweet Key Points */}
        <ul className="space-y-1.5 text-xs text-slate-700">
          <li>
            <span className="font-semibold text-gov-navy">{tr("Benefit:")} </span>
            <span>{conciseText(scheme.benefits, 110)}</span>
          </li>
          <li>
            <span className="font-semibold text-gov-navy">{tr("Eligibility:")} </span>
            <span className="text-slate-600">{conciseText(scheme.eligibility_summary, 110)}</span>
          </li>
        </ul>
      </div>

      {/* Footer Actions */}
      <div className="mt-4 flex flex-wrap items-center justify-end gap-2 border-t border-slate-100 pt-3">
        <Link
          to={`/schemes/${schemeId}/apply`}
          className="inline-flex items-center gap-1.5 rounded-lg bg-gov-teal px-3 py-1.5 text-xs font-semibold text-white transition hover:bg-gov-tealDark"
        >
          {tr("Apply Now")}
        </Link>
        <Link
          to={`/schemes/${schemeId}`}
          className="inline-flex items-center gap-1.5 rounded-lg bg-gov-navy px-3 py-1.5 text-xs font-semibold text-white transition hover:bg-gov-blue"
        > {tr("View Details")} <ArrowRight className="h-3.5 w-3.5" aria-hidden="true" />
        </Link>
      </div>
    </article>
  );
}
