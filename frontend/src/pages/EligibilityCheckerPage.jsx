import { useCallback, useEffect, useState } from "react";
import { ArrowLeft, ClipboardCheck, Loader2, ShieldCheck, Sparkles } from "lucide-react";
import { Link, useNavigate, useParams, useSearchParams } from "react-router-dom";
import AlertBanner from "../components/AlertBanner";
import EligibilityReportView from "../components/EligibilityReportView";
import PortalShell from "../components/PortalShell";
import { extractApiErrorMessage } from "../services/api";
import { eligibilityService } from "../services/eligibilityService";
import { useLanguage } from "../context/LanguageContext";

export default function EligibilityCheckerPage() {
  const { tr } = useLanguage();
  const { schemeId } = useParams();
  const [searchParams] = useSearchParams();
  const navigate = useNavigate();
  const autoRun = searchParams.get("auto") === "1";

  const [requirements, setRequirements] = useState(null);
  const [assessment, setAssessment] = useState(null);
  const [isLoadingReq, setIsLoadingReq] = useState(true);
  const [isAnalyzing, setIsAnalyzing] = useState(false);
  const [errorMsg, setErrorMsg] = useState("");

  const runAnalysis = useCallback(async () => {
    setIsAnalyzing(true);
    setErrorMsg("");
    try {
      const report = await eligibilityService.analyzeEligibility(schemeId);
      setAssessment(report);
    } catch (error) {
      setErrorMsg(extractApiErrorMessage(error, tr("Unable to complete eligibility analysis.")));
    } finally {
      setIsAnalyzing(false);
    }
  }, [schemeId]);

  useEffect(() => {
    let active = true;
    async function load() {
      setIsLoadingReq(true);
      setErrorMsg("");
      try {
        const reqData = await eligibilityService.getSchemeRequirements(schemeId);
        if (!active) return;
        setRequirements(reqData);
        if (autoRun) {
          await runAnalysis();
        }
      } catch (error) {
        if (active) {
          setErrorMsg(extractApiErrorMessage(error, tr("Unable to load scheme eligibility criteria.")));
        }
      } finally {
        if (active) setIsLoadingReq(false);
      }
    }
    load();
    return () => {
      active = false;
    };
  }, [schemeId, autoRun, runAnalysis]);

  return (
    <PortalShell>
      <div className="mx-auto max-w-5xl space-y-6">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <button
            type="button"
            onClick={() => navigate(`/schemes/${schemeId}`)}
            className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-xs font-semibold text-slate-700 hover:bg-slate-50"
          >
            <ArrowLeft className="h-3.5 w-3.5" aria-hidden="true" /> {tr("Back to Scheme Details")} </button>

          <Link
            to="/eligibility/history"
            className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-3.5 py-1.5 text-xs font-semibold text-gov-navy hover:bg-slate-50"
          >
            <ClipboardCheck className="h-3.5 w-3.5 text-gov-teal" aria-hidden="true" /> {tr("View Assessment History")} </Link>
        </div>

        <AlertBanner variant="error" message={errorMsg} onDismiss={() => setErrorMsg("")} />

        {isLoadingReq ? (
          <div className="flex flex-col items-center justify-center rounded-xl bg-white p-12 shadow-sm ring-1 ring-slate-200">
            <Loader2 className="h-7 w-7 animate-spin text-gov-teal" aria-hidden="true" />
            <p className="mt-3 text-sm text-slate-600">{tr("Loading scheme eligibility criteria...")}</p>
          </div>
        ) : requirements ? (
          <>
            {/* Eligibility Checker Header Card */}
            <section className="rounded-2xl bg-gradient-to-r from-gov-navy via-gov-blue to-gov-slate p-6 text-white shadow-md">
              <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
                <div>
                  <span className="inline-flex items-center gap-1.5 rounded-full bg-gov-teal/20 px-3 py-1 text-xs font-semibold text-teal-200 ring-1 ring-teal-300/30">
                    <ShieldCheck className="h-3.5 w-3.5" aria-hidden="true" /> {tr("Eligibility Checker")} </span>
                  <h1 className="mt-2.5 text-xl font-bold sm:text-2xl">
                    {requirements.scheme_name}
                  </h1>
                  <p className="mt-1 text-sm text-slate-200">{requirements.description}</p>
                </div>

                <button
                  type="button"
                  onClick={runAnalysis}
                  disabled={isAnalyzing}
                  className="inline-flex shrink-0 items-center justify-center gap-2 self-start rounded-lg bg-gov-teal px-5 py-2.5 text-sm font-semibold text-white shadow-sm hover:bg-gov-tealDark disabled:opacity-60 sm:self-center"
                >
                  {isAnalyzing ? (
                    <>
                      <Loader2 className="h-4 w-4 animate-spin" aria-hidden="true" /> {tr("Evaluating Rules...")} </>
                  ) : (
                    <>
                      <Sparkles className="h-4 w-4" aria-hidden="true" /> {tr("Check Eligibility")} </>
                  )}
                </button>
              </div>
            </section>

            {/* Published Criteria Preview before or alongside report */}
            {!assessment && !isAnalyzing && (
              <section className="rounded-xl bg-white p-6 shadow-sm ring-1 ring-slate-200">
                <h2 className="text-base font-semibold text-gov-navy"> {tr("Published Eligibility Criteria (")}{requirements.rules?.length || 0})
                </h2>
                <p className="mt-1 text-xs text-slate-500">
                  {requirements.eligibility_summary}
                </p>

                {requirements.rules?.length > 0 ? (
                  <ul className="mt-4 space-y-2 text-xs">
                    {requirements.rules.map((rule) => (
                      <li
                        key={rule.id}
                        className="flex flex-wrap items-center justify-between gap-2 rounded-lg border border-slate-100 bg-slate-50 px-3.5 py-2.5"
                      >
                        <div>
                          <p className="font-semibold text-gov-navy">{rule.criterion_name}</p>
                          {rule.criterion_description && (
                            <p className="text-slate-600">{rule.criterion_description}</p>
                          )}
                        </div>
                        <span className="rounded-full bg-white px-2.5 py-0.5 font-medium text-slate-700 ring-1 ring-slate-200">
                          {tr(rule.is_mandatory ? "Mandatory" : "Optional")}
                        </span>
                      </li>
                    ))}
                  </ul>
                ) : (
                  <p className="mt-3 text-xs text-slate-600"> {tr("No machine-readable rules are configured yet; clicking Check Eligibility will mark this scheme for manual verification.")} </p>
                )}
              </section>
            )}

            {isAnalyzing && (
              <div className="flex items-center gap-3 rounded-xl border border-teal-200 bg-teal-50 p-5 text-sm text-gov-navy">
                <Loader2 className="h-5 w-5 animate-spin text-gov-teal shrink-0" aria-hidden="true" />
                <span> {tr("Running LangGraph eligibility analysis against your Citizen Profile and verified scheme rules...")} </span>
              </div>
            )}

            {assessment && !isAnalyzing && (
              <EligibilityReportView
                report={assessment}
                onRecheck={runAnalysis}
                isRechecking={isAnalyzing}
              />
            )}
          </>
        ) : null}
      </div>
    </PortalShell>
  );
}
