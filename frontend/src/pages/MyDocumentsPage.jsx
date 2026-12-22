import { useCallback, useEffect, useState } from "react";
import {
  AlertTriangle,
  CheckCircle2,
  Clock,
  Download,
  Eye,
  FileText,
  FileUp,
  Loader2,
  Plus,
  RefreshCw,
  Search,
  Trash2,
  XCircle,
} from "lucide-react";
import { Link } from "react-router-dom";
import AlertBanner from "../components/AlertBanner";
import ConfirmDialog from "../components/ConfirmDialog";
import DocumentPreviewModal from "../components/DocumentPreviewModal";
import DocumentStatusBadge from "../components/DocumentStatusBadge";
import PortalShell from "../components/PortalShell";
import {
  DOCUMENT_CATEGORIES,
  DOCUMENT_STATUS_OPTIONS,
  formatDocumentCategory,
  formatFileSize,
} from "../data/documentOptions";
import { extractApiErrorMessage } from "../services/api";
import { documentService } from "../services/documentService";
import { useLanguage } from "../context/LanguageContext";

export default function MyDocumentsPage() {
  const { tr } = useLanguage();
  const [documents, setDocuments] = useState([]);
  const [summary, setSummary] = useState({
    total: 0,
    uploaded: 0,
    pending: 0,
    verified: 0,
    rejected: 0,
    expired: 0,
  });

  const [search, setSearch] = useState("");
  const [categoryFilter, setCategoryFilter] = useState("");
  const [statusFilter, setStatusFilter] = useState("");

  const [isLoading, setIsLoading] = useState(true);
  const [errorMsg, setErrorMsg] = useState("");
  const [successMsg, setSuccessMsg] = useState("");
  const [pendingDelete, setPendingDelete] = useState(null);
  const [isDeleting, setIsDeleting] = useState(false);
  const [previewDoc, setPreviewDoc] = useState(null);
  const [previewUrl, setPreviewUrl] = useState("");
  const [previewMime, setPreviewMime] = useState("");
  const [isPreviewLoading, setIsPreviewLoading] = useState(false);

  const loadDocuments = useCallback(async () => {
    setIsLoading(true);
    setErrorMsg("");
    try {
      const params = {};
      if (categoryFilter) params.document_type = categoryFilter;
      if (statusFilter) params.status = statusFilter;
      if (search.trim()) params.search = search.trim();

      const data = await documentService.listMyDocuments(params);
      setDocuments(data.items || []);
      if (data.summary) setSummary(data.summary);
    } catch (error) {
      setErrorMsg(extractApiErrorMessage(error, tr("Unable to load your documents.")));
    } finally {
      setIsLoading(false);
    }
  }, [categoryFilter, statusFilter, search]);

  useEffect(() => {
    loadDocuments();
  }, [loadDocuments]);

  useEffect(() => {
    return () => {
      if (previewUrl && typeof URL.revokeObjectURL === "function") {
        URL.revokeObjectURL(previewUrl);
      }
    };
  }, [previewUrl]);

  function closePreview() {
    setPreviewDoc(null);
    setPreviewMime("");
    setIsPreviewLoading(false);
    setPreviewUrl("");
  }

  async function handlePreview(doc) {
    setPreviewDoc(doc);
    setPreviewMime(doc.mime_type || "");
    setPreviewUrl("");
    setIsPreviewLoading(true);
    setErrorMsg("");
    try {
      const blob = await documentService.downloadMyDocumentBlob(doc.id, true);
      if (blob && typeof URL.createObjectURL === "function") {
        setPreviewMime(doc.mime_type || blob.type || "");
        setPreviewUrl(URL.createObjectURL(blob));
      }
    } catch (error) {
      setErrorMsg(extractApiErrorMessage(error, tr("Unable to load document preview.")));
      setPreviewDoc(null);
    } finally {
      setIsPreviewLoading(false);
    }
  }

  async function handleDownload(doc) {
    try {
      const blob = await documentService.downloadMyDocumentBlob(doc.id, false);
      const url = URL.createObjectURL(blob);
      const anchor = document.createElement("a");
      anchor.href = url;
      anchor.download = doc.original_filename || `${doc.document_title}.pdf`;
      document.body.appendChild(anchor);
      anchor.click();
      anchor.remove();
      URL.revokeObjectURL(url);
    } catch (error) {
      setErrorMsg(extractApiErrorMessage(error, tr("Unable to download document.")));
    }
  }

  async function confirmDelete() {
    if (!pendingDelete) return;
    setIsDeleting(true);
    setErrorMsg("");
    try {
      await documentService.deleteMyDocument(pendingDelete.id);
      setPendingDelete(null);
      setSuccessMsg(`Deleted '${pendingDelete.document_title}' successfully.`);
      await loadDocuments();
    } catch (error) {
      setErrorMsg(extractApiErrorMessage(error, tr("Unable to delete document.")));
    } finally {
      setIsDeleting(false);
    }
  }

  const statCards = [
    { label: "Total", value: summary.total, icon: FileText, color: "text-gov-navy" },
    { label: "Verified", value: summary.verified, icon: CheckCircle2, color: "text-gov-teal" },
    { label: "Pending", value: summary.pending, icon: Clock, color: "text-amber-600" },
    { label: "Rejected", value: summary.rejected, icon: XCircle, color: "text-red-600" },
    { label: "Expired", value: summary.expired, icon: AlertTriangle, color: "text-orange-600" },
  ];

  return (
    <PortalShell>
      <div className="mx-auto max-w-6xl space-y-6">
        {/* Header Banner */}
        <section className="rounded-2xl bg-gradient-to-r from-gov-navy via-gov-blue to-gov-slate p-6 text-white shadow-md">
          <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
            <div>
              <span className="inline-flex items-center gap-1.5 rounded-full bg-gov-teal/20 px-3 py-1 text-xs font-semibold text-teal-200 ring-1 ring-teal-300/30">
                <FileText className="h-3.5 w-3.5" aria-hidden="true" /> {tr("Citizen Document Vault")} </span>
              <h1 className="mt-2.5 text-2xl font-bold tracking-tight">{tr("My Documents")}</h1>
              <p className="mt-1 text-sm text-slate-200"> {tr("Upload, manage, and track verification status for your supporting government scheme documents.")} </p>
            </div>

            <Link
              to="/documents/upload"
              className="inline-flex shrink-0 items-center gap-2 self-start rounded-lg bg-gov-teal px-4 py-2.5 text-sm font-semibold text-white shadow-sm hover:bg-gov-tealDark sm:self-center"
            >
              <Plus className="h-4 w-4" aria-hidden="true" /> {tr("Upload Document")} </Link>
          </div>
        </section>

        {/* Summary Counters */}
        <section className="grid grid-cols-2 gap-3 sm:grid-cols-5">
          {statCards.map((card) => {
            const Icon = card.icon;
            return (
              <div
                key={card.label}
                className="rounded-xl bg-white p-4 shadow-sm ring-1 ring-slate-200"
              >
                <div className="flex items-center justify-between">
                  <span className="text-xs font-medium text-slate-500">{tr(card.label)}</span>
                  <Icon className={`h-4 w-4 ${card.color}`} aria-hidden="true" />
                </div>
                <p className="mt-2 text-2xl font-bold text-gov-navy">{card.value}</p>
              </div>
            );
          })}
        </section>

        <AlertBanner variant="success" message={successMsg} onDismiss={() => setSuccessMsg("")} />
        <AlertBanner variant="error" message={errorMsg} onDismiss={() => setErrorMsg("")} />

        {/* Search & Filter Controls */}
        <section className="rounded-xl bg-white p-4 shadow-sm ring-1 ring-slate-200">
          <div className="grid gap-3 sm:grid-cols-3">
            <div className="relative">
              <Search
                className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400"
                aria-hidden="true"
              />
              <input
                type="search"
                value={search}
                onChange={(e) => setSearch(e.target.value)}
                placeholder={tr("Search title or authority...")}
                aria-label={tr("Search documents")}
                className="w-full rounded-lg border border-slate-300 bg-white py-2 pl-9 pr-3 text-sm"
              />
            </div>

            <select
              value={categoryFilter}
              onChange={(e) => setCategoryFilter(e.target.value)}
              aria-label={tr("Filter by document category")}
              className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm"
            >
              <option value="">{tr("All Categories")}</option>
              {DOCUMENT_CATEGORIES.map((cat) => (
                <option key={cat.value} value={cat.value}>
                  {tr(cat.label)}
                </option>
              ))}
            </select>

            <select
              value={statusFilter}
              onChange={(e) => setStatusFilter(e.target.value)}
              aria-label={tr("Filter by verification status")}
              className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm"
            >
              <option value="">{tr("All Statuses")}</option>
              {DOCUMENT_STATUS_OPTIONS.map((st) => (
                <option key={st.value} value={st.value}>
                  {tr(st.label)}
                </option>
              ))}
            </select>
          </div>
        </section>

        {/* Document Cards */}
        {isLoading ? (
          <div className="flex flex-col items-center justify-center rounded-xl bg-white p-12 shadow-sm ring-1 ring-slate-200">
            <Loader2 className="h-7 w-7 animate-spin text-gov-teal" aria-hidden="true" />
            <p className="mt-3 text-sm text-slate-600">{tr("Loading your documents...")}</p>
          </div>
        ) : documents.length === 0 ? (
          <section className="rounded-2xl border border-dashed border-slate-300 bg-white p-10 text-center">
            <FileUp className="mx-auto h-9 w-9 text-gov-teal" aria-hidden="true" />
            <h2 className="mt-3 text-lg font-bold text-gov-navy">{tr("No Documents Found")}</h2>
            <p className="mt-1 text-sm text-slate-600"> {tr("Upload your first supporting document (PDF, JPG, or PNG) to build your verified document readiness.")} </p>
            <Link
              to="/documents/upload"
              className="mt-4 inline-flex items-center gap-2 rounded-lg bg-gov-navy px-4 py-2 text-xs font-semibold text-white hover:bg-gov-blue"
            >
              <Plus className="h-4 w-4" aria-hidden="true" /> {tr("Upload Document")} </Link>
          </section>
        ) : (
          <div className="grid gap-4 md:grid-cols-2">
            {documents.map((doc) => (
              <article
                key={doc.id}
                className="flex flex-col justify-between rounded-xl bg-white p-5 shadow-sm ring-1 ring-slate-200"
              >
                <div className="space-y-3">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <span className="rounded-full bg-gov-navy/10 px-2.5 py-0.5 text-xs font-semibold text-gov-navy">
                      {tr(formatDocumentCategory(doc.document_type))}
                    </span>
                    <DocumentStatusBadge status={doc.status} />
                  </div>

                  <div>
                    <h2 className="text-base font-bold text-gov-navy">{doc.document_title}</h2>
                    <p className="mt-0.5 text-xs text-slate-500">
                      {doc.original_filename} • {formatFileSize(doc.file_size)}
                    </p>
                  </div>

                  <div className="space-y-1 text-xs text-slate-600">
                    {doc.issuing_authority && (
                      <p>
                        <strong>{tr("Issued by:")}</strong> {doc.issuing_authority}
                      </p>
                    )}
                    <p>
                      <strong>{tr("Uploaded:")}</strong> {new Date(doc.uploaded_at).toLocaleDateString()}
                      {doc.document_type !== "aadhaar_card" && doc.expiry_date
                        ? ` • ${tr("Expires:")} ${doc.expiry_date}`
                        : ""}
                    </p>
                  </div>

                  {doc.latest_rejection_reason && (
                    <div className="rounded-lg border border-red-200 bg-red-50 px-3 py-2 text-xs text-red-800">
                      <strong>{tr("Review Note:")}</strong> {doc.latest_rejection_reason}
                    </div>
                  )}
                </div>

                <div className="mt-4 flex flex-wrap items-center justify-between gap-2 border-t border-slate-100 pt-3">
                  <div className="flex flex-wrap items-center gap-2">
                    <button
                      type="button"
                      onClick={() => handlePreview(doc)}
                      aria-label={`${tr("Preview")} ${doc.document_title}`}
                      className="inline-flex items-center gap-1 rounded-lg bg-gov-teal px-3 py-1.5 text-xs font-semibold text-white hover:bg-gov-tealDark"
                    >
                      <Eye className="h-3.5 w-3.5" aria-hidden="true" /> {tr("Preview")}
                    </button>
                    <Link
                      to={`/documents/${doc.id}`}
                      className="inline-flex items-center gap-1 rounded-lg bg-gov-navy px-3 py-1.5 text-xs font-semibold text-white hover:bg-gov-blue"
                    >
                      <FileText className="h-3.5 w-3.5" aria-hidden="true" /> {tr("Details")} </Link>
                    <Link
                      to={`/documents/${doc.id}/replace`}
                      className="inline-flex items-center gap-1 rounded-lg border border-slate-300 px-2.5 py-1.5 text-xs font-medium text-gov-navy hover:bg-slate-50"
                    >
                      <RefreshCw className="h-3.5 w-3.5" aria-hidden="true" /> {tr("Replace")} </Link>
                  </div>

                  <div className="flex items-center gap-2">
                    <button
                      type="button"
                      onClick={() => handleDownload(doc)}
                      className="inline-flex items-center gap-1 rounded-lg border border-slate-300 px-2.5 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-50"
                      aria-label={`Download ${doc.document_title}`}
                    >
                      <Download className="h-3.5 w-3.5" aria-hidden="true" />
                    </button>
                    <button
                      type="button"
                      onClick={() => setPendingDelete(doc)}
                      className="inline-flex items-center gap-1 rounded-lg border border-red-200 px-2.5 py-1.5 text-xs font-medium text-red-700 hover:bg-red-50"
                      aria-label={`Delete ${doc.document_title}`}
                    >
                      <Trash2 className="h-3.5 w-3.5" aria-hidden="true" />
                    </button>
                  </div>
                </div>
              </article>
            ))}
          </div>
        )}

        <DocumentPreviewModal
          doc={previewDoc}
          previewUrl={previewUrl}
          previewMime={previewMime}
          isLoading={isPreviewLoading}
          onDownload={handleDownload}
          onClose={closePreview}
        />

        <ConfirmDialog
          open={Boolean(pendingDelete)}
          title={tr("Delete Document")}
          message={`Are you sure you want to permanently delete "${pendingDelete?.document_title || ""}" from your private vault?`}
          confirmLabel={tr("Delete Document")}
          isBusy={isDeleting}
          onConfirm={confirmDelete}
          onCancel={() => setPendingDelete(null)}
        />
      </div>
    </PortalShell>
  );
}
