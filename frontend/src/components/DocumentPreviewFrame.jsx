import { FileText, Loader2 } from "lucide-react";
import { useLanguage } from "../context/LanguageContext";

export function isImageDocument(mimeType = "", filename = "") {
  const mime = String(mimeType || "").toLowerCase();
  if (mime.startsWith("image/")) return true;
  return /\.(png|jpe?g|webp|gif)$/i.test(String(filename || ""));
}

export default function DocumentPreviewFrame({
  previewUrl = "",
  mimeType = "",
  filename = "",
  title = "",
  isLoading = false,
  heightClass = "h-80",
}) {
  const { tr } = useLanguage();
  const label = title || filename || tr("Document Preview");

  if (isLoading) {
    return (
      <div
        className={`flex ${heightClass} flex-col items-center justify-center rounded-lg border border-slate-200 bg-slate-50 text-xs text-slate-600`}
      >
        <Loader2 className="h-6 w-6 animate-spin text-gov-teal" aria-hidden="true" />
        <p className="mt-2">{tr("Loading document preview...")}</p>
      </div>
    );
  }

  if (!previewUrl) {
    return (
      <div
        className={`flex ${heightClass} flex-col items-center justify-center rounded-lg border border-dashed border-slate-300 bg-slate-50 text-xs text-slate-500`}
      >
        <FileText className="h-6 w-6 text-slate-400" aria-hidden="true" />
        <p className="mt-2">{tr("Preview is not available for this file.")}</p>
      </div>
    );
  }

  const isImage = isImageDocument(mimeType, filename);

  return (
    <div className="overflow-hidden rounded-lg border border-slate-200 bg-slate-50">
      {isImage ? (
        <div className={`flex ${heightClass} items-center justify-center p-2`}>
          <img src={previewUrl} alt={label} className="max-h-full max-w-full object-contain" />
        </div>
      ) : (
        <iframe title={label} src={previewUrl} className={`w-full ${heightClass} bg-white`} />
      )}
    </div>
  );
}
