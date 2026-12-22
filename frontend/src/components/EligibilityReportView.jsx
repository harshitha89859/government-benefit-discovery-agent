import {
  AlertCircle,
  AlertTriangle,
  Calendar,
  CheckCircle2,
  FileText,
  HelpCircle,
  Info,
  Loader2,
  RefreshCw,
  ShieldAlert,
  Sparkles,
  UserCheck,
  XCircle,
} from "lucide-react";
import { Link } from "react-router-dom";
import { useLanguage } from "../context/LanguageContext";

const OVERALL_STYLES = {
  POTENTIALLY_ELIGIBLE: {
    label: "Potentially Eligible",
    badge: "bg-teal-50 text-gov-tealDark ring-1 ring-teal-200",
    banner: "border-teal-200 bg-teal-50/70",
    icon: CheckCircle2,
    iconColor: "text-gov-teal",
  },
  NOT_ELIGIBLE: {
    label: "Not Eligible",
    badge: "bg-red-50 text-red-700 ring-1 ring-red-200",
    banner: "border-red-200 bg-red-50/70",
    icon: XCircle,
    iconColor: "text-red-600",
  },
  NEEDS_MORE_INFORMATION: {
    label: "Needs More Information",
    badge: "bg-amber-50 text-amber-800 ring-1 ring-amber-200",
    banner: "border-amber-200 bg-amber-50/70",
    icon: HelpCircle,
    iconColor: "text-amber-600",
  },
  NEEDS_MANUAL_REVIEW: {
    label: "Needs Manual Review",
    badge: "bg-slate-100 text-gov-navy ring-1 ring-slate-300",
    banner: "border-slate-300 bg-slate-50",
    icon: ShieldAlert,
    iconColor: "text-gov-slate",
  },
};

const CONDITION_BADGES = {
  SATISFIED: { label: "Satisfied", cls: "bg-teal-50 text-gov-tealDark" },
  NOT_SATISFIED: { label: "Not Satisfied", cls: "bg-red-50 text-red-700" },
  UNKNOWN: { label: "Unknown", cls: "bg-amber-50 text-amber-800" },
  NEEDS_MANUAL_REVIEW: { label: "Manual Review", cls: "bg-slate-100 text-slate-700" },
};

function formatValue(val) {
  if (val === null || val === undefined || val === "") return "—";
  if (Array.isArray(val)) return val.join(", ");
  if (typeof val === "boolean") return val ? "Yes" : "No";
  return String(val);
}

export function getOverallResultMeta(overallResult) {
  return OVERALL_STYLES[overallResult] || OVERALL_STYLES.NEEDS_MANUAL_REVIEW;
}

