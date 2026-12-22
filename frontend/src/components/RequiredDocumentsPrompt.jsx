import { useCallback, useEffect, useState } from "react";
import {
  AlertTriangle,
  ArrowRight,
  CheckCircle2,
  ClipboardList,
  Eye,
  FileCheck2,
  FileText,
  FileUp,
  Loader2,
} from "lucide-react";
import { Link } from "react-router-dom";
import AlertBanner from "./AlertBanner";
import DocumentStatusBadge from "./DocumentStatusBadge";
import { formatFileSize } from "../data/documentOptions";
import { extractApiErrorMessage } from "../services/api";
import { documentService } from "../services/documentService";
import { useLanguage } from "../context/LanguageContext";

const ALLOWED_EXTENSIONS = new Set(["pdf", "jpg", "jpeg", "png"]);
const MAX_SIZE_BYTES = 5 * 1024 * 1024;

export default function RequiredDocumentsPrompt({
  schemeId,
  onContinue,
  continueLabel = "Continue to Application Form",
  compact = false,
  onChecklistLoaded,
}) {
  const { tr } = useLanguage();
  const [checklist, setChecklist] = useState(null);
  const [isLoading, setIsLoading] = useState(true);
  const [uploadingReqId, setUploadingReqId] = useState("");
  const [errorMsg, setErrorMsg] = useState("");
  const [successMsg, setSuccessMsg] = useState("");

  const loadChecklist = useCallback(async () => {
    if (!schemeId || typeof documentService.getSchemeChecklist !== "function") {
      setChecklist(null);
      setIsLoading(false);
      return;
    }
    setIsLoading(true);
    setErrorMsg("");
    try {
      const data = await documentService.getSchemeChecklist(schemeId);
      setChecklist(data);
      if (onChecklistLoaded) {
        onChecklistLoaded(data);
      }
    } catch (error) {
      setErrorMsg(
        extractApiErrorMessage(error, "Unable to load required documents for this scheme.")
      );
    } finally {
      setIsLoading(false);
    }
  }, [schemeId, onChecklistLoaded]);

  useEffect(() => {
    loadChecklist();
  }, [loadChecklist]);

  async function handleQuickUpload(item, event) {
    const file = event.target.files?.[0];
    event.target.value = "";
    if (!file) return;

    const req = item.requirement;
    const ext = (file.name.split(".").pop() || "").toLowerCase();
    if (!ALLOWED_EXTENSIONS.has(ext)) {
      setErrorMsg(tr("Unsupported file format. Only PDF, JPG, JPEG, and PNG are allowed."));
      return;
    }
    if (file.size > MAX_SIZE_BYTES) {
      setErrorMsg(tr("File exceeds the 5 MB size limit."));
      return;
    }

    setUploadingReqId(req.id);
    setErrorMsg("");
    setSuccessMsg("");
    try {
      const fd = new FormData();
      fd.append("document_type", req.document_type || "other");
      fd.append("document_title", req.document_name || "Supporting Document");
      fd.append("file", file);

      if (item.matched_document_id) {
        await documentService.updateMyDocument(item.matched_document_id, fd, true);
      } else {
        await documentService.uploadDocument(fd);
      }

      setSuccessMsg(
        tr("Document uploaded and processed automatically for application auto-fill.")
      );
      await loadChecklist();
    } catch (error) {
      setErrorMsg(extractApiErrorMessage(error, tr("Unable to upload document.")));
    } finally {
      setUploadingReqId("");
    }
  }

  if (isLoading) {
    return (
      <div className="flex items-center justify-center rounded-xl border border-slate-200 bg-white p-8 shadow-sm">
        <Loader2 className="h-5 w-5 animate-spin text-gov-teal mr-2" aria-hidden="true" />
        <span className="text-sm text-slate-600">
          {tr("Checking required documents...")}
        </span>
      </div>
    );
  }

  if (!checklist && !errorMsg) {
    return null;
  }

  const mandatoryDocs = checklist?.mandatory_documents || [];
  const optionalDocs = checklist?.optional_documents || [];
  const totalRequirements = mandatoryDocs.length + optionalDocs.length;
  const missingMandatoryCount = mandatoryDocs.filter((item) => item.is_missing).length;
  const allMandatoryUploaded = mandatoryDocs.length > 0 && missingMandatoryCount === 0;
  const comp = checklist?.completion;

  return (
    <section
      aria-label={tr("Required Documents for Application")}
      className={`rounded-2xl bg-white shadow-sm ring-1 ring-slate-200 ${
        compact ? "p-4 space-y-4 border border-slate-200 bg-slate-50/50" : "p-6 space-y-5"
      }`}
    >
      <div className="flex flex-col gap-3 border-b border-slate-100 pb-4 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <span className="inline-flex items-center gap-1.5 rounded-full bg-teal-50 px-3 py-1 text-xs font-semibold text-gov-tealDark">
            <ClipboardList className="h-3.5 w-3.5" aria-hidden="true" />{" "}
            {tr("Required Documents for Application")}
          </span>
          {checklist?.scheme_name && !compact && (
            <h1 className="mt-2 text-xl font-bold text-gov-navy sm:text-2xl">
              {checklist.scheme_name}
            </h1>
          )}
          <p className="mt-1 text-xs text-slate-600">
            {tr(
              "Upload the required documents below before filling the form. Uploaded details are extracted automatically to auto-fill your application."
            )}
          </p>
        </div>

        {checklist && (
          <div className="flex shrink-0 items-center gap-3 rounded-xl bg-slate-50 px-3.5 py-2.5 ring-1 ring-slate-200">
            <div>
              <p className="text-[11px] font-medium text-slate-500">{tr("Uploaded")}</p>
              <p className="text-sm font-bold text-gov-navy">
                {comp?.uploaded_count ?? 0} / {totalRequirements}
              </p>
            </div>
            <div className="h-7 w-px bg-slate-200" aria-hidden="true" />
            <div>
              <p className="text-[11px] font-medium text-slate-500">{tr("Missing Mandatory")}</p>
              <p
                className={`text-sm font-bold ${
                  missingMandatoryCount > 0 ? "text-amber-700" : "text-emerald-700"
                }`}
              >
                {missingMandatoryCount}
              </p>
            </div>
          </div>
        )}
      </div>

      <AlertBanner variant="error" message={errorMsg} onDismiss={() => setErrorMsg("")} />
      <AlertBanner variant="success" message={successMsg} onDismiss={() => setSuccessMsg("")} />

      {checklist && totalRequirements === 0 ? (
        <div className="rounded-xl border border-slate-200 bg-slate-50 p-4 text-xs text-slate-600">
          {tr("No specific supporting documents are required before starting this application.")}
        </div>
      ) : checklist ? (
        <div className="space-y-4">
          {mandatoryDocs.length > 0 && (
            <DocumentRequirementGroup
              title={`${tr("Mandatory Documents")} (${mandatoryDocs.length})`}
              items={mandatoryDocs}
              schemeId={schemeId}
              uploadingReqId={uploadingReqId}
              onQuickUpload={handleQuickUpload}
              highlightMissing
              tr={tr}
            />
          )}

          {optionalDocs.length > 0 && (
            <DocumentRequirementGroup
              title={`${tr("Optional / Supporting Documents")} (${optionalDocs.length})`}
              items={optionalDocs}
              schemeId={schemeId}
              uploadingReqId={uploadingReqId}
              onQuickUpload={handleQuickUpload}
              highlightMissing={false}
              tr={tr}
            />
          )}
        </div>
      ) : null}

      {onContinue && (
        <div className="flex flex-col gap-3 border-t border-slate-100 pt-4 sm:flex-row sm:items-center sm:justify-between">
          {missingMandatoryCount > 0 ? (
            <div className="flex items-start gap-2 rounded-lg border border-amber-200 bg-amber-50 px-3 py-2 text-xs text-amber-900">
              <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0 text-amber-700" aria-hidden="true" />
              <span>
                {tr(
                  "Some mandatory documents are still missing. Upload them above for automatic form filling, or continue to prepare a draft."
                )}
              </span>
            </div>
          ) : allMandatoryUploaded ? (
            <div className="flex items-center gap-2 text-xs font-semibold text-emerald-700">
              <FileCheck2 className="h-4 w-4 shrink-0" aria-hidden="true" />
              <span>{tr("All mandatory documents have been uploaded.")}</span>
            </div>
          ) : (
            <div />
          )}

          <div className="flex flex-wrap items-center gap-2 shrink-0">
            {errorMsg && (
              <button
                type="button"
                onClick={onContinue}
                className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-4 py-2 text-xs font-semibold text-gov-navy hover:bg-slate-50"
              >
                {tr("Skip & Load Application Form")}
              </button>
            )}
            <button
              type="button"
              onClick={onContinue}
              className="inline-flex items-center justify-center gap-2 rounded-lg bg-gov-teal px-5 py-2.5 text-sm font-semibold text-white shadow-sm transition hover:bg-gov-tealDark"
            >
              <span>{tr(continueLabel)}</span>
              <ArrowRight className="h-4 w-4" aria-hidden="true" />
            </button>
          </div>
        </div>
      )}
    </section>
  );
}

