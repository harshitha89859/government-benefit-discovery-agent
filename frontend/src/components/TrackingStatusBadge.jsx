import {
  AlertTriangle,
  BadgeCheck,
  CheckCircle2,
  Clock,
  FileSearch,
  PauseCircle,
  Send,
  ShieldCheck,
  User,
  XCircle,
} from "lucide-react";
import { useLanguage } from "../context/LanguageContext";

export const TRACKING_STATUS_OPTIONS = [
  { value: "SUBMITTED", label: "Submitted" },
  { value: "UNDER_REVIEW", label: "Under Review" },
  { value: "DOCUMENT_VERIFICATION", label: "Document Verification" },
  { value: "ADDITIONAL_INFORMATION_REQUIRED", label: "Additional Information Required" },
  { value: "APPROVED", label: "Approved" },
  { value: "REJECTED", label: "Rejected" },
  { value: "ON_HOLD", label: "On Hold" },
  { value: "COMPLETED", label: "Completed" },
];

export const TRACKING_FILTER_OPTIONS = [
  { value: "ALL", label: "All Applications" },
  { value: "ACTIVE", label: "Active Applications" },
  { value: "UNDER_REVIEW", label: "Under Review" },
  { value: "ADDITIONAL_INFORMATION_REQUIRED", label: "Additional Information Required" },
  { value: "APPROVED", label: "Approved" },
  { value: "REJECTED", label: "Rejected" },
  { value: "COMPLETED", label: "Completed" },
];

const STATUS_STYLE_MAP = {
  SUBMITTED: {
    label: "Submitted",
    classes: "bg-sky-50 text-sky-800 ring-1 ring-sky-200",
    icon: Send,
  },
  UNDER_REVIEW: {
    label: "Under Review",
    classes: "bg-indigo-50 text-indigo-800 ring-1 ring-indigo-200",
    icon: Clock,
  },
  DOCUMENT_VERIFICATION: {
    label: "Document Verification",
    classes: "bg-blue-50 text-blue-800 ring-1 ring-blue-200",
    icon: FileSearch,
  },
  ADDITIONAL_INFORMATION_REQUIRED: {
    label: "Additional Info Required",
    classes: "bg-amber-50 text-amber-800 ring-1 ring-amber-300",
    icon: AlertTriangle,
  },
  APPROVED: {
    label: "Approved",
    classes: "bg-teal-50 text-gov-tealDark ring-1 ring-teal-200",
    icon: CheckCircle2,
  },
  REJECTED: {
    label: "Rejected",
    classes: "bg-red-50 text-red-700 ring-1 ring-red-200",
    icon: XCircle,
  },
  ON_HOLD: {
    label: "On Hold",
    classes: "bg-orange-50 text-orange-800 ring-1 ring-orange-200",
    icon: PauseCircle,
  },
  COMPLETED: {
    label: "Completed",
    classes: "bg-emerald-50 text-emerald-800 ring-1 ring-emerald-200",
    icon: BadgeCheck,
  },
};

const VERIFICATION_MAP = {
  OFFICIAL_VERIFIED: {
    label: "Official Portal Verified",
    classes: "bg-emerald-50 text-emerald-800 ring-1 ring-emerald-200",
    icon: ShieldCheck,
  },
  ADMIN_VERIFIED: {
    label: "Administrator Verified",
    classes: "bg-teal-50 text-gov-tealDark ring-1 ring-teal-200",
    icon: ShieldCheck,
  },
  CITIZEN_REPORTED: {
    label: "Citizen Reported (Unverified)",
    classes: "bg-slate-100 text-slate-700 ring-1 ring-slate-300",
    icon: User,
  },
};

export function TrackingStatusBadge({ status }) {
  const { tr } = useLanguage();
  const cfg = STATUS_STYLE_MAP[status] || {
    label: status || "Unknown",
    classes: "bg-slate-100 text-slate-700 ring-1 ring-slate-200",
    icon: Clock,
  };
  const Icon = cfg.icon;
  return (
    <span className={`inline-flex items-center gap-1 rounded-full px-2.5 py-0.5 text-xs font-semibold ${cfg.classes}`}>
      <Icon className="h-3.5 w-3.5" aria-hidden="true" />
      {tr(cfg.label)}
    </span>
  );
}

export function VerificationSourceBadge({ verificationStatus }) {
  const { tr } = useLanguage();
  const cfg = VERIFICATION_MAP[verificationStatus] || VERIFICATION_MAP.CITIZEN_REPORTED;
  const Icon = cfg.icon;
  return (
    <span className={`inline-flex items-center gap-1 rounded-full px-2.5 py-0.5 text-[11px] font-semibold ${cfg.classes}`}>
      <Icon className="h-3 w-3" aria-hidden="true" />
      {tr(cfg.label)}
    </span>
  );
}
