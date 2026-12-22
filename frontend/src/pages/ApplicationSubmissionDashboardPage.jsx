import { useCallback, useEffect, useState } from "react";
import {
  Activity,
  Check,
  CheckCircle2,
  ChevronDown,
  ChevronUp,
  Copy,
  FileCheck2,
  Loader2,
  Send,
  X,
} from "lucide-react";
import { Link, useNavigate, useParams } from "react-router-dom";
import AlertBanner from "../components/AlertBanner";
import PortalShell from "../components/PortalShell";
import SubmissionReadinessPanel from "../components/SubmissionReadinessPanel";
import SubmissionRecordCard from "../components/SubmissionRecordCard";
import { extractApiErrorMessage } from "../services/api";
import { applicationService } from "../services/applicationService";
import { submissionService } from "../services/submissionService";
import { useLanguage } from "../context/LanguageContext";

function buildSubmissionReferenceId(applicationId) {
  const clean = String(applicationId || "").replace(/[^a-zA-Z0-9]/g, "").toUpperCase();
  return `GBA-${(clean.slice(0, 10) || "PORTAL001")}`;
}

export default function ApplicationSubmissionDashboardPage() {
  const { tr } = useLanguage();
  const { applicationId: routeAppId } = useParams();
  const navigate = useNavigate();

  const [readyApps, setReadyApps] = useState([]);
  const [selectedAppId, setSelectedAppId] = useState(routeAppId || "");

  const [readiness, setReadiness] = useState(null);
  const [previewSummary, setPreviewSummary] = useState(null);
  const [submissionRecord, setSubmissionRecord] = useState(null);

  const [showReviewSummary, setShowReviewSummary] = useState(false);
  const [confirmChecked, setConfirmChecked] = useState(false);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [submittedModalRecord, setSubmittedModalRecord] = useState(null);
  const [copiedRef, setCopiedRef] = useState(false);
  const [isLoadingList, setIsLoadingList] = useState(true);
  const [isLoadingDetails, setIsLoadingDetails] = useState(false);
  const [errorMsg, setErrorMsg] = useState("");

  const loadSelectedDetails = useCallback(async (appId) => {
    if (!appId) {
      setReadiness(null);
      setPreviewSummary(null);
      setSubmissionRecord(null);
      return;
    }
    setIsLoadingDetails(true);
    setErrorMsg("");
    try {
      const [readinessData, previewData] = await Promise.all([
        submissionService.getReadiness(appId),
        applicationService.getPreview(appId),
      ]);
      setReadiness(readinessData);
      setPreviewSummary(previewData);
      setConfirmChecked(Boolean(readinessData?.is_application_confirmed));

      try {
        const rec = await submissionService.getSubmissionRecord(appId);
        setSubmissionRecord(rec);
      } catch (recErr) {
        if (recErr?.response?.status === 404) {
          setSubmissionRecord(null);
        } else {
          throw recErr;
        }
      }
    } catch (error) {
      setErrorMsg(extractApiErrorMessage(error, tr("Unable to load submission readiness details.")));
    } finally {
      setIsLoadingDetails(false);
    }
  }, []);

  const loadReadyApplications = useCallback(async () => {
    setIsLoadingList(true);
    setErrorMsg("");
    try {
      const list = await submissionService.listReadyApplications();
      const apps = list || [];
      setReadyApps(apps);
      const targetId =
        routeAppId && apps.some((a) => a.application_id === routeAppId)
          ? routeAppId
          : selectedAppId && apps.some((a) => a.application_id === selectedAppId)
          ? selectedAppId
          : apps.find((a) => a.application_status === "CONFIRMED")?.application_id ||
            apps[0]?.application_id ||
            "";
      if (targetId) {
        setSelectedAppId(targetId);
        await loadSelectedDetails(targetId);
      }
    } catch (error) {
      setErrorMsg(extractApiErrorMessage(error, tr("Unable to load prepared applications.")));
    } finally {
      setIsLoadingList(false);
    }
  }, [routeAppId, selectedAppId, loadSelectedDetails]);

  useEffect(() => {
    loadReadyApplications();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [routeAppId]);

  async function handleSelectApp(newAppId) {
    setSelectedAppId(newAppId);
    setSubmittedModalRecord(null);
    if (newAppId) {
      navigate(`/submission/${newAppId}`, { replace: true });
      await loadSelectedDetails(newAppId);
    }
  }

  const canSubmitApplication = Boolean(
    readiness &&
      !submissionRecord &&
      readiness.all_mandatory_fields_complete &&
      readiness.mandatory_docs_missing === 0 &&
      readiness.mandatory_docs_verified === readiness.mandatory_docs_total
  );

  async function handleSubmitApplication() {
    if (!readiness || !selectedAppId) return;
    if (!readiness.is_application_confirmed && !confirmChecked) {
      setErrorMsg(
        tr("Please tick the confirmation checkbox below to verify your application details before submitting.")
      );
      return;
    }

    setIsSubmitting(true);
    setErrorMsg("");
    try {
      if (!readiness.is_application_confirmed) {
        await applicationService.confirmApplication(selectedAppId, {
          acknowledgeResponsibility: true,
        });
      }

      const generatedRef = buildSubmissionReferenceId(selectedAppId);
      const saved = await submissionService.recordSubmission(selectedAppId, {
        reference_number: generatedRef,
        submission_date: new Date(Date.now() - 2000).toISOString(),
        portal_name: readiness.department || readiness.scheme_name || "Citizen Benefit Portal",
        submission_notes:
          "Submitted via Government Benefit Discovery Assistant and queued for tracking.",
      });
      setSubmissionRecord(saved);
      setSubmittedModalRecord(saved);
      setCopiedRef(false);
      await loadReadyApplications();
    } catch (error) {
      setErrorMsg(extractApiErrorMessage(error, tr("Unable to submit application. Please try again.")));
    } finally {
      setIsSubmitting(false);
    }
  }

  async function handleCopyReferenceId(refId) {
    if (!refId || !navigator?.clipboard?.writeText) return;
    try {
      await navigator.clipboard.writeText(refId);
      setCopiedRef(true);
    } catch {
      /* Clipboard optional in non-HTTPS contexts */
    }
  }

  return (
    <PortalShell>
      <div className="mx-auto max-w-5xl space-y-6">
        {/* Banner */}
        <section className="rounded-2xl bg-gradient-to-r from-gov-navy via-gov-blue to-gov-slate p-6 text-white shadow-md">
          <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
            <div>
              <span className="inline-flex items-center gap-1.5 rounded-full bg-gov-teal/20 px-3 py-1 text-xs font-semibold text-teal-200 ring-1 ring-teal-300/30">
                <Send className="h-3.5 w-3.5" aria-hidden="true" /> {tr("Application Submission Readiness")} </span>
              <h1 className="mt-2.5 text-2xl font-bold tracking-tight"> {tr("Application Submission Checklist")} </h1>
              <p className="mt-1 text-sm text-slate-200"> {tr("Verify mandatory application fields and supporting documents before proceeding.")} </p>
            </div>

            <Link
              to="/tracking"
              className="inline-flex shrink-0 items-center gap-2 self-start rounded-lg bg-gov-teal px-4 py-2 text-xs font-semibold text-white hover:bg-gov-tealDark sm:self-center"
            >
              <Activity className="h-3.5 w-3.5" aria-hidden="true" /> {tr("Go to Status Tracking")} </Link>
          </div>
        </section>

        <AlertBanner variant="error" message={errorMsg} onDismiss={() => setErrorMsg("")} />

        {isLoadingList ? (
          <div className="flex justify-center rounded-xl bg-white p-12 shadow-sm ring-1 ring-slate-200">
            <Loader2 className="h-7 w-7 animate-spin text-gov-teal" aria-hidden="true" />
          </div>
        ) : readyApps.length === 0 ? (
          <section className="rounded-2xl bg-white p-10 text-center shadow-sm ring-1 ring-slate-200">
            <FileCheck2 className="mx-auto h-10 w-10 text-slate-400" aria-hidden="true" />
            <h2 className="mt-3 text-base font-semibold text-gov-navy"> {tr("No Prepared Applications Available")} </h2>
            <p className="mt-1 text-sm text-slate-600"> {tr("Prepare and confirm an application in Application Prep before checking submission readiness.")} </p>
            <Link
              to="/applications"
              className="mt-4 inline-flex items-center gap-2 rounded-lg bg-gov-teal px-4 py-2 text-xs font-semibold text-white hover:bg-gov-tealDark"
            > {tr("Go to Application Prep")} </Link>
          </section>
        ) : (
          <>
            {/* 1. Select Prepared Application */}
            <section className="rounded-xl bg-white p-5 shadow-sm ring-1 ring-slate-200 space-y-3">
              <label htmlFor="submission-app-select" className="block text-base font-bold text-gov-navy"> {tr("1. Select Prepared Application")} </label>
              <select
                id="submission-app-select"
                value={selectedAppId}
                onChange={(e) => handleSelectApp(e.target.value)}
                className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2.5 text-sm text-slate-900 focus:border-gov-teal focus:outline-none focus:ring-2 focus:ring-gov-teal/20"
              >
                {readyApps.map((app) => (
                  <option key={app.application_id} value={app.application_id}>
                    {app.scheme_name} — {app.application_status} ({app.completion_percentage}% complete
                    {app.has_submission_record
                      ? ` • Submitted Ref: ${app.submitted_reference_number}`
                      : ""}
                    )
                  </option>
                ))}
              </select>
            </section>

            {isLoadingDetails ? (
              <div className="flex justify-center rounded-xl bg-white p-12 shadow-sm ring-1 ring-slate-200">
                <Loader2 className="h-7 w-7 animate-spin text-gov-teal" aria-hidden="true" />
              </div>
            ) : (
              <>
                {/* 2. Readiness Validation & Required Documents */}
                <SubmissionReadinessPanel readiness={readiness} />

                {/* Final Confirm & Submit Action */}
                {readiness && !submissionRecord && (
                  <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm space-y-4">
                    <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
                      <div className="space-y-1">
                        <h2 className="text-base font-bold text-gov-navy"> {tr("Submit Prepared Application")} </h2>
                        <p className="text-xs text-slate-600">
                          {canSubmitApplication
                            ? tr("All mandatory form fields and required documents are verified. Submit to receive your tracking Reference ID.")
                            : tr("Complete all mandatory fields and ensure all mandatory documents are Verified in My Documents before submitting.")}
                        </p>
                      </div>

                      <button
                        type="button"
                        onClick={handleSubmitApplication}
                        disabled={!canSubmitApplication || isSubmitting}
                        className="inline-flex shrink-0 items-center justify-center gap-2 rounded-lg bg-gov-teal px-5 py-2.5 text-sm font-semibold text-white shadow-sm hover:bg-gov-tealDark disabled:cursor-not-allowed disabled:opacity-50"
                      >
                        {isSubmitting ? (
                          <Loader2 className="h-4 w-4 animate-spin" aria-hidden="true" />
                        ) : (
                          <Send className="h-4 w-4" aria-hidden="true" />
                        )}
                        {isSubmitting ? tr("Submitting...") : tr("Submit Application")}
                      </button>
                    </div>

                    {!readiness.is_application_confirmed && canSubmitApplication && (
                      <label className="flex items-start gap-2.5 rounded-lg border border-slate-200 bg-slate-50 p-3 text-xs text-slate-700 cursor-pointer">
                        <input
                          type="checkbox"
                          checked={confirmChecked}
                          onChange={(e) => setConfirmChecked(e.target.checked)}
                          className="mt-0.5 h-4 w-4 rounded border-slate-300 text-gov-teal focus:ring-gov-teal"
                        />
                        <span> {tr("I confirm that all entered application details and uploaded documents are accurate and ready to submit.")} </span>
                      </label>
                    )}
                  </section>
                )}

                {/* Prepared Application Review Summary (Collapsible) */}
                {previewSummary && (
                  <section className="rounded-xl bg-white shadow-sm ring-1 ring-slate-200">
                    <button
                      type="button"
                      onClick={() => setShowReviewSummary((p) => !p)}
                      className="flex w-full items-center justify-between px-6 py-4 text-left"
                    >
                      <div>
                        <h2 className="text-sm font-bold text-gov-navy">
                          Prepared Application Data Reference ({previewSummary.completion_percentage}% Complete)
                        </h2>
                        <p className="text-xs text-slate-500"> {tr("Review your prepared application field values.")} </p>
                      </div>
                      {showReviewSummary ? (
                        <ChevronUp className="h-5 w-5 text-slate-500" aria-hidden="true" />
                      ) : (
                        <ChevronDown className="h-5 w-5 text-slate-500" aria-hidden="true" />
                      )}
                    </button>
                    {showReviewSummary && (
                      <div className="border-t border-slate-100 px-6 py-4 space-y-4">
                        {previewSummary.sections.map((sec) => (
                          <div key={sec.section_key}>
                            <h3 className="text-xs font-bold uppercase tracking-wider text-gov-tealDark">
                              {sec.section_title}
                            </h3>
                            <dl className="mt-1.5 grid gap-2 text-xs sm:grid-cols-2">
                              {sec.fields.map((f) => (
                                <div key={f.field_key} className="rounded bg-slate-50 px-3 py-2">
                                  <dt className="text-slate-500">{f.field_label}</dt>
                                  <dd className="font-semibold text-slate-900">
                                    {typeof f.value === "boolean"
                                      ? f.value
                                        ? tr("Yes")
                                        : tr("No")
                                      : f.value ?? "—"}
                                  </dd>
                                </div>
                              ))}
                            </dl>
                          </div>
                        ))}
                      </div>
                    )}
                  </section>
                )}

                {submissionRecord && (
                  <SubmissionRecordCard record={submissionRecord} />
                )}
              </>
            )}
          </>
        )}
      </div>
      {/* Submission Success Popup Modal */}
      {submittedModalRecord && (
        <div
          role="dialog"
          aria-modal="true"
          aria-labelledby="submission-modal-title"
          className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/60 p-4 backdrop-blur-sm"
        >
          <div className="w-full max-w-md rounded-2xl bg-white p-6 shadow-2xl ring-1 ring-slate-200 space-y-4">
            <div className="flex items-start justify-between gap-3">
              <div className="flex items-center gap-3">
                <div className="flex h-11 w-11 items-center justify-center rounded-full bg-emerald-100 text-emerald-700">
                  <CheckCircle2 className="h-6 w-6" aria-hidden="true" />
                </div>
                <div>
                  <h2 id="submission-modal-title" className="text-lg font-bold text-gov-navy"> {tr("Application Submitted!")} </h2>
                  <p className="text-xs text-slate-500">
                    {submittedModalRecord.scheme_name}
                  </p>
                </div>
              </div>
              <button
                type="button"
                onClick={() => setSubmittedModalRecord(null)}
                aria-label={tr("Close submission confirmation")}
                className="rounded-lg p-1.5 text-slate-400 hover:bg-slate-100 hover:text-slate-600"
              >
                <X className="h-4 w-4" aria-hidden="true" />
              </button>
            </div>

            <div className="rounded-xl border border-emerald-200 bg-emerald-50/70 p-4 space-y-2">
              <p className="text-xs font-semibold uppercase tracking-wider text-emerald-800"> {tr("Reference ID")} </p>
              <div className="flex items-center justify-between gap-2 rounded-lg bg-white px-3 py-2.5 ring-1 ring-emerald-200">
                <span
                  data-testid="submitted-reference-id"
                  className="font-mono text-base font-bold tracking-wide text-gov-navy"
                >
                  {submittedModalRecord.reference_number}
                </span>
                <button
                  type="button"
                  onClick={() => handleCopyReferenceId(submittedModalRecord.reference_number)}
                  className="inline-flex items-center gap-1 rounded-md border border-slate-200 px-2.5 py-1 text-xs font-semibold text-slate-700 hover:bg-slate-50"
                >
                  {copiedRef ? (
                    <>
                      <Check className="h-3.5 w-3.5 text-emerald-600" aria-hidden="true" /> {tr("Copied")} </>
                  ) : (
                    <>
                      <Copy className="h-3.5 w-3.5" aria-hidden="true" /> {tr("Copy")} </>
                  )}
                </button>
              </div>
              <p className="text-[11px] text-emerald-900">
                {tr(
                  "Saved as Citizen-Reported Submission and linked to Application Tracking. Save this Reference ID for future status checks."
                )}
              </p>
            </div>

            <div className="flex flex-wrap justify-end gap-2 pt-1">
              <button
                type="button"
                onClick={() => setSubmittedModalRecord(null)}
                className="rounded-lg border border-slate-300 bg-white px-4 py-2 text-xs font-semibold text-slate-700 hover:bg-slate-50"
              > {tr("Close")} </button>
              <Link
                to={`/tracking/${submittedModalRecord.application_id}`}
                className="inline-flex items-center gap-1.5 rounded-lg bg-gov-navy px-4 py-2 text-xs font-semibold text-white hover:bg-gov-blue"
              >
                <Activity className="h-3.5 w-3.5 text-teal-300" aria-hidden="true" /> {tr("Track Application Status")} </Link>
            </div>
          </div>
        </div>
      )}
    </PortalShell>
  );
}
