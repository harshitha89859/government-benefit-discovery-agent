import { useCallback, useEffect, useState } from "react";
import {
  AlertTriangle,
  ArrowLeft,
  CheckCircle2,
  Edit3,
  FileCheck2,
  Info,
  Loader2,
  Save,
} from "lucide-react";
import { Link, useNavigate, useParams } from "react-router-dom";
import AlertBanner from "../components/AlertBanner";
import { ApplicationStatusBadge, FieldSourcePill } from "../components/ApplicationStatusBadge";
import DocumentStatusBadge from "../components/DocumentStatusBadge";
import PortalShell from "../components/PortalShell";
import { extractApiErrorMessage } from "../services/api";
import { applicationService } from "../services/applicationService";
import { useLanguage } from "../context/LanguageContext";

export default function ApplicationPreviewPage() {
  const { tr } = useLanguage();
  const { applicationId } = useParams();
  const navigate = useNavigate();

  const [preview, setPreview] = useState(null);
  const [ackChecked, setAckChecked] = useState(false);

  const [isLoading, setIsLoading] = useState(true);
  const [isConfirming, setIsConfirming] = useState(false);
  const [errorMsg, setErrorMsg] = useState("");
  const [successMsg, setSuccessMsg] = useState("");

  const loadPreview = useCallback(async () => {
    setIsLoading(true);
    setErrorMsg("");
    try {
      const data = await applicationService.getPreview(applicationId);
      setPreview(data);
      setAckChecked(Boolean(data.citizen_acknowledged));
    } catch (error) {
      setErrorMsg(extractApiErrorMessage(error, tr("Unable to load application preview.")));
    } finally {
      setIsLoading(false);
    }
  }, [applicationId]);

  useEffect(() => {
    loadPreview();
  }, [loadPreview]);

  async function handleConfirmDetails() {
    if (!preview) return;
    if (!ackChecked) {
      setErrorMsg(
        tr("Please acknowledge that you have checked all entered details before confirming.")
      );
      return;
    }

    setIsConfirming(true);
    setErrorMsg("");
    setSuccessMsg("");
    try {
      await applicationService.confirmApplication(preview.application_id, {
        acknowledgeResponsibility: true,
      });
      setSuccessMsg(
        tr("Application details confirmed! Prepared application is saved as CONFIRMED (not submitted externally).")
      );
      await loadPreview();
    } catch (error) {
      setErrorMsg(extractApiErrorMessage(error, tr("Unable to confirm application.")));
    } finally {
      setIsConfirming(false);
    }
  }

  return (
    <PortalShell>
      <div className="mx-auto max-w-5xl space-y-6">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <button
            type="button"
            onClick={() => navigate(`/applications/${applicationId}`)}
            className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-xs font-semibold text-slate-700 hover:bg-slate-50"
          >
            <ArrowLeft className="h-3.5 w-3.5" aria-hidden="true" /> {tr("Edit Application")} </button>

          <Link
            to="/applications"
            className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-xs font-semibold text-gov-navy hover:bg-slate-50"
          > {tr("All Prepared Applications")} </Link>
        </div>

        <AlertBanner variant="error" message={errorMsg} onDismiss={() => setErrorMsg("")} />
        <AlertBanner variant="success" message={successMsg} onDismiss={() => setSuccessMsg("")} />

        {isLoading ? (
          <div className="flex justify-center rounded-xl bg-white p-12 shadow-sm ring-1 ring-slate-200">
            <Loader2 className="h-7 w-7 animate-spin text-gov-teal" aria-hidden="true" />
          </div>
        ) : preview ? (
          <>
            {/* Preview Banner */}
            <section className="rounded-2xl bg-gradient-to-r from-gov-navy via-gov-blue to-gov-slate p-6 text-white shadow-md">
              <div className="flex flex-col gap-4 sm:flex-row sm:items-start sm:justify-between">
                <div>
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="inline-flex items-center gap-1.5 rounded-full bg-gov-teal/20 px-3 py-1 text-xs font-semibold text-teal-200 ring-1 ring-teal-300/30">
                      <FileCheck2 className="h-3.5 w-3.5" aria-hidden="true" /> {tr("Application Preview")} </span>
                    <ApplicationStatusBadge status={preview.status} />
                  </div>
                  <h1 className="mt-2.5 text-xl font-bold sm:text-2xl">{preview.scheme_name}</h1>
                  <p className="mt-1 text-xs text-slate-200">
                    {preview.department} {tr("• Prepared for:")} <strong>{preview.citizen_name}</strong> (
                    {preview.citizen_email})
                  </p>
                </div>

                <div className="rounded-xl bg-white/10 px-4 py-3 text-right ring-1 ring-white/15 shrink-0">
                  <p className="text-[11px] uppercase tracking-wider text-teal-200">{tr("Completion")}</p>
                  <p className="text-2xl font-bold">{preview.completion_percentage}%</p>
                </div>
              </div>
            </section>

            {/* Missing Required Callout */}
            {preview.missing_required_fields?.length > 0 && (
              <section className="rounded-xl border border-amber-200 bg-amber-50 p-4 text-xs text-amber-900 space-y-2">
                <p className="flex items-center gap-1.5 font-bold">
                  <AlertTriangle className="h-4 w-4 text-amber-700" aria-hidden="true" /> {tr("Missing Required Information (")}{preview.missing_required_fields.length})
                </p>
                <ul className="list-disc pl-5 space-y-0.5">
                  {preview.missing_required_fields.map((item) => (
                    <li key={item.field_key}>{item.field_label}</li>
                  ))}
                </ul>
                <Link
                  to={`/applications/${preview.application_id}`}
                  className="inline-flex items-center gap-1 font-semibold text-gov-navy underline"
                > {tr("Return to Edit Application to fill missing fields")} </Link>
              </section>
            )}

            {/* Sections Preview */}
            <div className="space-y-4">
              {preview.sections.map((section) => (
                <section
                  key={section.section_key}
                  className="rounded-xl bg-white p-5 shadow-sm ring-1 ring-slate-200"
                >
                  <h2 className="border-b border-slate-100 pb-2 text-base font-bold text-gov-navy">
                    {section.section_title}
                  </h2>

                  <dl className="mt-3 divide-y divide-slate-100 text-sm">
                    {section.fields.map((f) => (
                      <div
                        key={f.field_key}
                        className="flex flex-col gap-1 py-2.5 sm:flex-row sm:items-center sm:justify-between"
                      >
                        <div>
                          <dt className="text-xs font-semibold text-slate-700">
                            {f.field_label}
                            {f.is_required && <span className="ml-0.5 text-red-600">*</span>}
                          </dt>
                          {f.validation_error && (
                            <p className="text-[11px] font-medium text-red-600">
                              {f.validation_error}
                            </p>
                          )}
                        </div>

                        <dd className="flex flex-wrap items-center gap-2.5">
                          <span
                            className={`text-sm ${
                              f.value === null || f.value === "" || f.value === undefined
                                ? "italic text-slate-400"
                                : "font-medium text-slate-900"
                            }`}
                          >
                            {typeof f.value === "boolean"
                              ? tr(f.value ? "Confirmed (Yes)" : "Not Checked")
                              : f.value !== null && f.value !== undefined && f.value !== ""
                              ? String(f.value)
                              : tr("Not Provided")}
                          </span>
                          <FieldSourcePill source={f.source} />
                        </dd>
                      </div>
                    ))}
                  </dl>
                </section>
              ))}
            </div>

            {/* Uploaded Supporting Document References */}
            <section className="rounded-xl bg-white p-5 shadow-sm ring-1 ring-slate-200 space-y-3">
              <div className="flex items-center justify-between">
                <h2 className="text-base font-bold text-gov-navy"> {tr("Supporting Document References")} </h2>
                <Link
                  to={`/schemes/${preview.scheme_id}/documents`}
                  className="text-xs font-semibold text-gov-teal hover:underline"
                > {tr("Open Document Checklist")} </Link>
              </div>

              {preview.document_references?.length === 0 ? (
                <p className="text-xs text-slate-500"> {tr("No scheme-specific document references attached.")} </p>
              ) : (
                <ul className="divide-y divide-slate-100 text-xs">
                  {preview.document_references.map((doc, idx) => (
                    <li
                      key={`${doc.requirement_name}-${idx}`}
                      className="flex flex-wrap items-center justify-between gap-2 py-2.5"
                    >
                      <div>
                        <p className="font-semibold text-gov-navy">
                          {doc.requirement_name}{" "}
                          <span className="font-normal text-slate-500">
                            ({tr(doc.is_mandatory ? "Mandatory" : "Optional")})
                          </span>
                        </p>
                        {doc.matched_document_title && (
                          <p className="text-slate-600"> {tr("Matched upload:")} {doc.matched_document_title}
                          </p>
                        )}
                      </div>
                      <DocumentStatusBadge status={doc.status} />
                    </li>
                  ))}
                </ul>
              )}
            </section>

            {/* Responsibility Notice & Confirmation Actions */}
            <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm space-y-4">
              <div className="flex items-start gap-2.5 rounded-lg border border-sky-200 bg-sky-50 p-3.5 text-xs text-sky-900">
                <Info className="mt-0.5 h-4 w-4 shrink-0 text-sky-700" aria-hidden="true" />
                <p>{preview.disclaimer}</p>
              </div>

              <label className="flex items-start gap-2.5 text-xs text-slate-700 cursor-pointer">
                <input
                  type="checkbox"
                  checked={ackChecked}
                  onChange={(e) => setAckChecked(e.target.checked)}
                  disabled={preview.status === "CONFIRMED"}
                  className="mt-0.5 h-4 w-4 rounded border-slate-300 text-gov-teal focus:ring-gov-teal"
                />
                <span> {tr("I have checked all entered and auto-filled information across all sections and confirm responsibility for its accuracy.")} </span>
              </label>

              <div className="flex flex-wrap items-center justify-between gap-3">
                <div className="flex flex-wrap gap-2">
                  <Link
                    to={`/applications/${preview.application_id}`}
                    className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-4 py-2 text-xs font-semibold text-gov-navy hover:bg-slate-50"
                  >
                    <Edit3 className="h-3.5 w-3.5" aria-hidden="true" /> {tr("Edit Application")} </Link>
                  <button
                    type="button"
                    onClick={() => navigate("/applications")}
                    className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-4 py-2 text-xs font-semibold text-gov-navy hover:bg-slate-50"
                  >
                    <Save className="h-3.5 w-3.5" aria-hidden="true" /> {tr("Save & View Drafts")} </button>
                </div>

                {preview.status === "CONFIRMED" ? (
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="inline-flex items-center gap-1.5 rounded-lg bg-emerald-50 px-4 py-2 text-xs font-bold text-emerald-700 ring-1 ring-emerald-200">
                      <CheckCircle2 className="h-4 w-4" aria-hidden="true" /> {tr("Confirmed")}{" "}
                      {preview.confirmed_at
                        ? `on ${new Date(preview.confirmed_at).toLocaleString()}`
                        : ""}
                    </span>
                    <Link
                      to={`/submission/${preview.application_id}`}
                      className="inline-flex items-center gap-1.5 rounded-lg bg-gov-teal px-4 py-2 text-xs font-semibold text-white hover:bg-gov-tealDark"
                    > {tr("Proceed to Submission")} </Link>
                    <Link
                      to="/tracking"
                      className="inline-flex items-center gap-1.5 rounded-lg bg-gov-navy px-4 py-2 text-xs font-semibold text-white hover:bg-gov-blue"
                    > {tr("Track Application Status")} </Link>
                  </div>
                ) : (
                  <button
                    type="button"
                    onClick={handleConfirmDetails}
                    disabled={isConfirming}
                    className="inline-flex items-center gap-2 rounded-lg bg-gov-teal px-5 py-2.5 text-sm font-semibold text-white hover:bg-gov-tealDark disabled:opacity-60"
                  >
                    {isConfirming ? (
                      <Loader2 className="h-4 w-4 animate-spin" aria-hidden="true" />
                    ) : (
                      <CheckCircle2 className="h-4 w-4" aria-hidden="true" />
                    )} {tr("Confirm Details")} </button>
                )}
              </div>
            </section>
          </>
        ) : null}
      </div>
    </PortalShell>
  );
}
