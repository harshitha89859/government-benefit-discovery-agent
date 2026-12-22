import {
  AlertCircle,
  AlertTriangle,
  CheckCircle2,
  Clock,
  FileUp,
  HelpCircle,
  XCircle,
} from "lucide-react";
import { useLanguage } from "../context/LanguageContext";

const STATUS_CONFIG = {
  not_uploaded: {
    label: "Not Uploaded",
    cls: "bg-slate-100 text-slate-700 ring-1 ring-slate-200",
    icon: HelpCircle,
  },
  uploaded: {
    label: "Uploaded",
    cls: "bg-blue-50 text-gov-slate ring-1 ring-blue-200",
    icon: FileUp,
  },
  pending_verification: {
    label: "Pending Verification",
    cls: "bg-amber-50 text-amber-800 ring-1 ring-amber-200",
    icon: Clock,
  },
  verified: {
    label: "Verified",
    cls: "bg-teal-50 text-gov-tealDark ring-1 ring-teal-200",
    icon: CheckCircle2,
  },
  rejected: {
    label: "Rejected",
    cls: "bg-red-50 text-red-700 ring-1 ring-red-200",
    icon: XCircle,
  },
  expired: {
    label: "Expired",
    cls: "bg-orange-50 text-orange-800 ring-1 ring-orange-200",
    icon: AlertTriangle,
  },
  needs_replacement: {
    label: "Needs Replacement",
    cls: "bg-rose-50 text-rose-800 ring-1 ring-rose-200",
    icon: AlertCircle,
  },
};

export default function DocumentStatusBadge({ status }) {
  const { tr } = useLanguage();
  const cfg = STATUS_CONFIG[status] || STATUS_CONFIG.not_uploaded;
  const Icon = cfg.icon;
  return (
    <span
      className={`inline-flex items-center gap-1 rounded-full px-2.5 py-0.5 text-xs font-semibold ${cfg.cls}`}
    >
      <Icon className="h-3.5 w-3.5" aria-hidden="true" />
      {tr(cfg.label)}
    </span>
  );
}
