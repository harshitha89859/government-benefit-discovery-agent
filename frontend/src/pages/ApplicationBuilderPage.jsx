import { useCallback, useEffect, useMemo, useState } from "react";
import {
  AlertCircle,
  ArrowLeft,
  ClipboardList,
  Eye,
  Info,
  Loader2,
  RefreshCw,
  Save,
  Sparkles,
} from "lucide-react";
import { Link, useNavigate, useParams, useSearchParams } from "react-router-dom";
import AlertBanner from "../components/AlertBanner";
import { ApplicationStatusBadge, FieldSourcePill } from "../components/ApplicationStatusBadge";
import PortalShell from "../components/PortalShell";
import RequiredDocumentsPrompt from "../components/RequiredDocumentsPrompt";
import { extractApiErrorMessage } from "../services/api";
import { applicationService } from "../services/applicationService";
import { useLanguage } from "../context/LanguageContext";

export default function ApplicationBuilderPage() {
  const { tr } = useLanguage();
  const { applicationId, schemeId } = useParams();
  const [searchParams] = useSearchParams();
  const isNewApplication = searchParams.get("new") === "1";
  const navigate = useNavigate();

  const [documentsStepConfirmed, setDocumentsStepConfirmed] = useState(Boolean(applicationId));
  const [application, setApplication] = useState(null);
  const [formValues, setFormValues] = useState({});
  const [clientErrors, setClientErrors] = useState({});

  const [isLoading, setIsLoading] = useState(Boolean(applicationId));
  const [isSaving, setIsSaving] = useState(false);
  const [isRefreshing, setIsRefreshing] = useState(false);
  const [errorMsg, setErrorMsg] = useState("");
  const [successMsg, setSuccessMsg] = useState("");

  const syncFromApplication = useCallback((appData) => {
    setApplication(appData);
    const initial = {};
    for (const field of appData?.form?.fields || []) {
      const val = appData.field_values?.[field.field_key];
      if (field.field_type === "checkbox") {
        initial[field.field_key] = Boolean(val);
      } else {
        initial[field.field_key] = val === null || val === undefined ? "" : String(val);
      }
    }
    setFormValues(initial);
    setClientErrors(appData?.validation_summary?.field_errors || {});
  }, []);

  useEffect(() => {
    setDocumentsStepConfirmed(Boolean(applicationId));
  }, [applicationId, schemeId]);

  useEffect(() => {
    if (!applicationId && schemeId && !documentsStepConfirmed) {
      setIsLoading(false);
      return;
    }

    let active = true;
    async function load() {
      setIsLoading(true);
      setErrorMsg("");
      try {
        let data;
        if (applicationId) {
          data = await applicationService.getApplication(applicationId);
        } else if (schemeId) {
          data = await applicationService.startForScheme(schemeId, !isNewApplication);
        }
        if (active && data) {
          syncFromApplication(data);
        }
      } catch (error) {
        if (active) {
          setErrorMsg(extractApiErrorMessage(error, tr("Unable to load application form.")));
        }
      } finally {
        if (active) setIsLoading(false);
      }
    }
    load();
    return () => {
      active = false;
    };
  }, [applicationId, schemeId, documentsStepConfirmed, isNewApplication, syncFromApplication]);

  const sectionsWithFields = useMemo(() => {
    if (!application?.form) return [];
    const fields = application.form.fields || [];
    const sections = application.form.sections || [];
    return sections
      .map((sec) => ({
        ...sec,
        fields: fields.filter((f) => f.section_key === sec.key),
      }))
      .filter((sec) => sec.fields.length > 0);
  }, [application]);

  function buildPayloadValues() {
    const out = {};
    for (const field of application?.form?.fields || []) {
      const raw = formValues[field.field_key];
      if (field.field_type === "checkbox") {
        out[field.field_key] = Boolean(raw);
      } else if (raw === undefined || raw === null || String(raw).trim() === "") {
        out[field.field_key] = null;
      } else if (field.field_type === "number") {
        const parsed = Number(String(raw).replace(/,/g, "").trim());
        out[field.field_key] = Number.isNaN(parsed) ? raw : parsed;
      } else {
        out[field.field_key] = String(raw).trim();
      }
    }
    return out;
  }

  function handleFieldChange(fieldKey, value) {
    setFormValues((prev) => ({ ...prev, [fieldKey]: value }));
    setClientErrors((prev) => {
      const next = { ...prev };
      delete next[fieldKey];
      return next;
    });
  }

  async function handleSaveDraft(goToPreview = false) {
    if (!application?.id) return;
    setIsSaving(true);
    setErrorMsg("");
    setSuccessMsg("");
    try {
      const updated = await applicationService.saveDraft(
        application.id,
        buildPayloadValues()
      );
      syncFromApplication(updated);
      if (goToPreview) {
        navigate(`/applications/${updated.id}/preview`);
      } else {
        setSuccessMsg(
          tr("Application draft saved. Your original Citizen Profile and document records remain unchanged.")
        );
      }
    } catch (error) {
      setErrorMsg(extractApiErrorMessage(error, tr("Unable to save application draft.")));
    } finally {
      setIsSaving(false);
    }
  }

  async function handleRefreshAutofill() {
    if (!application?.id) return;
    setIsRefreshing(true);
    setErrorMsg("");
    setSuccessMsg("");
    try {
      const updated = await applicationService.refreshAutofill(application.id);
      syncFromApplication(updated);
      setSuccessMsg(
        tr("Refreshed blank fields using latest Citizen Profile and uploaded document details without overwriting your manual edits.")
      );
    } catch (error) {
      setErrorMsg(extractApiErrorMessage(error, tr("Unable to refresh auto-fill data.")));
    } finally {
      setIsRefreshing(false);
    }
  }

  return (
    <PortalShell>
      <div className="mx-auto max-w-5xl space-y-6">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <Link
            to="/applications"
            className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-xs font-semibold text-slate-700 hover:bg-slate-50"
          >
            <ArrowLeft className="h-3.5 w-3.5" aria-hidden="true" /> {tr("All Applications")} </Link>

          <div className="flex flex-wrap items-center gap-2">
            {schemeId && !applicationId && documentsStepConfirmed && (
              <button
                type="button"
                onClick={() => setDocumentsStepConfirmed(false)}
                className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-xs font-semibold text-gov-navy hover:bg-slate-50"
              >
                <ClipboardList className="h-3.5 w-3.5 text-gov-teal" aria-hidden="true" />{" "}
                {tr("Required Documents")}
              </button>
            )}
            {application && documentsStepConfirmed && (
              <button
                type="button"
                onClick={() => handleSaveDraft(true)}
                disabled={isSaving}
                className="inline-flex items-center gap-1.5 rounded-lg bg-gov-teal px-4 py-2 text-xs font-semibold text-white hover:bg-gov-tealDark disabled:opacity-60"
              >
                <Eye className="h-3.5 w-3.5" aria-hidden="true" /> {tr("Save & Preview Application")} </button>
            )}
          </div>
        </div>

        <AlertBanner variant="error" message={errorMsg} onDismiss={() => setErrorMsg("")} />
        <AlertBanner variant="success" message={successMsg} onDismiss={() => setSuccessMsg("")} />

        {!documentsStepConfirmed && schemeId && !applicationId ? (
          <RequiredDocumentsPrompt
            schemeId={schemeId}
            onContinue={() => setDocumentsStepConfirmed(true)}
          />
        ) : isLoading ? (
          <div className="flex flex-col items-center justify-center rounded-xl bg-white p-12 shadow-sm ring-1 ring-slate-200">
            <Loader2 className="h-7 w-7 animate-spin text-gov-teal" aria-hidden="true" />
            <p className="mt-3 text-sm text-slate-600"> {tr("Loading scheme form & running auto-fill from Profile and Uploaded Documents...")} </p>
          </div>
        ) : application ? (
          <>
            {/* Header & Auto-Fill Metrics */}
            <section className="rounded-2xl bg-gradient-to-r from-gov-navy via-gov-blue to-gov-slate p-6 text-white shadow-md">
              <div className="flex flex-col gap-4 sm:flex-row sm:items-start sm:justify-between">
                <div>
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="inline-flex items-center gap-1.5 rounded-full bg-gov-teal/20 px-3 py-1 text-xs font-semibold text-teal-200 ring-1 ring-teal-300/30">
                      <Sparkles className="h-3.5 w-3.5" aria-hidden="true" /> {tr("Auto-Filled Application Builder")} </span>
                    <ApplicationStatusBadge status={application.status} />
                  </div>
                  <h1 className="mt-2.5 text-xl font-bold sm:text-2xl">
                    {application.scheme_name}
                  </h1>
                  <p className="mt-1 text-xs text-slate-200">{application.form.form_description}</p>
                </div>

                <div className="rounded-xl bg-white/10 px-4 py-3 text-right ring-1 ring-white/15 shrink-0">
                  <p className="text-[11px] uppercase tracking-wider text-teal-200">{tr("Completion")}</p>
                  <p className="text-2xl font-bold">{application.completion_percentage}%</p>
                </div>
              </div>

              <div className="mt-4 h-2 w-full overflow-hidden rounded-full bg-white/20">
                <div
                  className="h-full rounded-full bg-gov-teal transition-all"
                  style={{ width: `${application.completion_percentage}%` }}
                />
              </div>

              <div className="mt-3 flex flex-wrap items-center gap-4 text-xs text-slate-200">
                <span> {tr("From Citizen Profile:")}{" "}
                  <strong>{application.autofill_stats?.citizen_profile ?? 0}</strong>
                </span>
                <span> {tr("From Uploaded Documents:")}{" "}
                  <strong>{application.autofill_stats?.confirmed_ocr ?? 0}</strong>
                </span>
                <span> {tr("Edited / Manual:")}{" "}
                  <strong>{application.autofill_stats?.manual_or_edited ?? 0}</strong>
                </span>
                <span> {tr("Needs Input:")} <strong>{application.autofill_stats?.empty ?? 0}</strong>
                </span>
              </div>
            </section>

            {/* Info Notice */}
            <div className="flex flex-col gap-3 rounded-xl border border-sky-200 bg-sky-50 px-4 py-3 text-xs text-sky-900 sm:flex-row sm:items-center sm:justify-between">
              <div className="flex items-start gap-2.5">
                <Info className="mt-0.5 h-4 w-4 shrink-0 text-sky-700" aria-hidden="true" />
                <p>
                  {tr(
                    "Only your Citizen Profile and uploaded document details are auto-filled. Editing any field here keeps your original Profile and document records unchanged."
                  )}
                </p>
              </div>
              {application.status !== "CONFIRMED" && (
                <button
                  type="button"
                  onClick={handleRefreshAutofill}
                  disabled={isRefreshing}
                  className="inline-flex shrink-0 items-center gap-1.5 rounded-lg border border-sky-300 bg-white px-3 py-1.5 text-xs font-semibold text-sky-900 hover:bg-sky-100 disabled:opacity-60"
                >
                  {isRefreshing ? (
                    <Loader2 className="h-3.5 w-3.5 animate-spin" aria-hidden="true" />
                  ) : (
                    <RefreshCw className="h-3.5 w-3.5" aria-hidden="true" />
                  )} {tr("Refresh Auto-Fill")} </button>
              )}
            </div>

            {/* Validation Overview if incomplete */}
            {application.validation_summary?.missing_required_fields?.length > 0 && (
              <div className="rounded-xl border border-amber-200 bg-amber-50 p-4 text-xs text-amber-900">
                <p className="flex items-center gap-1.5 font-semibold">
                  <AlertCircle className="h-4 w-4 text-amber-700" aria-hidden="true" /> {tr("Missing Required Fields (")}{application.validation_summary.missing_required_fields.length})
                </p>
                <p className="mt-1">
                  {application.validation_summary.missing_required_fields
                    .map((m) => m.field_label)
                    .join(" • ")}
                </p>
              </div>
            )}

            {/* Organized Form Sections */}
            <div className="space-y-6">
              {sectionsWithFields.map((section) => (
                <section
                  key={section.key}
                  className="rounded-xl bg-white p-6 shadow-sm ring-1 ring-slate-200 space-y-4"
                >
                  <div className="border-b border-slate-100 pb-3">
                    <h2 className="text-base font-bold text-gov-navy">{section.title}</h2>
                    {section.description && (
                      <p className="mt-0.5 text-xs text-slate-500">{section.description}</p>
                    )}
                  </div>

                  <div className="grid gap-5 sm:grid-cols-2">
                    {section.fields.map((field) => {
                      const srcMeta = application.field_sources?.[field.field_key];
                      const currentErr = clientErrors[field.field_key];
                      const val = formValues[field.field_key];
                      const inputId = `app-field-${field.field_key}`;
                      const isFullWidth =
                        field.field_type === "address" || field.field_type === "checkbox";

                      return (
                        <div
                          key={field.field_key}
                          className={`space-y-1.5 ${isFullWidth ? "sm:col-span-2" : ""}`}
                        >
                          {field.field_type !== "checkbox" && (
                            <div className="flex flex-wrap items-center justify-between gap-2">
                              <label
                                htmlFor={inputId}
                                className="text-xs font-semibold text-slate-800"
                              >
                                {field.field_label}
                                {field.is_required && (
                                  <span className="ml-0.5 text-red-600">*</span>
                                )}
                              </label>
                              <FieldSourcePill source={srcMeta?.source} />
                            </div>
                          )}

                          {field.field_type === "address" ? (
                            <textarea
                              id={inputId}
                              rows={3}
                              value={val ?? ""}
                              onChange={(e) => handleFieldChange(field.field_key, e.target.value)}
                              className={`w-full rounded-lg border px-3 py-2 text-sm text-slate-900 focus:outline-none focus:ring-2 ${
                                currentErr
                                  ? "border-red-400 focus:border-red-500 focus:ring-red-200"
                                  : "border-slate-300 focus:border-gov-teal focus:ring-gov-teal/20"
                              }`}
                            />
                          ) : field.field_type === "dropdown" ? (
                            <select
                              id={inputId}
                              value={val ?? ""}
                              onChange={(e) => handleFieldChange(field.field_key, e.target.value)}
                              className={`w-full rounded-lg border bg-white px-3 py-2 text-sm text-slate-900 focus:outline-none focus:ring-2 ${
                                currentErr
                                  ? "border-red-400 focus:border-red-500 focus:ring-red-200"
                                  : "border-slate-300 focus:border-gov-teal focus:ring-gov-teal/20"
                              }`}
                            >
                              <option value="">{tr("-- Select --")}</option>
                              {(field.options || []).map((opt) => (
                                <option key={opt} value={opt}>
                                  {opt}
                                </option>
                              ))}
                            </select>
                          ) : field.field_type === "radio" ? (
                            <div className="flex flex-wrap gap-4 pt-1" role="radiogroup" aria-labelledby={inputId}>
                              {(field.options || []).map((opt) => (
                                <label
                                  key={opt}
                                  className="inline-flex items-center gap-2 text-sm text-slate-800 cursor-pointer"
                                >
                                  <input
                                    type="radio"
                                    name={`radio-${field.field_key}`}
                                    value={opt}
                                    checked={val === opt}
                                    onChange={(e) => handleFieldChange(field.field_key, e.target.value)}
                                    className="h-4 w-4 border-slate-300 text-gov-teal focus:ring-gov-teal"
                                  />
                                  <span>{opt}</span>
                                </label>
                              ))}
                            </div>
                          ) : field.field_type === "checkbox" ? (
                            <div className="rounded-lg border border-slate-200 bg-slate-50 p-3 flex flex-wrap items-center justify-between gap-2">
                              <label
                                htmlFor={inputId}
                                className="flex items-start gap-2.5 text-xs font-medium text-slate-800 cursor-pointer"
                              >
                                <input
                                  id={inputId}
                                  type="checkbox"
                                  checked={Boolean(val)}
                                  onChange={(e) =>
                                    handleFieldChange(field.field_key, e.target.checked)
                                  }
                                  className="mt-0.5 h-4 w-4 rounded border-slate-300 text-gov-teal focus:ring-gov-teal"
                                />
                                <span>
                                  {field.field_label}
                                  {field.is_required && (
                                    <span className="ml-0.5 text-red-600">*</span>
                                  )}
                                </span>
                              </label>
                              <FieldSourcePill source={srcMeta?.source} />
                            </div>
                          ) : (
                            <input
                              id={inputId}
                              type={field.field_type === "number" ? "number" : "text"}
                              placeholder={
                                field.field_type === "date"
                                  ? "YYYY-MM-DD"
                                  : `Enter ${field.field_label.toLowerCase()}`
                              }
                              value={val ?? ""}
                              onChange={(e) => handleFieldChange(field.field_key, e.target.value)}
                              className={`w-full rounded-lg border px-3 py-2 text-sm text-slate-900 focus:outline-none focus:ring-2 ${
                                currentErr
                                  ? "border-red-400 focus:border-red-500 focus:ring-red-200"
                                  : "border-slate-300 focus:border-gov-teal focus:ring-gov-teal/20"
                              }`}
                            />
                          )}

                          {currentErr ? (
                            <p className="text-[11px] font-medium text-red-600">{currentErr}</p>
                          ) : (
                            <>
                              {field.description && (
                                <p className="text-[11px] text-slate-500">{field.description}</p>
                              )}
                              {field.instructions && (
                                <p className="text-[11px] text-gov-tealDark">
                                  {field.instructions}
                                </p>
                              )}
                            </>
                          )}
                        </div>
                      );
                    })}
                  </div>
                </section>
              ))}
            </div>

            {/* Bottom Actions */}
            <div className="flex flex-wrap items-center justify-end gap-3 rounded-xl bg-white p-4 shadow-sm ring-1 ring-slate-200">
              <button
                type="button"
                onClick={() => handleSaveDraft(false)}
                disabled={isSaving}
                className="inline-flex items-center gap-2 rounded-lg border border-slate-300 bg-white px-4 py-2 text-sm font-semibold text-gov-navy hover:bg-slate-50 disabled:opacity-60"
              >
                {isSaving ? (
                  <Loader2 className="h-4 w-4 animate-spin" aria-hidden="true" />
                ) : (
                  <Save className="h-4 w-4" aria-hidden="true" />
                )} {tr("Save Draft")} </button>
              <button
                type="button"
                onClick={() => handleSaveDraft(true)}
                disabled={isSaving}
                className="inline-flex items-center gap-2 rounded-lg bg-gov-teal px-5 py-2 text-sm font-semibold text-white hover:bg-gov-tealDark disabled:opacity-60"
              >
                <Eye className="h-4 w-4" aria-hidden="true" /> {tr("Review & Preview Application")} </button>
            </div>
          </>
        ) : null}
      </div>
    </PortalShell>
  );
}
