import { useCallback, useEffect, useState } from "react";
import {
  ArrowLeft,
  Building2,
  Calendar,
  Edit3,
  Hash,
  History,
  Info,
  Loader2,
  RefreshCw,
} from "lucide-react";
import { Link, useParams } from "react-router-dom";
import AdditionalInfoRequestPanel from "../components/AdditionalInfoRequestPanel";
import AlertBanner from "../components/AlertBanner";
import ApplicationTimeline from "../components/ApplicationTimeline";
import ManualStatusUpdateModal from "../components/ManualStatusUpdateModal";
import PortalShell from "../components/PortalShell";
import {
  TrackingStatusBadge,
  VerificationSourceBadge,
} from "../components/TrackingStatusBadge";
import { extractApiErrorMessage } from "../services/api";
import { trackingService } from "../services/trackingService";
import { useLanguage } from "../context/LanguageContext";

export default function TrackedApplicationDetailsPage() {
  const { tr } = useLanguage();
  const { applicationId } = useParams();

  const [detail, setDetail] = useState(null);
  const [timelineEntries, setTimelineEntries] = useState([]);
  const [showManualModal, setShowManualModal] = useState(false);

  const [isLoading, setIsLoading] = useState(true);
  const [isSyncing, setIsSyncing] = useState(false);
  const [isSavingManual, setIsSavingManual] = useState(false);
  const [isRecordingAction, setIsRecordingAction] = useState(false);
  const [errorMsg, setErrorMsg] = useState("");
  const [successMsg, setSuccessMsg] = useState("");

  const loadDetails = useCallback(
    async ({ silent = false } = {}) => {
      if (!silent) {
        setIsLoading(true);
        setErrorMsg("");
      }
      try {
        const [detailData, timelineData] = await Promise.all([
          trackingService.getTrackedApplication(applicationId),
          trackingService.getTimeline(applicationId),
        ]);
        setDetail(detailData);
        setTimelineEntries(timelineData.entries || []);
      } catch (error) {
        setErrorMsg(extractApiErrorMessage(error, tr("Unable to load application tracking details.")));
      } finally {
        if (!silent) setIsLoading(false);
      }
    },
    [applicationId]
  );

  useEffect(() => {
    loadDetails({ silent: false });
  }, [loadDetails]);

  async function handleOfficialSync() {
    setIsSyncing(true);
    setErrorMsg("");
    setSuccessMsg("");
    try {
      const syncRes = await trackingService.syncOfficialStatus(applicationId);
      if (syncRes.synced) {
        setSuccessMsg(syncRes.message);
      } else {
        setErrorMsg(syncRes.message);
      }
      await loadDetails({ silent: true });
    } catch (error) {
      setErrorMsg(extractApiErrorMessage(error, tr("Unable to synchronize official status.")));
    } finally {
      setIsSyncing(false);
    }
  }

  async function handleManualUpdate(payload) {
    setIsSavingManual(true);
    setErrorMsg("");
    setSuccessMsg("");
    try {
      await trackingService.recordManualUpdate(applicationId, payload);
      setShowManualModal(false);
      setSuccessMsg(tr("Citizen-reported portal update saved to application history."));
      await loadDetails({ silent: true });
    } catch (error) {
      setErrorMsg(extractApiErrorMessage(error, tr("Unable to save manual status update.")));
    } finally {
      setIsSavingManual(false);
    }
  }

  async function handleAdditionalInfoAction(actionNotes) {
    setIsRecordingAction(true);
    setErrorMsg("");
    setSuccessMsg("");
    try {
      await trackingService.recordAdditionalInfoAction(applicationId, actionNotes);
      setSuccessMsg(tr("Action recorded for this Additional Information Request."));
      await loadDetails({ silent: true });
    } catch (error) {
      setErrorMsg(extractApiErrorMessage(error, tr("Unable to record action.")));
    } finally {
      setIsRecordingAction(false);
    }
  }

  return (
    <PortalShell>
      <div className="mx-auto max-w-5xl space-y-6">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <Link
            to="/tracking"
            className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-xs font-semibold text-slate-700 hover:bg-slate-50"
          >
            <ArrowLeft className="h-3.5 w-3.5" aria-hidden="true" /> {tr("Back to Tracking Dashboard")} </Link>

          <div className="flex flex-wrap gap-2">
            <Link
              to={`/applications/${applicationId}/preview`}
              className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-xs font-semibold text-gov-navy hover:bg-slate-50"
            > {tr("View Prepared Application")} </Link>
          </div>
        </div>

        <AlertBanner variant="error" message={errorMsg} onDismiss={() => setErrorMsg("")} />
        <AlertBanner variant="success" message={successMsg} onDismiss={() => setSuccessMsg("")} />

        {isLoading ? (
          <div className="flex justify-center rounded-xl bg-white p-12 shadow-sm ring-1 ring-slate-200">
            <Loader2 className="h-7 w-7 animate-spin text-gov-teal" aria-hidden="true" />
          </div>
        ) : detail ? (
          <>
            {/* Status Header Card */}
            <section className="rounded-2xl bg-white p-6 shadow-sm ring-1 ring-slate-200 space-y-4">
              <div className="flex flex-col gap-4 sm:flex-row sm:items-start sm:justify-between border-b border-slate-100 pb-4">
                <div className="space-y-2">
                  <div className="flex flex-wrap items-center gap-2">
                    <TrackingStatusBadge status={detail.current_status} />
                    <VerificationSourceBadge verificationStatus={detail.verification_status} />
                  </div>
                  <h1 className="text-xl font-bold text-gov-navy sm:text-2xl">
                    {detail.scheme_name}
                  </h1>
                  {detail.department && (
                    <p className="flex items-center gap-1.5 text-xs text-slate-600">
                      <Building2 className="h-3.5 w-3.5 text-gov-teal" aria-hidden="true" />
                      {detail.department}
                    </p>
                  )}
                </div>

                <div className="flex flex-wrap items-center gap-2 shrink-0">
                  <button
                    type="button"
                    onClick={handleOfficialSync}
                    disabled={isSyncing}
                    className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-3.5 py-2 text-xs font-semibold text-gov-navy hover:bg-slate-50 disabled:opacity-60"
                  >
                    <RefreshCw
                      className={`h-3.5 w-3.5 ${isSyncing ? "animate-spin" : ""}`}
                      aria-hidden="true"
                    /> {tr("Sync Official Status")} </button>
                  <button
                    type="button"
                    onClick={() => setShowManualModal(true)}
                    className="inline-flex items-center gap-1.5 rounded-lg bg-gov-teal px-3.5 py-2 text-xs font-semibold text-white hover:bg-gov-tealDark"
                  >
                    <Edit3 className="h-3.5 w-3.5" aria-hidden="true" /> {tr("Record Portal Update")} </button>
                </div>
              </div>

              <dl className="grid gap-3 text-xs sm:grid-cols-3">
                <div className="rounded-lg bg-slate-50 p-3">
                  <dt className="flex items-center gap-1 text-slate-500">
                    <Hash className="h-3.5 w-3.5" aria-hidden="true" /> {tr("Reference Number")} </dt>
                  <dd className="mt-1 font-bold text-gov-navy">
                    {detail.tracking_reference || tr("Not specified")}
                  </dd>
                </div>
                <div className="rounded-lg bg-slate-50 p-3">
                  <dt className="flex items-center gap-1 text-slate-500">
                    <Calendar className="h-3.5 w-3.5" aria-hidden="true" /> {tr("Submission Date")} </dt>
                  <dd className="mt-1 font-bold text-gov-navy">
                    {detail.submission_date
                      ? new Date(detail.submission_date).toLocaleString()
                      : tr("Not recorded")}
                  </dd>
                </div>
                <div className="rounded-lg bg-slate-50 p-3">
                  <dt className="text-slate-500">{tr("Last Official Sync Check")}</dt>
                  <dd className="mt-1 font-bold text-gov-navy">
                    {detail.last_successful_sync_at
                      ? new Date(detail.last_successful_sync_at).toLocaleString()
                      : detail.last_checked_at
                      ? `Checked ${new Date(detail.last_checked_at).toLocaleString()} (Unavailable)`
                      : tr("Never checked")}
                  </dd>
                </div>
              </dl>

              <div className="rounded-lg border border-slate-200 bg-slate-50 p-3.5 text-xs text-slate-700 space-y-1">
                <p>
                  <strong>{tr("Status Meaning:")}</strong> {detail.status_meaning}
                </p>
                {detail.status_description && (
                  <p>
                    <strong>{tr("Latest Update Note:")}</strong> {detail.status_description}
                  </p>
                )}
              </div>

              <div className="flex items-start gap-2 rounded-lg border border-sky-200 bg-sky-50 px-3.5 py-2.5 text-xs text-sky-900">
                <Info className="mt-0.5 h-4 w-4 shrink-0 text-sky-700" aria-hidden="true" />
                <p>{detail.verification_disclaimer}</p>
              </div>
            </section>

            {/* Additional Information Request Panel */}
            {detail.additional_info_request && (
              <AdditionalInfoRequestPanel
                schemeId={detail.scheme_id}
                additionalInfoRequest={detail.additional_info_request}
                relatedDocuments={detail.related_documents}
                onRecordAction={handleAdditionalInfoAction}
                isSubmitting={isRecordingAction}
              />
            )}

            {/* Chronological Timeline */}
            <section className="rounded-xl bg-white p-6 shadow-sm ring-1 ring-slate-200 space-y-4">
              <h2 className="flex items-center gap-2 text-base font-bold text-gov-navy">
                <History className="h-5 w-5 text-gov-teal" aria-hidden="true" /> {tr("Chronological Application Timeline (")}{timelineEntries.length})
              </h2>
              <ApplicationTimeline entries={timelineEntries} />
            </section>

            <ManualStatusUpdateModal
              open={showManualModal}
              currentStatus={detail.current_status}
              isBusy={isSavingManual}
              onSubmit={handleManualUpdate}
              onClose={() => setShowManualModal(false)}
            />
          </>
        ) : null}
      </div>
    </PortalShell>
  );
}
