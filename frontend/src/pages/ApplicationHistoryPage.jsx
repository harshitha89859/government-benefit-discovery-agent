import { useCallback, useEffect, useState } from "react";
import {
  CheckCircle2,
  ClipboardList,
  Edit3,
  Eye,
  FilePlus2,
  Loader2,
  Sparkles,
  Trash2,
} from "lucide-react";
import { Link, useNavigate, useSearchParams } from "react-router-dom";
import AlertBanner from "../components/AlertBanner";
import { ApplicationStatusBadge } from "../components/ApplicationStatusBadge";
import ConfirmDialog from "../components/ConfirmDialog";
import PortalShell from "../components/PortalShell";
import RequiredDocumentsPrompt from "../components/RequiredDocumentsPrompt";
import { OCCUPATION_CATEGORY_OPTIONS, formatOptionLabel } from "../data/profileOptions";
import { extractApiErrorMessage } from "../services/api";
import { applicationService } from "../services/applicationService";
import { schemeService } from "../services/schemeService";
import { useLanguage } from "../context/LanguageContext";

export default function ApplicationHistoryPage() {
  const { tr } = useLanguage();
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();
  const preselectedSchemeId = searchParams.get("schemeId") || "";

  const [schemeForms, setSchemeForms] = useState([]);
  const [eligibleSchemeIds, setEligibleSchemeIds] = useState(null);
  const [occupationCategory, setOccupationCategory] = useState("");
  const [showAllSchemes, setShowAllSchemes] = useState(false);
  const [applications, setApplications] = useState([]);
  const [selectedSchemeId, setSelectedSchemeId] = useState(preselectedSchemeId);

  const [isLoading, setIsLoading] = useState(true);
  const [pendingDelete, setPendingDelete] = useState(null);
  const [isDeleting, setIsDeleting] = useState(false);
  const [errorMsg, setErrorMsg] = useState("");
  const [successMsg, setSuccessMsg] = useState("");

  const loadData = useCallback(async () => {
    setIsLoading(true);
    setErrorMsg("");
    try {
      const [formsData, appsData, eligibleData] = await Promise.all([
        applicationService.listSchemeForms(),
        applicationService.listMyApplications(),
        schemeService.getEligibleSchemes
          ? schemeService.getEligibleSchemes().catch(() => null)
          : Promise.resolve(null),
      ]);
      const forms = formsData || [];
      setSchemeForms(forms);
      setApplications(appsData.items || []);

      let nextEligibleSet = null;
      if (eligibleData?.items) {
        nextEligibleSet = new Set(eligibleData.items.map((s) => s.id));
        setEligibleSchemeIds(nextEligibleSet);
        setOccupationCategory(eligibleData.occupation_category || "");
      }

      const preferredList =
        nextEligibleSet && !showAllSchemes
          ? forms.filter((f) => nextEligibleSet.has(f.scheme_id))
          : forms;
      const candidateForms = preferredList.length > 0 ? preferredList : forms;

      if (preselectedSchemeId && forms.some((f) => f.scheme_id === preselectedSchemeId)) {
        setSelectedSchemeId(preselectedSchemeId);
        if (nextEligibleSet && !nextEligibleSet.has(preselectedSchemeId)) {
          setShowAllSchemes(true);
        }
      } else if (candidateForms.length > 0 && !selectedSchemeId) {
        setSelectedSchemeId(candidateForms[0].scheme_id);
      }
    } catch (error) {
      setErrorMsg(extractApiErrorMessage(error, tr("Unable to load application forms and drafts.")));
    } finally {
      setIsLoading(false);
    }
  }, [selectedSchemeId]);

  useEffect(() => {
    loadData();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  function handleStartNewApplication() {
    if (!selectedSchemeId) return;
    navigate(`/schemes/${selectedSchemeId}/apply?new=1`);
  }

  async function confirmDelete() {
    if (!pendingDelete) return;
    setIsDeleting(true);
    setErrorMsg("");
    try {
      await applicationService.deleteApplication(pendingDelete.id);
      setSuccessMsg(`Deleted draft for '${pendingDelete.scheme_name}'.`);
      setPendingDelete(null);
      await loadData();
    } catch (error) {
      setErrorMsg(extractApiErrorMessage(error, tr("Unable to delete application draft.")));
    } finally {
      setIsDeleting(false);
    }
  }

  const filteredForms =
    eligibleSchemeIds && !showAllSchemes
      ? schemeForms.filter((item) => eligibleSchemeIds.has(item.scheme_id))
      : schemeForms;
  const displayedForms = filteredForms.length > 0 ? filteredForms : schemeForms;

  return (
    <PortalShell>
      <div className="mx-auto max-w-6xl space-y-6">
        {/* Banner */}
        <section className="rounded-2xl bg-gradient-to-r from-gov-navy via-gov-blue to-gov-slate p-6 text-white shadow-md">
          <span className="inline-flex items-center gap-1.5 rounded-full bg-gov-teal/20 px-3 py-1 text-xs font-semibold text-teal-200 ring-1 ring-teal-300/30">
            <Sparkles className="h-3.5 w-3.5" aria-hidden="true" /> {tr("Application Form Assistance & Auto-Fill")} </span>
          <h1 className="mt-2.5 text-2xl font-bold tracking-tight"> {tr("Prepare Scheme Applications")} </h1>
          <p className="mt-1 text-sm text-slate-200"> {tr("Select a government scheme to load its structured form and automatically fill matching fields from your Citizen Profile and uploaded documents.")} </p>
        </section>

        <AlertBanner variant="error" message={errorMsg} onDismiss={() => setErrorMsg("")} />
        <AlertBanner variant="success" message={successMsg} onDismiss={() => setSuccessMsg("")} />

        {/* Scheme Launcher */}
        <section className="rounded-xl bg-white p-6 shadow-sm ring-1 ring-slate-200 space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div className="flex items-center gap-2">
              <FilePlus2 className="h-5 w-5 text-gov-teal" aria-hidden="true" />
              <h2 className="text-base font-bold text-gov-navy"> {tr("Start Auto-Filled Application for a Scheme")} </h2>
            </div>
            {eligibleSchemeIds && occupationCategory && (
              <label className="inline-flex items-center gap-2 text-xs text-slate-600 cursor-pointer">
                <input
                  type="checkbox"
                  checked={showAllSchemes}
                  onChange={(e) => {
                    const checked = e.target.checked;
                    setShowAllSchemes(checked);
                    const nextList = checked
                      ? schemeForms
                      : schemeForms.filter((f) => eligibleSchemeIds.has(f.scheme_id));
                    if (nextList.length > 0 && !nextList.some((f) => f.scheme_id === selectedSchemeId)) {
                      setSelectedSchemeId(nextList[0].scheme_id);
                    }
                  }}
                  className="h-3.5 w-3.5 rounded border-slate-300 text-gov-teal"
                />
                <span>{tr("Show all schemes")}</span>
              </label>
            )}
          </div>

          {occupationCategory && !showAllSchemes && (
            <p className="text-xs text-gov-tealDark font-medium">
              {tr("Showing eligible schemes for your occupation:")}{" "}
              {tr(formatOptionLabel(OCCUPATION_CATEGORY_OPTIONS, occupationCategory))}
            </p>
          )}

          <div className="flex flex-col gap-3 sm:flex-row sm:items-end">
            <div className="flex-1">
              <label htmlFor="scheme-form-select" className="block text-xs font-medium text-slate-700"> {tr("Select Government Scheme")} </label>
              <select
                id="scheme-form-select"
                value={selectedSchemeId}
                onChange={(e) => setSelectedSchemeId(e.target.value)}
                disabled={isLoading || displayedForms.length === 0}
                className="mt-1 w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm text-slate-900 focus:border-gov-teal focus:outline-none focus:ring-2 focus:ring-gov-teal/20"
              >
                {displayedForms.map((item) => (
                  <option key={item.id} value={item.scheme_id}>
                    {item.scheme_name} ({item.category} • {item.total_fields} fields)
                  </option>
                ))}
              </select>
            </div>

            <button
              type="button"
              onClick={handleStartNewApplication}
              disabled={!selectedSchemeId}
              className="inline-flex shrink-0 items-center justify-center gap-2 rounded-lg bg-gov-teal px-5 py-2.5 text-sm font-semibold text-white hover:bg-gov-tealDark disabled:opacity-60"
            >
              <Sparkles className="h-4 w-4" aria-hidden="true" /> {tr("Start & Auto-Fill")}{" "}
            </button>
          </div>

          {selectedSchemeId && <RequiredDocumentsPrompt schemeId={selectedSchemeId} compact />}
        </section>

        {/* Prepared Applications & Drafts */}
        <section className="rounded-xl bg-white p-6 shadow-sm ring-1 ring-slate-200 space-y-4">
          <div className="flex items-center justify-between">
            <h2 className="flex items-center gap-2 text-base font-bold text-gov-navy">
              <ClipboardList className="h-5 w-5 text-gov-teal" aria-hidden="true" /> {tr("Prepared Applications & Drafts (")}{applications.length})
            </h2>
          </div>

          {isLoading ? (
            <div className="flex justify-center py-10">
              <Loader2 className="h-7 w-7 animate-spin text-gov-teal" aria-hidden="true" />
            </div>
          ) : applications.length === 0 ? (
            <div className="rounded-xl border border-dashed border-slate-300 bg-slate-50 p-8 text-center">
              <p className="text-sm font-medium text-gov-navy">{tr("No prepared applications yet")}</p>
              <p className="mt-1 text-xs text-slate-600">
                {tr('Select a scheme above and click "Start & Auto-Fill" to prepare your first application draft.')}
              </p>
            </div>
          ) : (
            <div className="space-y-3">
              {applications.map((app) => (
                <article
                  key={app.id}
                  className="flex flex-col justify-between gap-4 rounded-xl border border-slate-200 bg-slate-50/60 p-4 sm:flex-row sm:items-center"
                >
                  <div className="space-y-1.5 flex-1">
                    <div className="flex flex-wrap items-center gap-2">
                      <h3 className="text-sm font-bold text-gov-navy">{app.scheme_name}</h3>
                      <ApplicationStatusBadge status={app.status} />
                      {app.status === "CONFIRMED" && (
                        <span className="inline-flex items-center gap-1 text-xs font-semibold text-emerald-700">
                          <CheckCircle2 className="h-3.5 w-3.5" aria-hidden="true" /> {tr("Ready for Submission")} </span>
                      )}
                    </div>
                    <p className="text-xs text-slate-600">{app.form_name}</p>
                    <div className="flex flex-wrap items-center gap-4 text-xs text-slate-500">
                      <span> {tr("Completion:")} <strong className="text-gov-navy">{app.completion_percentage}%</strong>
                      </span>
                      <span>{tr("Updated:")} {new Date(app.updated_at).toLocaleString()}</span>
                    </div>
                    <div className="h-1.5 w-full max-w-xs overflow-hidden rounded-full bg-slate-200">
                      <div
                        className="h-full rounded-full bg-gov-teal"
                        style={{ width: `${app.completion_percentage}%` }}
                      />
                    </div>
                  </div>

                  <div className="flex flex-wrap items-center gap-2 shrink-0">
                    <Link
                      to={`/applications/${app.id}`}
                      className="inline-flex items-center gap-1 rounded-lg bg-gov-navy px-3 py-1.5 text-xs font-semibold text-white hover:bg-gov-blue"
                    >
                      <Edit3 className="h-3.5 w-3.5" aria-hidden="true" />
                      {tr(app.status === "CONFIRMED" ? "Edit Application" : "Continue Editing")}
                    </Link>
                    <Link
                      to={`/applications/${app.id}/preview`}
                      className="inline-flex items-center gap-1 rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-xs font-semibold text-gov-navy hover:bg-slate-50"
                    >
                      <Eye className="h-3.5 w-3.5 text-gov-teal" aria-hidden="true" /> {tr("Preview")} </Link>
                    {app.status === "CONFIRMED" && (
                      <Link
                        to={`/submission/${app.id}`}
                        className="inline-flex items-center gap-1 rounded-lg bg-gov-teal px-3 py-1.5 text-xs font-semibold text-white hover:bg-gov-tealDark"
                      > {tr("Submit")} </Link>
                    )}
                    <button
                      type="button"
                      onClick={() => setPendingDelete(app)}
                      aria-label={`Delete application for ${app.scheme_name}`}
                      className="inline-flex items-center rounded-lg border border-red-200 bg-white p-1.5 text-red-600 hover:bg-red-50"
                    >
                      <Trash2 className="h-3.5 w-3.5" aria-hidden="true" />
                    </button>
                  </div>
                </article>
              ))}
            </div>
          )}
        </section>

        <ConfirmDialog
          open={Boolean(pendingDelete)}
          title={tr("Delete Prepared Application")}
          message={`Are you sure you want to delete the prepared application for "${pendingDelete?.scheme_name || ""}"? Your Citizen Profile and document records will remain intact.`}
          confirmLabel={tr("Delete Draft")}
          isBusy={isDeleting}
          onConfirm={confirmDelete}
          onCancel={() => setPendingDelete(null)}
        />
      </div>
    </PortalShell>
  );
}