export default function EligibilityReportView({
  report,
  onRecheck,
  isRechecking = false,
}) {
  const { tr } = useLanguage();
  if (!report) return null;

  const meta = getOverallResultMeta(report.overall_result);
  const StatusIcon = meta.icon;

  return (
    <div className="space-y-6">
      {/* Overall Result Summary Card */}
      <section className={`rounded-2xl border p-6 shadow-sm ${meta.banner}`}>
        <div className="flex flex-col gap-4 sm:flex-row sm:items-start sm:justify-between">
          <div className="space-y-2">
            <div className="flex flex-wrap items-center gap-2">
              <span
                className={`inline-flex items-center gap-1.5 rounded-full px-3 py-1 text-xs font-bold ${meta.badge}`}
              >
                <StatusIcon className={`h-4 w-4 ${meta.iconColor}`} aria-hidden="true" />
                {tr(meta.label)}
              </span>
              <span className="rounded-full bg-white/80 px-2.5 py-1 text-xs font-medium text-slate-600 ring-1 ring-slate-200"> {tr("Rule v")}{report.rule_version}
              </span>
            </div>

            <h2 className="text-xl font-bold text-gov-navy">{report.scheme_name}</h2>
            <p className="text-sm leading-relaxed text-slate-700">{report.simple_explanation}</p>
          </div>

          <div className="flex flex-wrap items-center gap-2 self-start">
            {report.overall_result === "POTENTIALLY_ELIGIBLE" && (
              <>
                <Link
                  to={`/schemes/${report.scheme_id}/documents`}
                  className="inline-flex shrink-0 items-center gap-2 rounded-lg bg-gov-teal px-4 py-2 text-xs font-semibold text-white shadow-sm hover:bg-gov-tealDark"
                >
                  <FileText className="h-3.5 w-3.5" aria-hidden="true" /> {tr("View Required Documents")} </Link>
                <Link
                  to={`/schemes/${report.scheme_id}/apply`}
                  className="inline-flex shrink-0 items-center gap-2 rounded-lg border border-gov-teal bg-white px-4 py-2 text-xs font-semibold text-gov-tealDark shadow-sm hover:bg-teal-50"
                >
                  <Sparkles className="h-3.5 w-3.5" aria-hidden="true" /> {tr("Prepare Application (Auto-Fill)")} </Link>
              </>
            )}
            {onRecheck && (
              <button
                type="button"
                onClick={onRecheck}
                disabled={isRechecking}
                className="inline-flex shrink-0 items-center gap-2 rounded-lg bg-gov-navy px-4 py-2 text-xs font-semibold text-white shadow-sm hover:bg-gov-blue disabled:opacity-60"
              >
                {isRechecking ? (
                  <Loader2 className="h-3.5 w-3.5 animate-spin" aria-hidden="true" />
                ) : (
                  <RefreshCw className="h-3.5 w-3.5" aria-hidden="true" />
                )} {tr("Recheck Eligibility")} </button>
            )}
          </div>
        </div>

        <p className="mt-4 flex items-start gap-2 border-t border-slate-200/70 pt-3 text-xs text-slate-600">
          <Info className="mt-0.5 h-3.5 w-3.5 shrink-0 text-gov-slate" aria-hidden="true" />
          <span>{report.disclaimer}</span>
        </p>
      </section>

      {/* Missing Information Callout */}
      {report.missing_information?.length > 0 && (
        <section className="rounded-xl border border-amber-200 bg-amber-50 p-5">
          <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
            <div>
              <h3 className="flex items-center gap-2 text-sm font-bold text-amber-900">
                <AlertCircle className="h-4 w-4 text-amber-700" aria-hidden="true" /> {tr("Missing Information Needed")} </h3>
              <p className="mt-1 text-xs text-amber-800"> {tr("Unprovided profile fields are never counted as a failure. Update your Citizen Profile and recheck.")} </p>
            </div>
            <Link
              to="/profile/edit"
              className="inline-flex shrink-0 items-center gap-1.5 rounded-lg bg-gov-navy px-3.5 py-2 text-xs font-semibold text-white hover:bg-gov-blue"
            >
              <UserCheck className="h-3.5 w-3.5" aria-hidden="true" /> {tr("Update Citizen Profile")} </Link>
          </div>
          <ul className="mt-3 space-y-1.5 text-xs text-amber-950">
            {report.missing_information.map((item) => (
              <li key={item.profile_field} className="flex items-start gap-2">
                <span className="font-semibold">• {item.criterion_name}:</span>
                <span>{item.prompt}</span>
              </li>
            ))}
          </ul>
        </section>
      )}

      {/* Condition-by-Condition Evaluation Table */}
      <section className="overflow-hidden rounded-xl bg-white shadow-sm ring-1 ring-slate-200">
        <div className="border-b border-slate-100 px-5 py-4">
          <h3 className="text-base font-semibold text-gov-navy"> {tr("Eligibility Condition Breakdown")} </h3>
        </div>

        {report.details?.length === 0 ? (
          <div className="p-6 text-sm text-slate-600"> {tr("No structured machine-readable criteria are published yet for this scheme.")} </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="bg-slate-50 text-xs font-semibold uppercase tracking-wide text-slate-500">
                <tr>
                  <th className="px-5 py-3">{tr("Eligibility Condition")}</th>
                  <th className="px-5 py-3">{tr("Citizen Information")}</th>
                  <th className="px-5 py-3">{tr("Required Rule")}</th>
                  <th className="px-5 py-3">{tr("Result")}</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {report.details.map((row) => {
                  const badge =
                    CONDITION_BADGES[row.evaluation_result] ||
                    CONDITION_BADGES.NEEDS_MANUAL_REVIEW;
                  return (
                    <tr key={row.id || row.criterion_name} className="hover:bg-slate-50/70">
                      <td className="px-5 py-3.5">
                        <p className="font-semibold text-gov-navy">{row.criterion_name}</p>
                        <p className="mt-0.5 text-xs text-slate-500">{row.explanation}</p>
                      </td>
                      <td className="px-5 py-3.5 text-xs font-medium text-slate-700">
                        {formatValue(row.actual_value)}
                      </td>
                      <td className="px-5 py-3.5 text-xs text-slate-600">
                        <span className="font-mono">{row.operator}</span>{" "}
                        {row.expected_value !== null && row.expected_value !== undefined
                          ? formatValue(row.expected_value)
                          : ""}
                      </td>
                      <td className="px-5 py-3.5">
                        <span
                          className={`inline-flex rounded-full px-2.5 py-0.5 text-xs font-semibold ${badge.cls}`}
                        >
                          {tr(badge.label)}
                        </span>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}
      </section>

      {/* Satisfied / Not Satisfied / Recommendations */}
      <div className="grid gap-4 md:grid-cols-2">
        <section className="rounded-xl bg-white p-5 shadow-sm ring-1 ring-slate-200">
          <h3 className="flex items-center gap-2 text-sm font-semibold text-gov-navy">
            <CheckCircle2 className="h-4 w-4 text-gov-teal" aria-hidden="true" /> {tr("Conditions Satisfied (")}{report.satisfied_conditions?.length || 0})
          </h3>
          {report.satisfied_conditions?.length > 0 ? (
            <ul className="mt-3 space-y-1.5 text-xs text-slate-700">
              {report.satisfied_conditions.map((item) => (
                <li key={item}>• {item}</li>
              ))}
            </ul>
          ) : (
            <p className="mt-2 text-xs text-slate-500">{tr("No conditions satisfied yet.")}</p>
          )}
        </section>

        <section className="rounded-xl bg-white p-5 shadow-sm ring-1 ring-slate-200">
          <h3 className="flex items-center gap-2 text-sm font-semibold text-gov-navy">
            <XCircle className="h-4 w-4 text-red-600" aria-hidden="true" /> {tr("Conditions Not Satisfied (")}{report.unsatisfied_conditions?.length || 0})
          </h3>
          {report.unsatisfied_conditions?.length > 0 ? (
            <ul className="mt-3 space-y-1.5 text-xs text-red-700">
              {report.unsatisfied_conditions.map((item) => (
                <li key={item}>• {item}</li>
              ))}
            </ul>
          ) : (
            <p className="mt-2 text-xs text-slate-500">{tr("No unsatisfied conditions detected.")}</p>
          )}
        </section>

        {report.manual_review_conditions?.length > 0 && (
          <section className="rounded-xl bg-white p-5 shadow-sm ring-1 ring-slate-200">
            <h3 className="flex items-center gap-2 text-sm font-semibold text-gov-navy">
              <AlertTriangle className="h-4 w-4 text-amber-600" aria-hidden="true" /> {tr("Requires Manual Verification (")}{report.manual_review_conditions.length})
            </h3>
            <ul className="mt-3 space-y-1.5 text-xs text-slate-700">
              {report.manual_review_conditions.map((item) => (
                <li key={item}>• {item}</li>
              ))}
            </ul>
          </section>
        )}

        <section className="rounded-xl bg-white p-5 shadow-sm ring-1 ring-slate-200">
          <h3 className="text-sm font-semibold text-gov-navy">{tr("Recommendations & Next Steps")}</h3>
          <ul className="mt-3 space-y-1.5 text-xs text-slate-700">
            {(report.recommendations || []).map((rec, idx) => (
              <li key={idx}>• {rec}</li>
            ))}
          </ul>
          <div className="mt-4 flex flex-wrap items-center justify-between gap-2 border-t border-slate-100 pt-3 text-xs text-slate-500">
            <span> {tr("Evaluated")} {new Date(report.evaluated_at).toLocaleString()}
            </span>
            {report.rules_last_verified_at && (
              <span className="inline-flex items-center gap-1">
                <Calendar className="h-3.5 w-3.5" aria-hidden="true" /> {tr("Rules verified")} {new Date(report.rules_last_verified_at).toLocaleDateString()}
              </span>
            )}
          </div>
        </section>
      </div>
    </div>
  );
}
