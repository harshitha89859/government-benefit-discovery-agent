import { AlertCircle, CheckCircle2, Info, X } from "lucide-react";

const VARIANT_STYLES = {
  error: {
    container: "border-red-200 bg-red-50 text-red-900",
    icon: AlertCircle,
    iconColor: "text-red-600",
  },
  success: {
    container: "border-teal-200 bg-teal-50 text-teal-950",
    icon: CheckCircle2,
    iconColor: "text-gov-teal",
  },
  info: {
    container: "border-blue-200 bg-blue-50 text-gov-navy",
    icon: Info,
    iconColor: "text-gov-slate",
  },
};

export default function AlertBanner({ variant = "info", message, onDismiss }) {
  if (!message) return null;

  const config = VARIANT_STYLES[variant] || VARIANT_STYLES.info;
  const Icon = config.icon;

  return (
    <div
      role="alert"
      className={`flex items-start gap-3 rounded-lg border px-4 py-3 text-sm ${config.container}`}
    >
      <Icon className={`mt-0.5 h-4 w-4 shrink-0 ${config.iconColor}`} aria-hidden="true" />
      <p className="flex-1 leading-relaxed">{message}</p>
      {onDismiss && (
        <button
          type="button"
          onClick={onDismiss}
          className="rounded p-0.5 opacity-70 hover:opacity-100"
          aria-label="Dismiss notification"
        >
          <X className="h-4 w-4" />
        </button>
      )}
    </div>
  );
}
