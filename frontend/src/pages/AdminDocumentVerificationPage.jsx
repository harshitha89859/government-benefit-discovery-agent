import { useCallback, useEffect, useState } from "react";
import {
  CheckCircle2,
  Eye,
  FileCheck,
  Loader2,
  ShieldAlert,
  XCircle,
} from "lucide-react";
import AlertBanner from "../components/AlertBanner";
import DocumentStatusBadge from "../components/DocumentStatusBadge";
import PortalShell from "../components/PortalShell";
import { useAuth } from "../context/AuthContext";
import { formatDocumentCategory, formatFileSize } from "../data/documentOptions";
import { extractApiErrorMessage } from "../services/api";
import { documentService } from "../services/documentService";
import { useLanguage } from "../context/LanguageContext";

export default function AdminDocumentVerificationPage() {
  const { tr } = useLanguage();
  const { user } = useAuth();
  const isAdmin = user?.role === "admin";

  const [pendingDocs, setPendingDocs] = useState([]);
  const [selectedDoc, setSelectedDoc] = useState(null);
  const [previewUrl, setPreviewUrl] = useState("");
  const [previewMime, setPreviewMime] = useState("");

  const [reviewerNotes, setReviewerNotes] = useState("");
  const [rejectionReason, setRejectionReason] = useState("");
  const [needsReplacement, setNeedsReplacement] = useState(false);

  const [isLoading, setIsLoading] = useState(true);
  const [isActing, setIsActing] = useState(false);
  const [errorMsg, setErrorMsg] = useState("");
  const [successMsg, setSuccessMsg] = useState("");

  const loadPending = useCallback(async () => {
    if (!isAdmin) {
      setIsLoading(false);
      return;
    }
    setIsLoading(true);
    setErrorMsg("");
    try {
      const data = await documentService.listPendingDocuments();
      setPendingDocs(data || []);
    } catch (error) {
      setErrorMsg(extractApiErrorMessage(error, tr("Unable to load pending documents.")));
    } finally {
      setIsLoading(false);
    }
  }, [isAdmin]);

  useEffect(() => {
    loadPending();
  }, [loadPending]);

  useEffect(() => {
    return () => {
      if (previewUrl) URL.revokeObjectURL(previewUrl);
    };
  }, [previewUrl]);

  async function selectForReview(docId) {
    setErrorMsg("");
    setSuccessMsg("");
    if (previewUrl) {
      URL.revokeObjectURL(previewUrl);
      setPreviewUrl("");
    }
    try {
      const detail = await documentService.getAdminDocument(docId);
      setSelectedDoc(detail);
      setReviewerNotes("");
      setRejectionReason("");
      setNeedsReplacement(false);

      const blob = await documentService.previewAdminDocumentBlob(docId);
      setPreviewMime(detail.mime_type);
      setPreviewUrl(URL.createObjectURL(blob));
    } catch (error) {
      setErrorMsg(extractApiErrorMessage(error, tr("Unable to load document preview.")));
    }
  }

  async function handleApprove() {
    if (!selectedDoc) return;
    setIsActing(true);
    setErrorMsg("");
    try {
      await documentService.approveDocument(selectedDoc.id, reviewerNotes);
      setSuccessMsg(`Approved '${selectedDoc.document_title}'.`);
      setSelectedDoc(null);
      await loadPending();
    } catch (error) {
      setErrorMsg(extractApiErrorMessage(error, tr("Unable to approve document.")));
    } finally {
      setIsActing(false);
    }
  }

  async function handleReject() {
    if (!selectedDoc) return;
    if (rejectionReason.trim().length < 5) {
      setErrorMsg(tr("Please enter a rejection reason (at least 5 characters)."));
      return;
    }
    setIsActing(true);
    setErrorMsg("");
    try {
      await documentService.rejectDocument(selectedDoc.id, {
        rejection_reason: rejectionReason.trim(),
        reviewer_notes: reviewerNotes.trim(),
        needs_replacement: needsReplacement,
      });
      setSuccessMsg(`Rejected '${selectedDoc.document_title}'.`);
      setSelectedDoc(null);
      await loadPending();
    } catch (error) {
      setErrorMsg(extractApiErrorMessage(error, tr("Unable to reject document.")));
    } finally {
      setIsActing(false);
    }
  }

  if (!isAdmin) {
    return (
      <PortalShell>
        <div className="mx-auto max-w-xl rounded-2xl border border-red-200 bg-white p-8 text-center shadow-sm">
          <ShieldAlert className="mx-auto h-10 w-10 text-red-600" aria-hidden="true" />
          <h1 className="mt-3 text-xl font-bold text-gov-navy">{tr("Administrator Access Required")}</h1>
          <p className="mt-1.5 text-sm text-slate-600"> {tr("Only authorized administrator reviewers can access the document verification queue.")} </p>
        </div>
      </PortalShell>
    );
  }

  return (
    <PortalShell>
      <div className="mx-auto max-w-6xl space-y-6">
        <section className="rounded-2xl bg-gradient-to-r from-gov-navy via-gov-blue to-gov-slate p-6 text-white shadow-md">
          <span className="inline-flex items-center gap-1.5 rounded-full bg-gov-teal/20 px-3 py-1 text-xs font-semibold text-teal-200 ring-1 ring-teal-300/30">
            <FileCheck className="h-3.5 w-3.5" aria-hidden="true" /> {tr("Administrator Verification Queue")} </span>
          <h1 className="mt-2.5 text-2xl font-bold">{tr("Document Verification Dashboard")}</h1>
          <p className="mt-1 text-sm text-slate-200"> {tr("Review citizen-submitted documents privately, inspect metadata, and record verified or rejected decisions.")} </p>
        </section>

        <AlertBanner variant="success" message={successMsg} onDismiss={() => setSuccessMsg("")} />
        <AlertBanner variant="error" message={errorMsg} onDismiss={() => setErrorMsg("")} />

        <div className="grid gap-6 lg:grid-cols-12">
          {/* Pending Queue */}
          <section className="rounded-xl bg-white p-5 shadow-sm ring-1 ring-slate-200 lg:col-span-5">
            <h2 className="mb-3 text-base font-semibold text-gov-navy"> {tr("Pending Documents (")}{pendingDocs.length})
            </h2>

            {isLoading ? (
              <div className="flex justify-center py-8">
                <Loader2 className="h-6 w-6 animate-spin text-gov-teal" aria-hidden="true" />
              </div>
            ) : pendingDocs.length === 0 ? (
              <p className="text-sm text-slate-500">{tr("No documents currently pending review.")}</p>
            ) : (
              <ul className="space-y-2.5">
                {pendingDocs.map((item) => (
                  <li
                    key={item.id}
                    className={`rounded-lg border p-3.5 transition ${
                      selectedDoc?.id === item.id
                        ? "border-gov-teal bg-teal-50/40"
                        : "border-slate-200 hover:bg-slate-50"
                    }`}
                  >
                    <div className="flex items-start justify-between gap-2">
                      <div>
                        <p className="text-sm font-semibold text-gov-navy">
                          {item.document_title}
                        </p>
                        <p className="text-xs text-slate-600"> {tr("Citizen:")} {item.citizen_name} • {tr(formatDocumentCategory(item.document_type))}
                        </p>
                      </div>
                      <DocumentStatusBadge status={item.status} />
                    </div>
                    <button
                      type="button"
                      onClick={() => selectForReview(item.id)}
                      className="mt-2.5 inline-flex items-center gap-1 rounded-md bg-gov-navy px-3 py-1 text-xs font-semibold text-white hover:bg-gov-blue"
                    >
                      <Eye className="h-3.5 w-3.5" aria-hidden="true" /> {tr("Review Document")} </button>
                  </li>
                ))}
              </ul>
            )}
          </section>

          {/* Review & Private Preview Pane */}
          <section className="rounded-xl bg-white p-6 shadow-sm ring-1 ring-slate-200 lg:col-span-7">
            {!selectedDoc ? (
              <div className="flex h-full min-h-[260px] flex-col items-center justify-center text-center text-slate-500">
                <Eye className="h-8 w-8 text-slate-300" aria-hidden="true" />
                <p className="mt-2 text-sm">{tr("Select a pending document to preview and review.")}</p>
              </div>
            ) : (
              <div className="space-y-5">
                <div className="border-b border-slate-100 pb-3">
                  <h2 className="text-lg font-bold text-gov-navy">{selectedDoc.document_title}</h2>
                  <p className="text-xs text-slate-500">
                    {selectedDoc.original_filename} • {formatFileSize(selectedDoc.file_size)} •{" "}
                    {tr("Issuing Authority")}: {selectedDoc.issuing_authority || tr("N/A")}
                    {selectedDoc.document_type !== "aadhaar_card" &&
                      ` • ${tr("Expiry Date")}: ${selectedDoc.expiry_date || tr("None")}`}
                  </p>
                </div>

                {/* Private Preview */}
                {previewUrl && (
                  <div className="overflow-hidden rounded-lg border border-slate-200 bg-slate-50">
                    {previewMime.startsWith("image/") ? (
                      <img
                        src={previewUrl}
                        alt={selectedDoc.document_title}
                        className="max-h-72 w-full object-contain"
                      />
                    ) : (
                      <iframe
                        title={selectedDoc.document_title}
                        src={previewUrl}
                        className="h-72 w-full"
                      />
                    )}
                  </div>
                )}

                {/* Reviewer Controls */}
                <div className="space-y-3">
                  <div>
                    <label
                      htmlFor="reviewer_notes"
                      className="mb-1 block text-xs font-medium text-slate-700"
                    > {tr("Reviewer Notes (Optional)")} </label>
                    <input
                      id="reviewer_notes"
                      type="text"
                      value={reviewerNotes}
                      onChange={(e) => setReviewerNotes(e.target.value)}
                      placeholder={tr("Internal or audit review comment")}
                      className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
                    />
                  </div>

                  <div>
                    <label
                      htmlFor="rejection_reason"
                      className="mb-1 block text-xs font-medium text-slate-700"
                    > {tr("Rejection Reason (Required when rejecting)")} </label>
                    <textarea
                      id="rejection_reason"
                      rows={2}
                      value={rejectionReason}
                      onChange={(e) => setRejectionReason(e.target.value)}
                      placeholder={tr("e.g., Document scan is blurry or certificate is expired")}
                      className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
                    />
                  </div>

                  <label className="flex items-center gap-2 text-xs text-slate-700 cursor-pointer">
                    <input
                      type="checkbox"
                      checked={needsReplacement}
                      onChange={(e) => setNeedsReplacement(e.target.checked)}
                      className="h-4 w-4 rounded border-slate-300 text-gov-teal"
                    />
                    <span>{tr("Mark status as \"Needs Replacement\" instead of Rejected")}</span>
                  </label>

                  <div className="flex flex-wrap gap-3 pt-2">
                    <button
                      type="button"
                      onClick={handleApprove}
                      disabled={isActing}
                      className="inline-flex items-center gap-1.5 rounded-lg bg-gov-teal px-4 py-2 text-xs font-semibold text-white hover:bg-gov-tealDark disabled:opacity-60"
                    >
                      <CheckCircle2 className="h-4 w-4" aria-hidden="true" /> {tr("Approve Document")} </button>
                    <button
                      type="button"
                      onClick={handleReject}
                      disabled={isActing}
                      className="inline-flex items-center gap-1.5 rounded-lg bg-red-600 px-4 py-2 text-xs font-semibold text-white hover:bg-red-700 disabled:opacity-60"
                    >
                      <XCircle className="h-4 w-4" aria-hidden="true" /> {tr("Reject Document")} </button>
                  </div>
                </div>
              </div>
            )}
          </section>
        </div>
      </div>
    </PortalShell>
  );
}
