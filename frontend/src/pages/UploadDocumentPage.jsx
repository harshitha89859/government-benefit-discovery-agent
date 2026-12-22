import { useEffect, useState } from "react";
import { ArrowLeft, FileUp, Loader2, ShieldCheck } from "lucide-react";
import { useNavigate, useParams, useSearchParams } from "react-router-dom";
import AlertBanner from "../components/AlertBanner";
import DocumentPreviewFrame from "../components/DocumentPreviewFrame";
import PortalShell from "../components/PortalShell";
import { DOCUMENT_CATEGORIES } from "../data/documentOptions";
import { extractApiErrorMessage } from "../services/api";
import { documentService } from "../services/documentService";
import { useLanguage } from "../context/LanguageContext";

const ALLOWED_EXTENSIONS = new Set(["pdf", "jpg", "jpeg", "png"]);
const MAX_SIZE_BYTES = 5 * 1024 * 1024;

export default function UploadDocumentPage() {
  const { tr } = useLanguage();
  const { documentId } = useParams();
  const [searchParams] = useSearchParams();
  const navigate = useNavigate();

  const isReplaceMode = Boolean(documentId);
  const prefillType = searchParams.get("type") || "aadhaar_card";
  const prefillTitle = searchParams.get("title") || "";
  const returnSchemeId = searchParams.get("schemeId") || "";
  const rawReturnTo = searchParams.get("returnTo") || "";
  const safeReturnTo =
    rawReturnTo.startsWith("/") && !rawReturnTo.startsWith("//")
      ? rawReturnTo
      : returnSchemeId
        ? `/schemes/${returnSchemeId}/documents`
        : "/documents";

  const [form, setForm] = useState({
    document_type: prefillType,
    document_title: prefillTitle,
    issuing_authority: "",
    issue_date: "",
    expiry_date: "",
    description: "",
  });
  const [selectedFile, setSelectedFile] = useState(null);
  const [selectedPreviewUrl, setSelectedPreviewUrl] = useState("");
  const [errors, setErrors] = useState({});
  const [apiError, setApiError] = useState("");
  const [successMsg, setSuccessMsg] = useState("");
  const [uploadProgress, setUploadProgress] = useState(0);
  const [isLoadingExisting, setIsLoadingExisting] = useState(isReplaceMode);
  const [isSubmitting, setIsSubmitting] = useState(false);

  useEffect(() => {
    if (!isReplaceMode) return;
    let active = true;
    async function loadExisting() {
      setIsLoadingExisting(true);
      try {
        const doc = await documentService.getMyDocument(documentId);
        if (!active) return;
        setForm({
          document_type: doc.document_type || "other",
          document_title: doc.document_title || "",
          issuing_authority: doc.issuing_authority || "",
          issue_date: doc.issue_date || "",
          expiry_date: doc.expiry_date || "",
          description: doc.description || "",
        });
      } catch (error) {
        if (active) {
          setApiError(extractApiErrorMessage(error, tr("Unable to load document details.")));
        }
      } finally {
        if (active) setIsLoadingExisting(false);
      }
    }
    loadExisting();
    return () => {
      active = false;
    };
  }, [documentId, isReplaceMode]);

  function handleChange(event) {
    const { name, value } = event.target;
    setForm((prev) => ({
      ...prev,
      [name]: value,
      ...(name === "document_type" && value === "aadhaar_card"
        ? { issue_date: "", expiry_date: "" }
        : {}),
    }));
    if (name === "document_type" && value === "aadhaar_card") {
      setErrors((prev) => ({ ...prev, issue_date: "", expiry_date: "" }));
    } else if (errors[name]) {
      setErrors((prev) => ({ ...prev, [name]: "" }));
    }
    if (apiError) setApiError("");
  }

  useEffect(() => {
    if (!selectedFile || typeof URL.createObjectURL !== "function") {
      setSelectedPreviewUrl("");
      return;
    }
    const url = URL.createObjectURL(selectedFile);
    setSelectedPreviewUrl(url);
    return () => {
      if (typeof URL.revokeObjectURL === "function") {
        URL.revokeObjectURL(url);
      }
    };
  }, [selectedFile]);

  function handleFileChange(event) {
    const file = event.target.files?.[0] || null;
    setSelectedFile(file);
    if (errors.file) setErrors((prev) => ({ ...prev, file: "" }));
    if (apiError) setApiError("");
  }

  function validateForm() {
    const nextErrors = {};
    if (!form.document_title.trim() || form.document_title.trim().length < 2) {
      nextErrors.document_title = tr("Document title must be at least 2 characters.");
    }
    if (!isReplaceMode && !selectedFile) {
      nextErrors.file = tr("Please choose a PDF, JPG, JPEG, or PNG file to upload.");
    }
    if (selectedFile) {
      const ext = (selectedFile.name.split(".").pop() || "").toLowerCase();
      if (!ALLOWED_EXTENSIONS.has(ext)) {
        nextErrors.file = tr("Unsupported file format. Only PDF, JPG, JPEG, and PNG are allowed.");
      } else if (selectedFile.size > MAX_SIZE_BYTES) {
        nextErrors.file = tr("File exceeds the 5 MB size limit.");
      }
    }
    if (form.document_type !== "aadhaar_card" && form.issue_date) {
      const todayStr = new Date().toISOString().split("T")[0];
      if (form.issue_date > todayStr) {
        nextErrors.issue_date = tr("Issue date cannot be in the future.");
      }
      if (form.expiry_date && form.expiry_date < form.issue_date) {
        nextErrors.expiry_date = tr("Expiry date cannot be earlier than issue date.");
      }
    }

    setErrors(nextErrors);
    return Object.keys(nextErrors).length === 0;
  }

  async function handleSubmit(event) {
    event.preventDefault();
    setApiError("");
    setSuccessMsg("");
    setUploadProgress(0);

    if (!validateForm()) return;

    setIsSubmitting(true);
    try {
      const progressCb = (progressEvent) => {
        if (progressEvent.total) {
          setUploadProgress(Math.round((progressEvent.loaded / progressEvent.total) * 100));
        }
      };

      const isAadhaar = form.document_type === "aadhaar_card";
      if (isReplaceMode && !selectedFile) {
        await documentService.updateMyDocument(
          documentId,
          {
            document_type: form.document_type,
            document_title: form.document_title.trim(),
            issuing_authority: form.issuing_authority.trim() || null,
            issue_date: isAadhaar ? null : form.issue_date || null,
            expiry_date: isAadhaar ? null : form.expiry_date || null,
            description: form.description.trim() || null,
          },
          false
        );
        setSuccessMsg(tr("Document metadata updated."));
      } else {
        const fd = new FormData();
        fd.append("document_type", form.document_type);
        fd.append("document_title", form.document_title.trim());
        if (form.issuing_authority.trim()) fd.append("issuing_authority", form.issuing_authority.trim());
        if (!isAadhaar && form.issue_date) fd.append("issue_date", form.issue_date);
        if (!isAadhaar && form.expiry_date) fd.append("expiry_date", form.expiry_date);
        if (form.description.trim()) fd.append("description", form.description.trim());
        if (selectedFile) fd.append("file", selectedFile);

        if (isReplaceMode) {
          await documentService.updateMyDocument(documentId, fd, true, progressCb);
          setSuccessMsg(tr("Replacement document uploaded for verification."));
        } else {
          await documentService.uploadDocument(fd, progressCb);
          setSuccessMsg(tr("Document uploaded privately and queued for verification."));
        }
      }

      setTimeout(() => {
        navigate(safeReturnTo, {
          replace: true,
        });
      }, 600);
    } catch (error) {
      setApiError(extractApiErrorMessage(error, tr("Unable to save document.")));
    } finally {
      setIsSubmitting(false);
    }
  }

  return (
    <PortalShell>
      <div className="mx-auto max-w-3xl space-y-6">
        <button
          type="button"
          onClick={() => navigate(safeReturnTo)}
          className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-xs font-semibold text-slate-700 hover:bg-slate-50"
        >
          <ArrowLeft className="h-3.5 w-3.5" aria-hidden="true" /> {tr("Back")} </button>

        <section className="rounded-2xl bg-white p-6 shadow-sm ring-1 ring-slate-200 sm:p-8">
          <div className="mb-6 border-b border-slate-100 pb-4">
            <span className="inline-flex items-center gap-1.5 rounded-full bg-teal-50 px-3 py-1 text-xs font-semibold text-gov-tealDark">
              <ShieldCheck className="h-3.5 w-3.5" aria-hidden="true" /> {tr("Private Encrypted-Path Document Vault")} </span>
            <h1 className="mt-2.5 text-2xl font-bold text-gov-navy">
              {tr(isReplaceMode ? "Update or Replace Document" : "Upload Supporting Document")}
            </h1>
            <p className="mt-1 text-xs text-slate-500"> {tr("Accepted formats: PDF, JPG, JPEG, PNG (Max 5 MB). Uploaded files remain pending until verified by an authorized administrator.")} </p>
          </div>

          {isLoadingExisting ? (
            <div className="flex justify-center py-10">
              <Loader2 className="h-6 w-6 animate-spin text-gov-teal" aria-hidden="true" />
            </div>
          ) : (
            <form onSubmit={handleSubmit} noValidate className="space-y-4">
              <AlertBanner variant="success" message={successMsg} />
              <AlertBanner variant="error" message={apiError} onDismiss={() => setApiError("")} />

              <div className="grid gap-4 sm:grid-cols-2">
                <div>
                  <label
                    htmlFor="document_type"
                    className="mb-1 block text-sm font-medium text-slate-700"
                  > {tr("Document Category")} <span className="text-red-600">*</span>
                  </label>
                  <select
                    id="document_type"
                    name="document_type"
                    value={form.document_type}
                    onChange={handleChange}
                    className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm"
                  >
                    {DOCUMENT_CATEGORIES.map((cat) => (
                      <option key={cat.value} value={cat.value}>
                        {tr(cat.label)}
                      </option>
                    ))}
                  </select>
                </div>

                <div>
                  <label
                    htmlFor="document_title"
                    className="mb-1 block text-sm font-medium text-slate-700"
                  > {tr("Document Title")} <span className="text-red-600">*</span>
                  </label>
                  <input
                    id="document_title"
                    name="document_title"
                    type="text"
                    value={form.document_title}
                    onChange={handleChange}
                    placeholder={tr("e.g., Income Certificate 2026")}
                    className={`w-full rounded-lg border px-3 py-2 text-sm ${
                      errors.document_title ? "border-red-400" : "border-slate-300"
                    }`}
                  />
                  {errors.document_title && (
                    <p className="mt-1 text-xs text-red-600">{errors.document_title}</p>
                  )}
                </div>

                <div>
                  <label
                    htmlFor="issuing_authority"
                    className="mb-1 block text-sm font-medium text-slate-700"
                  > {tr("Issuing Authority (Optional)")} </label>
                  <input
                    id="issuing_authority"
                    name="issuing_authority"
                    type="text"
                    value={form.issuing_authority}
                    onChange={handleChange}
                    placeholder={tr("e.g., Tahsildar / MeeSeva / UIDAI")}
                    className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
                  />
                </div>

                <div>
                  <label htmlFor="doc-file" className="mb-1 block text-sm font-medium text-slate-700">
                    {tr(isReplaceMode ? "Replacement File (Optional)" : "Document File")}{" "}
                    {!isReplaceMode && <span className="text-red-600">*</span>}
                  </label>
                  <input
                    id="doc-file"
                    name="file"
                    type="file"
                    accept=".pdf,.jpg,.jpeg,.png"
                    onChange={handleFileChange}
                    className="w-full rounded-lg border border-slate-300 bg-slate-50 px-3 py-1.5 text-xs text-slate-700 file:mr-3 file:rounded-md file:border-0 file:bg-gov-navy file:px-3 file:py-1 file:text-xs file:font-semibold file:text-white"
                  />
                  {errors.file && <p className="mt-1 text-xs text-red-600">{errors.file}</p>}
                  {selectedFile && selectedPreviewUrl && (
                    <div className="mt-3 sm:col-span-2">
                      <p className="mb-1.5 text-xs font-medium text-slate-700">
                        {tr("Document Preview")} ({selectedFile.name})
                      </p>
                      <DocumentPreviewFrame
                        previewUrl={selectedPreviewUrl}
                        mimeType={selectedFile.type}
                        filename={selectedFile.name}
                        title={form.document_title || selectedFile.name}
                        heightClass="h-64"
                      />
                    </div>
                  )}
                </div>

                {form.document_type !== "aadhaar_card" && (
                  <>
                    <div>
                      <label htmlFor="issue_date" className="mb-1 block text-sm font-medium text-slate-700"> {tr("Issue Date (Optional)")} </label>
                      <input
                        id="issue_date"
                        name="issue_date"
                        type="date"
                        value={form.issue_date}
                        onChange={handleChange}
                        className={`w-full rounded-lg border px-3 py-2 text-sm ${
                          errors.issue_date ? "border-red-400" : "border-slate-300"
                        }`}
                      />
                      {errors.issue_date && (
                        <p className="mt-1 text-xs text-red-600">{errors.issue_date}</p>
                      )}
                    </div>

                    <div>
                      <label htmlFor="expiry_date" className="mb-1 block text-sm font-medium text-slate-700"> {tr("Expiry Date (If applicable)")} </label>
                      <input
                        id="expiry_date"
                        name="expiry_date"
                        type="date"
                        value={form.expiry_date}
                        onChange={handleChange}
                        className={`w-full rounded-lg border px-3 py-2 text-sm ${
                          errors.expiry_date ? "border-red-400" : "border-slate-300"
                        }`}
                      />
                      {errors.expiry_date && (
                        <p className="mt-1 text-xs text-red-600">{errors.expiry_date}</p>
                      )}
                    </div>
                  </>
                )}
              </div>

              <div>
                <label htmlFor="description" className="mb-1 block text-sm font-medium text-slate-700"> {tr("Description / Notes (Optional)")} </label>
                <textarea
                  id="description"
                  name="description"
                  rows={2}
                  value={form.description}
                  onChange={handleChange}
                  placeholder={tr("Optional reference details...")}
                  className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
                />
              </div>

              {isSubmitting && uploadProgress > 0 && (
                <div className="space-y-1">
                  <div className="flex justify-between text-xs text-slate-600">
                    <span>{tr("Uploading privately...")}</span>
                    <span>{uploadProgress}%</span>
                  </div>
                  <div className="h-2 w-full overflow-hidden rounded-full bg-slate-100">
                    <div
                      className="h-full bg-gov-teal transition-all"
                      style={{ width: `${uploadProgress}%` }}
                    />
                  </div>
                </div>
              )}

              <div className="pt-2">
                <button
                  type="submit"
                  disabled={isSubmitting}
                  className="inline-flex items-center gap-2 rounded-lg bg-gov-navy px-5 py-2.5 text-sm font-semibold text-white shadow-sm hover:bg-gov-blue disabled:opacity-60"
                >
                  {isSubmitting ? (
                    <>
                      <Loader2 className="h-4 w-4 animate-spin" aria-hidden="true" /> {tr("Saving...")} </>
                  ) : (
                    <>
                      <FileUp className="h-4 w-4" aria-hidden="true" />
                      {isReplaceMode ? "Save Changes" : tr("Upload Document")}
                    </>
                  )}
                </button>
              </div>
            </form>
          )}
        </section>
      </div>
    </PortalShell>
  );
}