function DocumentRequirementGroup({
  title,
  items,
  schemeId,
  uploadingReqId,
  onQuickUpload,
  highlightMissing,
  tr,
}) {
  return (
    <div className="space-y-2.5">
      <h2 className="flex items-center gap-2 text-sm font-bold text-gov-navy">
        <FileText className="h-4 w-4 text-gov-teal" aria-hidden="true" />
        <span>{title}</span>
      </h2>

      <div className="space-y-2.5">
        {items.map((item) => {
          const req = item.requirement;
          const isUploading = uploadingReqId === req.id;
          const needsUpload = !item.matched_document_id || item.is_missing;
          const uploadParams = new URLSearchParams({
            type: req.document_type || "other",
            title: req.document_name || "",
            schemeId,
            returnTo: `/schemes/${schemeId}/apply`,
          }).toString();

          return (
            <div
              key={req.id}
              className={`flex flex-col justify-between gap-3 rounded-xl border p-3.5 sm:flex-row sm:items-center ${
                highlightMissing && item.is_missing
                  ? "border-amber-200 bg-amber-50/40"
                  : "border-slate-200 bg-slate-50/60"
              }`}
            >
              <div className="space-y-1">
                <div className="flex flex-wrap items-center gap-2">
                  <span className="text-sm font-semibold text-gov-navy">{req.document_name}</span>
                  <span
                    className={`rounded-full px-2 py-0.5 text-[11px] font-semibold ${
                      req.is_mandatory
                        ? "bg-gov-navy/10 text-gov-navy"
                        : "bg-slate-200 text-slate-700"
                    }`}
                  >
                    {tr(req.is_mandatory ? "Mandatory" : "Optional")}
                  </span>
                  <DocumentStatusBadge status={item.status} />
                </div>
                {req.description && <p className="text-xs text-slate-600">{req.description}</p>}
                {req.instructions && (
                  <p className="text-[11px] text-slate-500">
                    {req.instructions} ({(req.accepted_formats || ["pdf", "jpg", "jpeg", "png"])
                      .join(", ")
                      .toUpperCase()}{" "}
                    • {formatFileSize(req.maximum_file_size || MAX_SIZE_BYTES)})
                  </p>
                )}
              </div>

              <div className="flex flex-wrap items-center gap-2 shrink-0">
                {item.matched_document_id && !item.is_missing && (
                  <span className="inline-flex items-center gap-1 rounded-full bg-emerald-50 px-2.5 py-1 text-xs font-semibold text-emerald-700">
                    <CheckCircle2 className="h-3.5 w-3.5" aria-hidden="true" />
                    {tr(item.is_satisfied ? "Ready" : "Uploaded")}
                  </span>
                )}
                {item.matched_document_id && (
                  <Link
                    to={`/documents/${item.matched_document_id}`}
                    className="inline-flex items-center gap-1 rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-xs font-semibold text-gov-navy hover:bg-slate-50"
                  >
                    <Eye className="h-3.5 w-3.5" aria-hidden="true" /> {tr("View")}
                  </Link>
                )}
                {needsUpload && (
                  <>
                    <label
                      className={`inline-flex cursor-pointer items-center gap-1.5 rounded-lg bg-gov-teal px-3 py-1.5 text-xs font-semibold text-white hover:bg-gov-tealDark ${
                        isUploading ? "opacity-60 pointer-events-none" : ""
                      }`}
                    >
                      {isUploading ? (
                        <Loader2 className="h-3.5 w-3.5 animate-spin" aria-hidden="true" />
                      ) : (
                        <FileUp className="h-3.5 w-3.5" aria-hidden="true" />
                      )}
                      <span>
                        {isUploading
                          ? tr("Uploading...")
                          : tr(item.matched_document_id ? "Upload Replacement" : "Upload Document")}
                      </span>
                      <input
                        type="file"
                        accept=".pdf,.jpg,.jpeg,.png"
                        disabled={isUploading}
                        onChange={(e) => onQuickUpload(item, e)}
                        className="sr-only"
                      />
                    </label>
                    <Link
                      to={
                        item.matched_document_id
                          ? `/documents/${item.matched_document_id}/replace?schemeId=${schemeId}&returnTo=${encodeURIComponent(
                              `/schemes/${schemeId}/apply`
                            )}`
                          : `/documents/upload?${uploadParams}`
                      }
                      className="inline-flex items-center rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-xs font-semibold text-slate-700 hover:bg-slate-50"
                    >
                      {tr("With Details")}
                    </Link>
                  </>
                )}
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}
