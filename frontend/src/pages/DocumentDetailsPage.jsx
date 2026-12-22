import { useEffect, useState } from "react";
import {
  ArrowLeft,
  Calendar,
  Download,
  Eye,
  EyeOff,
  FileText,
  History,
  Loader2,
  RefreshCw,
} from "lucide-react";
import { Link, useNavigate, useParams } from "react-router-dom";
import AlertBanner from "../components/AlertBanner";
import DocumentPreviewFrame from "../components/DocumentPreviewFrame";
import DocumentStatusBadge from "../components/DocumentStatusBadge";
import PortalShell from "../components/PortalShell";
import { formatDocumentCategory, formatFileSize } from "../data/documentOptions";
import { extractApiErrorMessage } from "../services/api";
import { documentService } from "../services/documentService";
import { useLanguage } from "../context/LanguageContext";

export default function DocumentDetailsPage() {
  const { tr } = useLanguage();
  const { documentId } = useParams();
  const navigate = useNavigate();

  const [doc, setDoc] = useState(null);
  const [isLoading, setIsLoading] = useState(true);
  const [errorMsg, setErrorMsg] = useState("");
  const [previewUrl, setPreviewUrl] = useState("");
  const [previewMime, setPreviewMime] = useState("");
  const [isPreviewLoading, setIsPreviewLoading] = useState(false);
  const [showPreview, setShowPreview] = useState(true);

  useEffect(() => {
    let active = true;
    async function loadDoc() {
      setIsLoading(true);
      setErrorMsg("");
      setPreviewUrl("");
      setPreviewMime("");
      try {
        const data = await documentService.getMyDocument(documentId);
        if (!active) return;
        setDoc(data);
        setPreviewMime(data.mime_type || "");
        setIsPreviewLoading(true);
        try {
          const blob = await documentService.downloadMyDocumentBlob(data.id, true);
          if (active && blob && typeof URL.createObjectURL === "function") {
            setPreviewMime(data.mime_type || blob.type || "");
            setPreviewUrl(URL.createObjectURL(blob));
          }
        } catch {
          // Leave preview fallback visible if file preview fails to stream
        } finally {
          if (active) setIsPreviewLoading(false);
        }
      } catch (error) {
        if (active) setErrorMsg(extractApiErrorMessage(error, tr("Unable to load document.")));
      } finally {
        if (active) setIsLoading(false);
      }
    }
    loadDoc();
    return () => {
      active = false;
    };
  }, [documentId]);

  useEffect(() => {
    return () => {
      if (previewUrl && typeof URL.revokeObjectURL === "function") {
        URL.revokeObjectURL(previewUrl);
      }
    };
  }, [previewUrl]);

  async function handleDownload() {
    if (!doc) return;
    try {
      const blob = await documentService.downloadMyDocumentBlob(doc.id, false);
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = doc.original_filename;
      document.body.appendChild(a);
      a.click();
      a.remove();
      URL.revokeObjectURL(url);
    } catch (error) {
      setErrorMsg(extractApiErrorMessage(error, tr("Unable to download file.")));
    }
  }

  return (
    <PortalShell>
      <div className="mx-auto max-w-4xl space-y-6">
        <button
          type="button"
          onClick={() => navigate("/documents")}
          className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-xs font-semibold text-slate-700 hover:bg-slate-50"
        >
          <ArrowLeft className="h-3.5 w-3.5" aria-hidden="true" /> {tr("Back to My Documents")} </button>

        <AlertBanner variant="error" message={errorMsg} onDismiss={() => setErrorMsg("")} />

        {isLoading ? (
          <div className="flex justify-center rounded-xl bg-white p-12 shadow-sm ring-1 ring-slate-200">
            <Loader2 className="h-7 w-7 animate-spin text-gov-teal" aria-hidden="true" />
          </div>
        ) : doc ? (
          <>
            <section className="rounded-2xl bg-white p-6 shadow-sm ring-1 ring-slate-200">
              <div className="flex flex-wrap items-start justify-between gap-4 border-b border-slate-100 pb-4">
                <div>
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="rounded-full bg-gov-navy/10 px-2.5 py-0.5 text-xs font-semibold text-gov-navy">
                      {formatDocumentCategory(doc.document_type)}
                    </span>
                    <DocumentStatusBadge status={doc.status} />
                  </div>
                  <h1 className="mt-2.5 text-2xl font-bold text-gov-navy">{doc.document_title}</h1>
                  <p className="mt-0.5 text-xs text-slate-500">
                    {doc.original_filename} • {doc.mime_type} • {formatFileSize(doc.file_size)}
                  </p>
                </div>

                <div className="flex flex-wrap items-center gap-2">
                  <button
                    type="button"
                    onClick={() => setShowPreview((prev) => !prev)}
                    className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 px-3.5 py-2 text-xs font-semibold text-gov-navy hover:bg-slate-50"
                  >
                    {showPreview ? (
                      <EyeOff className="h-3.5 w-3.5" aria-hidden="true" />
                    ) : (
                      <Eye className="h-3.5 w-3.5" aria-hidden="true" />
                    )}
                    {tr(showPreview ? "Hide Preview" : "Preview")}
                  </button>
                  <button
                    type="button"
                    onClick={handleDownload}
                    className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 px-3.5 py-2 text-xs font-semibold text-gov-navy hover:bg-slate-50"
                  >
                    <Download className="h-3.5 w-3.5" aria-hidden="true" /> {tr("Download File")} </button>
                  <Link
                    to={`/documents/${doc.id}/replace`}
                    className="inline-flex items-center gap-1.5 rounded-lg bg-gov-navy px-3.5 py-2 text-xs font-semibold text-white hover:bg-gov-blue"
                  >
                    <RefreshCw className="h-3.5 w-3.5" aria-hidden="true" /> {tr("Update / Replace")} </Link>
                </div>
              </div>

              {doc.latest_rejection_reason && (
                <div className="mt-4 rounded-xl border border-red-200 bg-red-50 p-4 text-sm text-red-800">
                  <p className="font-bold">{tr("Rejection / Replacement Reason")}</p>
                  <p className="mt-1">{doc.latest_rejection_reason}</p>
                </div>
              )}

              <dl className="mt-4 grid gap-4 text-sm sm:grid-cols-2">
                <div>
                  <dt className="text-xs font-medium text-slate-500">{tr("Issuing Authority")}</dt>
                  <dd className="mt-0.5 font-medium text-slate-900">
                    {doc.issuing_authority || tr("Not specified")}
                  </dd>
                </div>
                <div>
                  <dt className="text-xs font-medium text-slate-500">{tr("Upload Date")}</dt>
                  <dd className="mt-0.5 flex items-center gap-1 font-medium text-slate-900">
                    <Calendar className="h-3.5 w-3.5 text-gov-teal" aria-hidden="true" />
                    {new Date(doc.uploaded_at).toLocaleString()}
                  </dd>
                </div>
                {doc.document_type !== "aadhaar_card" && (
                  <>
                    <div>
                      <dt className="text-xs font-medium text-slate-500">{tr("Issue Date")}</dt>
                      <dd className="mt-0.5 font-medium text-slate-900">
                        {doc.issue_date || tr("Not provided")}
                      </dd>
                    </div>
                    <div>
                      <dt className="text-xs font-medium text-slate-500">{tr("Expiry Date")}</dt>
                      <dd className="mt-0.5 font-medium text-slate-900">
                        {doc.expiry_date || tr("No expiry specified")}
                      </dd>
                    </div>
                  </>
                )}
                {doc.description && (
                  <div className="sm:col-span-2">
                    <dt className="text-xs font-medium text-slate-500">{tr("Description")}</dt>
                    <dd className="mt-0.5 text-slate-700">{doc.description}</dd>
                  </div>
                )}
              </dl>
            </section>

            {/* Document Preview */}
            {showPreview && (
              <section className="rounded-xl bg-white p-6 shadow-sm ring-1 ring-slate-200">
                <h2 className="mb-3 flex items-center gap-2 text-base font-semibold text-gov-navy">
                  <Eye className="h-4 w-4 text-gov-teal" aria-hidden="true" /> {tr("Document Preview")}
                </h2>
                <DocumentPreviewFrame
                  previewUrl={previewUrl}
                  mimeType={previewMime || doc.mime_type}
                  filename={doc.original_filename}
                  title={doc.document_title}
                  isLoading={isPreviewLoading}
                  heightClass="h-96"
                />
              </section>
            )}

            {/* Verification Audit History */}
            <section className="rounded-xl bg-white p-6 shadow-sm ring-1 ring-slate-200">
              <h2 className="mb-4 flex items-center gap-2 text-base font-semibold text-gov-navy">
                <History className="h-4 w-4 text-gov-teal" aria-hidden="true" /> {tr("Verification History (")}{doc.verification_history?.length || 0})
              </h2>

              {doc.verification_history?.length > 0 ? (
                <ul className="space-y-3">
                  {doc.verification_history.map((item) => (
                    <li
                      key={item.id}
                      className="rounded-lg border border-slate-200 bg-slate-50 p-3.5 text-xs"
                    >
                      <div className="flex flex-wrap items-center justify-between gap-2">
                        <DocumentStatusBadge status={item.verification_status} />
                        <span className="text-slate-500">
                          {new Date(item.reviewed_at).toLocaleString()}
                        </span>
                      </div>
                      {item.rejection_reason && (
                        <p className="mt-2 text-red-700">
                          <strong>{tr("Reason:")}</strong> {item.rejection_reason}
                        </p>
                      )}
                      {item.reviewer_notes && (
                        <p className="mt-1 text-slate-700">
                          <strong>{tr("Reviewer Notes:")}</strong> {item.reviewer_notes}
                        </p>
                      )}
                    </li>
                  ))}
                </ul>
              ) : (
                <div className="flex items-center gap-2 text-xs text-slate-500">
                  <FileText className="h-4 w-4" aria-hidden="true" />
                  <span>{tr("No verification reviews recorded yet. Pending authorized reviewer action.")}</span>
                </div>
              )}
            </section>
          </>
        ) : null}
      </div>
    </PortalShell>
  );
}
