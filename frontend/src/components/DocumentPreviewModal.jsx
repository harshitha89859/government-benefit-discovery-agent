import { Download, X } from "lucide-react";
import { useLanguage } from "../context/LanguageContext";
import { formatFileSize } from "../data/documentOptions";
import DocumentPreviewFrame from "./DocumentPreviewFrame";
import DocumentStatusBadge from "./DocumentStatusBadge";

export default function DocumentPreviewModal({
  doc,
  previewUrl,
  previewMime,
  isLoading,
  onDownload,
  onClose,
}) {
  const { tr } = useLanguage();
  if (!doc) return null;

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/60 p-4"
      role="dialog"
      aria-modal="true"
      aria-labelledby="document-preview-modal-title"
    >
      <div className="flex max-h-[90vh] w-full max-w-3xl flex-col rounded-2xl bg-white p-5 shadow-xl ring-1 ring-slate-200">
        <div className="flex items-start justify-between gap-3 border-b border-slate-100 pb-3">
          <div className="min-w-0">
            <div className="flex flex-wrap items-center gap-2">
              <h3
                id="document-preview-modal-title"
                className="truncate text-base font-bold text-gov-navy"
              >
                {doc.document_title || tr("Document Preview")}
              </h3>
              {doc.status && <DocumentStatusBadge status={doc.status} />}
            </div>
            <p className="mt-0.5 truncate text-xs text-slate-500">
              {doc.original_filename}
              {doc.file_size ? ` • ${formatFileSize(doc.file_size)}` : ""}
            </p>
          </div>

          <button
            type="button"
            onClick={onClose}
            aria-label={tr("Close preview")}
            className="rounded-lg p-1.5 text-slate-500 hover:bg-slate-100 hover:text-slate-700"
          >
            <X className="h-4 w-4" aria-hidden="true" />
          </button>
        </div>

        <div className="my-4 overflow-y-auto">
          <DocumentPreviewFrame
            previewUrl={previewUrl}
            mimeType={previewMime || doc.mime_type}
            filename={doc.original_filename}
            title={doc.document_title}
            isLoading={isLoading}
            heightClass="h-[60vh]"
          />
        </div>

        <div className="flex flex-wrap items-center justify-end gap-2 border-t border-slate-100 pt-3">
          {onDownload && (
            <button
              type="button"
              onClick={() => onDownload(doc)}
              className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 px-3.5 py-2 text-xs font-semibold text-gov-navy hover:bg-slate-50"
            >
              <Download className="h-3.5 w-3.5" aria-hidden="true" />
              {tr("Download File")}
            </button>
          )}
          <button
            type="button"
            onClick={onClose}
            className="rounded-lg bg-gov-navy px-4 py-2 text-xs font-semibold text-white hover:bg-gov-blue"
          >
            {tr("Close")}
          </button>
        </div>
      </div>
    </div>
  );
}
