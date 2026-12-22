
import { useLanguage } from "../context/LanguageContext";const STATUS_STYLES = {
  DRAFT: {
    label: "Draft",
    classes: "bg-slate-100 text-slate-700 ring-1 ring-slate-200",
  },
  IN_PROGRESS: {
    label: "In Progress",
    classes: "bg-amber-50 text-amber-800 ring-1 ring-amber-200",
  },
  READY_FOR_REVIEW: {
    label: "Ready for Review",
    classes: "bg-sky-50 text-sky-700 ring-1 ring-sky-200",
  },
  CONFIRMED: {
    label: "Confirmed",
    classes: "bg-emerald-50 text-emerald-700 ring-1 ring-emerald-200",
  },
};

const SOURCE_STYLES = {
  citizen_profile: {
    label: "Citizen Profile",
    classes: "bg-indigo-50 text-indigo-700 ring-1 ring-indigo-200",
  },
  confirmed_ocr: {
    label: "Uploaded Document",
    classes: "bg-teal-50 text-gov-tealDark ring-1 ring-teal-200",
  },
  edited_from_profile: {
    label: "Edited (Profile)",
    classes: "bg-sky-50 text-sky-700 ring-1 ring-sky-200",
  },
  edited_from_ocr: {
    label: "Edited (Document)",
    classes: "bg-sky-50 text-sky-700 ring-1 ring-sky-200",
  },
  manual: {
    label: "Entered Manually",
    classes: "bg-slate-100 text-slate-700 ring-1 ring-slate-200",
  },
  empty: {
    label: "Needs Input",
    classes: "bg-amber-50 text-amber-800 ring-1 ring-amber-200",
  },
};

export function ApplicationStatusBadge({ status }) {
  const { tr } = useLanguage();
  const cfg = STATUS_STYLES[status] || STATUS_STYLES.DRAFT;
  return (
    <span className={`inline-flex items-center rounded-full px-2.5 py-0.5 text-xs font-semibold ${cfg.classes}`}>
      {tr(cfg.label)}
    </span>
  );
}

export function FieldSourcePill({ source }) {
  const { tr } = useLanguage();
  const cfg = SOURCE_STYLES[source] || SOURCE_STYLES.empty;
  return (
    <span className={`inline-flex items-center rounded-full px-2 py-0.5 text-[11px] font-semibold ${cfg.classes}`}>
      {tr(cfg.label)}
    </span>
  );
}
