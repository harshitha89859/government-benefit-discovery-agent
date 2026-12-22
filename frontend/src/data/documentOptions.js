export const DOCUMENT_CATEGORIES = [
  { value: "aadhaar_card", label: "Aadhaar Card" },
  { value: "income_certificate", label: "Income Certificate" },
  { value: "caste_certificate", label: "Caste Certificate" },
  { value: "residence_certificate", label: "Residence / Domicile Certificate" },
  { value: "ration_card", label: "Ration Card" },
  { value: "bank_passbook", label: "Bank Passbook" },
  { value: "photograph", label: "Passport-size Photograph" },
  { value: "educational_certificate", label: "Educational Certificate / Marksheet" },
  { value: "disability_certificate", label: "Disability / SADAREM Certificate" },
  { value: "birth_certificate", label: "Birth Certificate" },
  { value: "land_ownership_document", label: "Land Ownership / Pattadar Passbook" },
  { value: "other", label: "Other Supporting Document" },
];

export const DOCUMENT_STATUS_OPTIONS = [
  { value: "pending_verification", label: "Pending Verification" },
  { value: "uploaded", label: "Uploaded" },
  { value: "verified", label: "Verified" },
  { value: "rejected", label: "Rejected" },
  { value: "expired", label: "Expired" },
  { value: "needs_replacement", label: "Needs Replacement" },
];

export function formatDocumentCategory(type) {
  const match = DOCUMENT_CATEGORIES.find((item) => item.value === type);
  return match ? match.label : type;
}

export function formatFileSize(bytes) {
  if (!bytes && bytes !== 0) return "—";
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(2)} MB`;
}
