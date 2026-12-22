import { useCallback, useEffect, useState } from "react";
import {
  Activity,
  FileCheck2,
  Loader2,
  Plus,
  RefreshCw,
  Search,
} from "lucide-react";
import { Link, useNavigate } from "react-router-dom";
import AlertBanner from "../components/AlertBanner";
import ApplicationStatusCard from "../components/ApplicationStatusCard";
import PortalShell from "../components/PortalShell";
import { TRACKING_FILTER_OPTIONS } from "../components/TrackingStatusBadge";
import { extractApiErrorMessage } from "../services/api";
import { applicationService } from "../services/applicationService";
import { trackingService } from "../services/trackingService";
import { useLanguage } from "../context/LanguageContext";

export default function ApplicationTrackingDashboardPage() {
  const { tr } = useLanguage();
  const navigate = useNavigate();

  const [items, setItems] = useState([]);
  const [counts, setCounts] = useState({});
  const [untrackedApps, setUntrackedApps] = useState([]);

  const [statusFilter, setStatusFilter] = useState("ALL");
  const [searchTerm, setSearchTerm] = useState("");

  const [selectedAppId, setSelectedAppId] = useState("");
  const [trackingRefInput, setTrackingRefInput] = useState("");
  const [subDateInput, setSubDateInput] = useState("");
  const [isStartingTrack, setIsStartingTrack] = useState(false);

  const [isLoading, setIsLoading] = useState(true);
  const [errorMsg, setErrorMsg] = useState("");
  const [successMsg, setSuccessMsg] = useState("");

  const loadDashboard = useCallback(async () => {
    setIsLoading(true);
    setErrorMsg("");
    try {
      const params = {};
      if (statusFilter !== "ALL") params.status = statusFilter;
      if (searchTerm.trim()) params.search = searchTerm.trim();

      const [trackedRes, allAppsRes] = await Promise.all([
        trackingService.listTrackedApplications(params),
        applicationService.listMyApplications(),
      ]);

      const trackedItems = trackedRes.items || [];
      setItems(trackedItems);
      setCounts(trackedRes.counts_by_status || {});

      const trackedIds = new Set(trackedItems.map((t) => t.application_id));
      // Fetch full list if filtered so we never show already-tracked apps in starter dropdown
      if (statusFilter !== "ALL" || searchTerm.trim()) {
        const allTracked = await trackingService.listTrackedApplications({});
        for (const t of allTracked.items || []) {
          trackedIds.add(t.application_id);
        }
      }

      const eligibleForTracking = (allAppsRes.items || []).filter(
        (app) => !trackedIds.has(app.id)
      );
      setUntrackedApps(eligibleForTracking);
      if (eligibleForTracking.length > 0 && !selectedAppId) {
        setSelectedAppId(eligibleForTracking[0].id);
      }
    } catch (error) {
      setErrorMsg(extractApiErrorMessage(error, tr("Unable to load tracked applications.")));
    } finally {
      setIsLoading(false);
    }
  }, [statusFilter, searchTerm, selectedAppId]);

  useEffect(() => {
    loadDashboard();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [statusFilter, searchTerm]);

  async function handleStartTracking(e) {
    e.preventDefault();
    if (!selectedAppId) return;
    if (!trackingRefInput.trim() || trackingRefInput.trim().length < 3) {
      setErrorMsg(tr("Enter a valid official portal reference number (at least 3 characters)."));
      return;
    }

    setIsStartingTrack(true);
    setErrorMsg("");
    setSuccessMsg("");
    try {
      const created = await trackingService.startTracking(selectedAppId, {
        tracking_reference: trackingRefInput.trim(),
        submission_date: subDateInput ? new Date(subDateInput).toISOString() : null,
      });
      setTrackingRefInput("");
      setSubDateInput("");
      setSuccessMsg(`Tracking started for reference ${created.tracking_reference}.`);
      navigate(`/tracking/${created.application_id}`);
    } catch (error) {
      setErrorMsg(extractApiErrorMessage(error, tr("Unable to register application for tracking.")));
    } finally {
      setIsStartingTrack(false);
    }
  }

  return (
    <PortalShell>
      <div className="mx-auto max-w-6xl space-y-6">
        {/* Header */}
        <section className="rounded-2xl bg-gradient-to-r from-gov-navy via-gov-blue to-gov-slate p-6 text-white shadow-md">
          <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
            <div>
              <span className="inline-flex items-center gap-1.5 rounded-full bg-gov-teal/20 px-3 py-1 text-xs font-semibold text-teal-200 ring-1 ring-teal-300/30">
                <Activity className="h-3.5 w-3.5" aria-hidden="true" /> {tr("Application Status Tracking")} </span>
              <h1 className="mt-2.5 text-2xl font-bold tracking-tight"> {tr("Track Submitted Applications")} </h1>
              <p className="mt-1 text-sm text-slate-200"> {tr("Monitor status changes, chronological timelines, additional information requests, and official or citizen-recorded updates.")} </p>
            </div>

            <button
              type="button"
              onClick={loadDashboard}
              disabled={isLoading}
              className="inline-flex shrink-0 items-center gap-2 self-start rounded-lg border border-white/25 bg-white/10 px-4 py-2 text-xs font-semibold text-white hover:bg-white/20 sm:self-center"
            >
              <RefreshCw className={`h-3.5 w-3.5 ${isLoading ? "animate-spin" : ""}`} aria-hidden="true" /> {tr("Refresh")} </button>
          </div>
        </section>

        <AlertBanner variant="error" message={errorMsg} onDismiss={() => setErrorMsg("")} />
        <AlertBanner variant="success" message={successMsg} onDismiss={() => setSuccessMsg("")} />

        {/* Register Portal Reference to Start Tracking (if prepared Module 7 apps exist) */}
        {untrackedApps.length > 0 && (
          <section className="rounded-xl bg-white p-5 shadow-sm ring-1 ring-slate-200 space-y-3">
            <h2 className="flex items-center gap-2 text-sm font-bold text-gov-navy">
              <Plus className="h-4 w-4 text-gov-teal" aria-hidden="true" /> {tr("Record Submitted Reference & Start Tracking")} </h2>
            <form onSubmit={handleStartTracking} className="grid gap-3 sm:grid-cols-4 sm:items-end">
              <div>
                <label htmlFor="track-app-select" className="block text-xs font-medium text-slate-700"> {tr("Prepared Application")} </label>
                <select
                  id="track-app-select"
                  value={selectedAppId}
                  onChange={(e) => setSelectedAppId(e.target.value)}
                  className="mt-1 w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-xs text-slate-900 focus:border-gov-teal focus:outline-none"
                >
                  {untrackedApps.map((app) => (
                    <option key={app.id} value={app.id}>
                      {app.scheme_name} ({app.status})
                    </option>
                  ))}
                </select>
              </div>
              <div>
                <label htmlFor="track-ref-input" className="block text-xs font-medium text-slate-700"> {tr("Official Portal Reference Number *")} </label>
                <input
                  id="track-ref-input"
                  type="text"
                  value={trackingRefInput}
                  onChange={(e) => setTrackingRefInput(e.target.value)}
                  placeholder="e.g., PMK-2026-88123"
                  className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-xs text-slate-900 focus:border-gov-teal focus:outline-none"
                />
              </div>
              <div>
                <label htmlFor="track-sub-date" className="block text-xs font-medium text-slate-700"> {tr("Submission Date (Optional)")} </label>
                <input
                  id="track-sub-date"
                  type="date"
                  value={subDateInput}
                  onChange={(e) => setSubDateInput(e.target.value)}
                  className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-xs text-slate-900 focus:border-gov-teal focus:outline-none"
                />
              </div>
              <button
                type="submit"
                disabled={isStartingTrack}
                className="inline-flex items-center justify-center gap-1.5 rounded-lg bg-gov-teal px-4 py-2 text-xs font-semibold text-white hover:bg-gov-tealDark disabled:opacity-60"
              >
                {isStartingTrack && <Loader2 className="h-3.5 w-3.5 animate-spin" aria-hidden="true" />} {tr("Start Tracking")} </button>
            </form>
          </section>
        )}

        {/* Filter Chips & Search */}
        <section className="rounded-xl bg-white p-4 shadow-sm ring-1 ring-slate-200 space-y-3">
          <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
            <div className="relative flex-1 max-w-md">
              <Search className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-slate-400" aria-hidden="true" />
              <input
                type="search"
                value={searchTerm}
                onChange={(e) => setSearchTerm(e.target.value)}
                placeholder={tr("Search by scheme name or application reference number...")}
                aria-label={tr("Search tracked applications")}
                className="w-full rounded-lg border border-slate-300 bg-white py-2 pl-9 pr-3 text-sm text-slate-900 focus:border-gov-teal focus:outline-none focus:ring-2 focus:ring-gov-teal/20"
              />
            </div>
            <span className="text-xs text-slate-500">
              {tr("Showing")} <strong>{items.length}</strong> {tr("of")}{" "}
              <strong>{counts.ALL ?? items.length}</strong> {tr("tracked applications")}
            </span>
          </div>

          <div className="flex flex-wrap gap-2">
            {TRACKING_FILTER_OPTIONS.map((opt) => (
              <button
                key={opt.value}
                type="button"
                onClick={() => setStatusFilter(opt.value)}
                className={`rounded-full px-3 py-1 text-xs font-semibold transition ${
                  statusFilter === opt.value
                    ? "bg-gov-navy text-white"
                    : "bg-slate-100 text-slate-700 hover:bg-slate-200"
                }`}
              >
                {tr(opt.label)}
              </button>
            ))}
          </div>
        </section>

        {/* Application Status Cards or Empty State */}
        {isLoading ? (
          <div className="flex justify-center rounded-xl bg-white p-12 shadow-sm ring-1 ring-slate-200">
            <Loader2 className="h-7 w-7 animate-spin text-gov-teal" aria-hidden="true" />
          </div>
        ) : items.length === 0 ? (
          <section className="rounded-2xl bg-white p-10 text-center shadow-sm ring-1 ring-slate-200">
            <FileCheck2 className="mx-auto h-10 w-10 text-slate-400" aria-hidden="true" />
            <h2 className="mt-3 text-base font-semibold text-gov-navy"> {tr("No Submitted Applications Tracked")} </h2>
            <p className="mt-1 text-sm text-slate-600">
              {tr(
                searchTerm || statusFilter !== "ALL"
                  ? "No tracked applications match your current filter or search."
                  : "Prepare an application in Application Prep first, then record your official portal reference number above to track its status."
              )}
            </p>
            <Link
              to="/applications"
              className="mt-4 inline-flex items-center gap-2 rounded-lg bg-gov-teal px-4 py-2 text-xs font-semibold text-white hover:bg-gov-tealDark"
            > {tr("Go to Application Prep")} </Link>
          </section>
        ) : (
          <div className="grid gap-4 md:grid-cols-2">
            {items.map((item) => (
              <ApplicationStatusCard key={item.id} item={item} />
            ))}
          </div>
        )}
      </div>
    </PortalShell>
  );
}
