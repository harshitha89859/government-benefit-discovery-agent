import { useEffect, useState } from "react";
import {
  ArrowRight,
  Calendar,
  ClipboardCheck,
  Compass,
  Loader2,
  RefreshCw,
} from "lucide-react";
import { Link, useNavigate } from "react-router-dom";
import AlertBanner from "../components/AlertBanner";
import { getOverallResultMeta } from "../components/EligibilityReportView";
import PortalShell from "../components/PortalShell";
import { extractApiErrorMessage } from "../services/api";
import { eligibilityService } from "../services/eligibilityService";
import { useLanguage } from "../context/LanguageContext";

export default function AssessmentHistoryPage() {
  const { tr } = useLanguage();
  const navigate = useNavigate();
  const [assessments, setAssessments] = useState([]);
  const [isLoading, setIsLoading] = useState(true);
  const [refreshingId, setRefreshingId] = useState(null);
  const [errorMsg, setErrorMsg] = useState("");

  useEffect(() => {
    let active = true;
    async function loadHistory() {
      setIsLoading(true);
      setErrorMsg("");
      try {
        const data = await eligibilityService.getAssessments();
        if (active) setAssessments(data || []);
      } catch (error) {
        if (active) {
          setErrorMsg(extractApiErrorMessage(error, tr("Unable to load assessment history.")));
        }
      } finally {
        if (active) setIsLoading(false);
      }
    }
    loadHistory();
    return () => {
      active = false;
    };
  }, []);

  async function handleRecheck(assessmentId) {
    setRefreshingId(assessmentId);
    setErrorMsg("");
    try {
      const refreshed = await eligibilityService.refreshAssessment(assessmentId);
      navigate(`/eligibility/assessments/${refreshed.id}`);
    } catch (error) {
      setErrorMsg(extractApiErrorMessage(error, tr("Unable to recheck eligibility.")));
    } finally {
      setRefreshingId(null);
    }
  }

  return (
    <PortalShell>
      <div className="mx-auto max-w-5xl space-y-6">
        <section className="rounded-2xl bg-gradient-to-r from-gov-navy via-gov-blue to-gov-slate p-6 text-white shadow-md">
          <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
            <div>
              <span className="inline-flex items-center gap-1.5 rounded-full bg-gov-teal/20 px-3 py-1 text-xs font-semibold text-teal-200 ring-1 ring-teal-300/30">
                <ClipboardCheck className="h-3.5 w-3.5" aria-hidden="true" /> {tr("Eligibility Assessment History")} </span>
              <h1 className="mt-2.5 text-2xl font-bold tracking-tight"> {tr("Your Previous Eligibility Checks")} </h1>
              <p className="mt-1 text-sm text-slate-200"> {tr("Review past scheme evaluations or recheck eligibility after updating your Citizen Profile.")} </p>
            </div>

            <Link
              to="/discover"
              className="inline-flex shrink-0 items-center gap-2 self-start rounded-lg bg-gov-teal px-4 py-2 text-xs font-semibold text-white hover:bg-gov-tealDark sm:self-center"
            >
              <Compass className="h-4 w-4" aria-hidden="true" /> {tr("Discover Schemes")} </Link>
          </div>
        </section>

        <AlertBanner variant="error" message={errorMsg} onDismiss={() => setErrorMsg("")} />

        {isLoading ? (
          <div className="flex flex-col items-center justify-center rounded-xl bg-white p-12 shadow-sm ring-1 ring-slate-200">
            <Loader2 className="h-7 w-7 animate-spin text-gov-teal" aria-hidden="true" />
            <p className="mt-3 text-sm text-slate-600">{tr("Loading your eligibility history...")}</p>
          </div>
        ) : assessments.length === 0 ? (
          <section className="rounded-2xl border border-dashed border-slate-300 bg-white p-10 text-center">
            <ClipboardCheck className="mx-auto h-9 w-9 text-gov-teal" aria-hidden="true" />
            <h2 className="mt-3 text-lg font-bold text-gov-navy">{tr("No Eligibility Checks Yet")}</h2>
            <p className="mt-1 text-sm text-slate-600"> {tr("Select any scheme from Scheme Discovery and click \"Check My Eligibility\" to generate a detailed report.")} </p>
            <Link
              to="/discover"
              className="mt-4 inline-flex items-center gap-2 rounded-lg bg-gov-navy px-4 py-2 text-xs font-semibold text-white hover:bg-gov-blue"
            > {tr("Browse Schemes")} <ArrowRight className="h-3.5 w-3.5" aria-hidden="true" />
            </Link>
          </section>
        ) : (
          <div className="space-y-3">
            {assessments.map((item) => {
              const meta = getOverallResultMeta(item.overall_result);
              return (
                <article
                  key={item.id}
                  className="flex flex-col justify-between gap-4 rounded-xl bg-white p-5 shadow-sm ring-1 ring-slate-200 sm:flex-row sm:items-center"
                >
                  <div className="space-y-1.5">
                    <div className="flex flex-wrap items-center gap-2">
                      <span
                        className={`inline-flex rounded-full px-2.5 py-0.5 text-xs font-bold ${meta.badge}`}
                      >
                        {meta.label}
                      </span>
                      <span className="text-xs text-slate-500">{tr("Rule v")}{item.rule_version}</span>
                      <span className="inline-flex items-center gap-1 text-xs text-slate-500">
                        <Calendar className="h-3.5 w-3.5" aria-hidden="true" />
                        {new Date(item.evaluated_at).toLocaleString()}
                      </span>
                    </div>
                    <h2 className="text-base font-bold text-gov-navy">{item.scheme_name}</h2>
                    <p className="text-xs text-slate-600"> {tr("Satisfied:")} {item.satisfied_count} {tr("• Not Satisfied:")} {item.unsatisfied_count} {tr("• Missing:")} {item.missing_count} {tr("• Manual Review:")} {item.manual_review_count}
                    </p>
                  </div>

                  <div className="flex flex-wrap items-center gap-2 self-end sm:self-center">
                    <button
                      type="button"
                      onClick={() => handleRecheck(item.id)}
                      disabled={refreshingId === item.id}
                      className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-3 py-2 text-xs font-semibold text-gov-navy hover:bg-slate-50 disabled:opacity-60"
                    >
                      {refreshingId === item.id ? (
                        <Loader2 className="h-3.5 w-3.5 animate-spin" aria-hidden="true" />
                      ) : (
                        <RefreshCw className="h-3.5 w-3.5" aria-hidden="true" />
                      )} {tr("Recheck Eligibility")} </button>

                    <Link
                      to={`/eligibility/assessments/${item.id}`}
                      className="inline-flex items-center gap-1.5 rounded-lg bg-gov-navy px-3.5 py-2 text-xs font-semibold text-white hover:bg-gov-blue"
                    > {tr("View Report")} <ArrowRight className="h-3.5 w-3.5" aria-hidden="true" />
                    </Link>
                  </div>
                </article>
              );
            })}
          </div>
        )}
      </div>
    </PortalShell>
  );
}
