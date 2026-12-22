import { useEffect, useState } from "react";
import { ArrowLeft, ClipboardCheck, Loader2 } from "lucide-react";
import { Link, useNavigate, useParams } from "react-router-dom";
import AlertBanner from "../components/AlertBanner";
import EligibilityReportView from "../components/EligibilityReportView";
import PortalShell from "../components/PortalShell";
import { extractApiErrorMessage } from "../services/api";
import { eligibilityService } from "../services/eligibilityService";
import { useLanguage } from "../context/LanguageContext";

export default function EligibilityAssessmentPage() {
  const { tr } = useLanguage();
  const { assessmentId } = useParams();
  const navigate = useNavigate();

  const [report, setReport] = useState(null);
  const [isLoading, setIsLoading] = useState(true);
  const [isRechecking, setIsRechecking] = useState(false);
  const [errorMsg, setErrorMsg] = useState("");

  useEffect(() => {
    let active = true;
    async function loadReport() {
      setIsLoading(true);
      setErrorMsg("");
      try {
        const data = await eligibilityService.getAssessmentReport(assessmentId);
        if (active) setReport(data);
      } catch (error) {
        if (active) {
          setErrorMsg(extractApiErrorMessage(error, tr("Unable to load eligibility assessment.")));
        }
      } finally {
        if (active) setIsLoading(false);
      }
    }
    loadReport();
    return () => {
      active = false;
    };
  }, [assessmentId]);

  async function handleRecheck() {
    setIsRechecking(true);
    setErrorMsg("");
    try {
      const refreshed = await eligibilityService.refreshAssessment(assessmentId);
      setReport(refreshed);
      if (refreshed?.id && refreshed.id !== assessmentId) {
        navigate(`/eligibility/assessments/${refreshed.id}`, { replace: true });
      }
    } catch (error) {
      setErrorMsg(extractApiErrorMessage(error, tr("Unable to refresh eligibility assessment.")));
    } finally {
      setIsRechecking(false);
    }
  }

  return (
    <PortalShell>
      <div className="mx-auto max-w-5xl space-y-6">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <Link
            to="/eligibility/history"
            className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-xs font-semibold text-slate-700 hover:bg-slate-50"
          >
            <ArrowLeft className="h-3.5 w-3.5" aria-hidden="true" /> {tr("Back to Assessment History")} </Link>

          {report && (
            <Link
              to={`/schemes/${report.scheme_id}`}
              className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-3.5 py-1.5 text-xs font-semibold text-gov-navy hover:bg-slate-50"
            >
              <ClipboardCheck className="h-3.5 w-3.5 text-gov-teal" aria-hidden="true" /> {tr("View Scheme Details")} </Link>
          )}
        </div>

        <AlertBanner variant="error" message={errorMsg} onDismiss={() => setErrorMsg("")} />

        {isLoading ? (
          <div className="flex flex-col items-center justify-center rounded-xl bg-white p-12 shadow-sm ring-1 ring-slate-200">
            <Loader2 className="h-7 w-7 animate-spin text-gov-teal" aria-hidden="true" />
            <p className="mt-3 text-sm text-slate-600">{tr("Loading eligibility report...")}</p>
          </div>
        ) : (
          <EligibilityReportView
            report={report}
            onRecheck={handleRecheck}
            isRechecking={isRechecking}
          />
        )}
      </div>
    </PortalShell>
  );
}
