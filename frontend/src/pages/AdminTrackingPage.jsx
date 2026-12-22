import { useCallback, useEffect, useState } from "react";
import { Loader2, ShieldAlert, ShieldCheck } from "lucide-react";
import AlertBanner from "../components/AlertBanner";
import PortalShell from "../components/PortalShell";
import {
  TRACKING_STATUS_OPTIONS,
  TrackingStatusBadge,
  VerificationSourceBadge,
} from "../components/TrackingStatusBadge";
import { useAuth } from "../context/AuthContext";
import { extractApiErrorMessage } from "../services/api";
import { trackingService } from "../services/trackingService";
import { useLanguage } from "../context/LanguageContext";

export default function AdminTrackingPage() {
  const { tr } = useLanguage();
  const { user } = useAuth();
  const isAdmin = user?.role === "admin";

  const [applications, setApplications] = useState([]);
  const [selectedApp, setSelectedApp] = useState(null);
  const [newStatus, setNewStatus] = useState("UNDER_REVIEW");
  const [description, setDescription] = useState("");
  const [requestedDoc, setRequestedDoc] = useState("");
  const [instructions, setInstructions] = useState("");

  const [isLoading, setIsLoading] = useState(true);
  const [isSaving, setIsSaving] = useState(false);
  const [errorMsg, setErrorMsg] = useState("");
  const [successMsg, setSuccessMsg] = useState("");

  const loadAdminQueue = useCallback(async () => {
    if (!isAdmin) {
      setIsLoading(false);
      return;
    }
    setIsLoading(true);
    setErrorMsg("");
    try {
      const data = await trackingService.adminListTracked();
      const rows = data.items || [];
      setApplications(rows);
      if (rows.length > 0 && !selectedApp) {
        setSelectedApp(rows[0]);
        setNewStatus(rows[0].current_status);
      }
    } catch (error) {
      setErrorMsg(extractApiErrorMessage(error, tr("Unable to load tracked applications queue.")));
    } finally {
      setIsLoading(false);
    }
  }, [isAdmin, selectedApp]);

  useEffect(() => {
    loadAdminQueue();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [isAdmin]);

  async function handleAdminUpdate(e) {
    e.preventDefault();
    if (!selectedApp) return;
    if (!description.trim() || description.trim().length < 3) {
      setErrorMsg(tr("Enter a verified administrator description."));
      return;
    }

    setIsSaving(true);
    setErrorMsg("");
    setSuccessMsg("");
    try {
      const updated = await trackingService.adminUpdateStatus(selectedApp.application_id, {
        new_status: newStatus,
        description: description.trim(),
        requested_document:
          newStatus === "ADDITIONAL_INFORMATION_REQUIRED" && requestedDoc.trim()
            ? requestedDoc.trim()
            : null,
        instructions:
          newStatus === "ADDITIONAL_INFORMATION_REQUIRED" && instructions.trim()
            ? instructions.trim()
            : null,
      });
      setSelectedApp(updated);
      setDescription("");
      setRequestedDoc("");
      setInstructions("");
      setSuccessMsg(
        `Saved Administrator-Verified update (${updated.current_status}) and notified citizen.`
      );
      await loadAdminQueue();
    } catch (error) {
      setErrorMsg(extractApiErrorMessage(error, tr("Unable to save administrator status update.")));
    } finally {
      setIsSaving(false);
    }
  }

  return (
    <PortalShell>
      <div className="mx-auto max-w-6xl space-y-6">
        <section className="rounded-2xl bg-gradient-to-r from-gov-navy via-gov-blue to-gov-slate p-6 text-white shadow-md">
          <span className="inline-flex items-center gap-1.5 rounded-full bg-gov-teal/20 px-3 py-1 text-xs font-semibold text-teal-200 ring-1 ring-teal-300/30">
            <ShieldCheck className="h-3.5 w-3.5" aria-hidden="true" /> {tr("Administrator Verification • Status Tracking")} </span>
          <h1 className="mt-2.5 text-2xl font-bold tracking-tight"> {tr("Admin Application Tracking Updates")} </h1>
          <p className="mt-1 text-sm text-slate-200"> {tr("Publish administrator-verified status changes, verification results, and additional information requests.")} </p>
        </section>

        {!isAdmin ? (
          <div className="flex items-start gap-3 rounded-xl border border-red-200 bg-red-50 p-6 text-sm text-red-800">
            <ShieldAlert className="mt-0.5 h-5 w-5 shrink-0" aria-hidden="true" />
            <div>
              <p className="font-bold">{tr("Administrator Access Required")}</p>
              <p className="mt-1"> {tr("Only authorized administrators can issue verified status updates.")} </p>
            </div>
          </div>
        ) : (
          <>
            <AlertBanner variant="error" message={errorMsg} onDismiss={() => setErrorMsg("")} />
            <AlertBanner variant="success" message={successMsg} onDismiss={() => setSuccessMsg("")} />

            {isLoading ? (
              <div className="flex justify-center rounded-xl bg-white p-12 shadow-sm ring-1 ring-slate-200">
                <Loader2 className="h-7 w-7 animate-spin text-gov-teal" aria-hidden="true" />
              </div>
            ) : applications.length === 0 ? (
              <div className="rounded-xl bg-white p-10 text-center text-sm text-slate-500 shadow-sm ring-1 ring-slate-200"> {tr("No citizen applications are currently registered for tracking.")} </div>
            ) : (
              <div className="grid gap-6 lg:grid-cols-12">
                <section className="space-y-2 lg:col-span-5">
                  <h2 className="text-sm font-bold text-gov-navy"> {tr("Tracked Applications (")}{applications.length})
                  </h2>
                  <ul className="space-y-2">
                    {applications.map((item) => (
                      <li key={item.id}>
                        <button
                          type="button"
                          onClick={() => {
                            setSelectedApp(item);
                            setNewStatus(item.current_status);
                          }}
                          className={`w-full rounded-xl border p-4 text-left text-xs transition ${
                            selectedApp?.application_id === item.application_id
                              ? "border-gov-teal bg-teal-50/40"
                              : "border-slate-200 bg-white hover:bg-slate-50"
                          }`}
                        >
                          <div className="flex flex-wrap items-center justify-between gap-2">
                            <span className="font-bold text-gov-navy">{item.scheme_name}</span>
                            <TrackingStatusBadge status={item.current_status} />
                          </div>
                          <p className="mt-1 text-slate-600"> {tr("Ref:")} {item.tracking_reference || "None"} • Citizen: {item.citizen_name}
                          </p>
                          <div className="mt-1.5">
                            <VerificationSourceBadge verificationStatus={item.verification_status} />
                          </div>
                        </button>
                      </li>
                    ))}
                  </ul>
                </section>

                {selectedApp && (
                  <section className="rounded-xl bg-white p-6 shadow-sm ring-1 ring-slate-200 lg:col-span-7 space-y-4">
                    <h2 className="text-base font-bold text-gov-navy"> {tr("Issue Verified Update —")} {selectedApp.scheme_name}
                    </h2>
                    <form onSubmit={handleAdminUpdate} className="space-y-3">
                      <div>
                        <label htmlFor="admin-status-select" className="block text-xs font-medium text-slate-700"> {tr("New Verified Status")} </label>
                        <select
                          id="admin-status-select"
                          value={newStatus}
                          onChange={(e) => setNewStatus(e.target.value)}
                          className="mt-1 w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm text-slate-900"
                        >
                          {TRACKING_STATUS_OPTIONS.map((opt) => (
                            <option key={opt.value} value={opt.value}>
                              {opt.label}
                            </option>
                          ))}
                        </select>
                      </div>

                      {newStatus === "ADDITIONAL_INFORMATION_REQUIRED" && (
                        <>
                          <div>
                            <label htmlFor="admin-req-doc" className="block text-xs font-medium text-slate-700"> {tr("Requested Document / Info")} </label>
                            <input
                              id="admin-req-doc"
                              type="text"
                              value={requestedDoc}
                              onChange={(e) => setRequestedDoc(e.target.value)}
                              className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm text-slate-900"
                            />
                          </div>
                          <div>
                            <label htmlFor="admin-instructions" className="block text-xs font-medium text-slate-700"> {tr("Citizen Instructions")} </label>
                            <input
                              id="admin-instructions"
                              type="text"
                              value={instructions}
                              onChange={(e) => setInstructions(e.target.value)}
                              className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm text-slate-900"
                            />
                          </div>
                        </>
                      )}

                      <div>
                        <label htmlFor="admin-status-desc" className="block text-xs font-medium text-slate-700"> {tr("Administrator Remarks *")} </label>
                        <textarea
                          id="admin-status-desc"
                          rows={3}
                          value={description}
                          onChange={(e) => setDescription(e.target.value)}
                          placeholder={tr("Enter verified department or officer status update...")}
                          className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm text-slate-900"
                        />
                      </div>

                      <button
                        type="submit"
                        disabled={isSaving}
                        className="inline-flex items-center gap-2 rounded-lg bg-gov-teal px-4 py-2 text-xs font-semibold text-white hover:bg-gov-tealDark disabled:opacity-60"
                      >
                        {isSaving && <Loader2 className="h-3.5 w-3.5 animate-spin" aria-hidden="true" />} {tr("Publish Verified Status Update")} </button>
                    </form>
                  </section>
                )}
              </div>
            )}
          </>
        )}
      </div>
    </PortalShell>
  );
}
