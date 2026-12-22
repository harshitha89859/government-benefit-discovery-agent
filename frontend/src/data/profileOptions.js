export const GENDER_OPTIONS = [
  { value: "female", label: "Female" },
  { value: "male", label: "Male" },
  { value: "non_binary", label: "Non-binary" },
  { value: "prefer_not_to_say", label: "Prefer not to say" },
  { value: "other", label: "Other" },
];

export const MARITAL_STATUS_OPTIONS = [
  { value: "single", label: "Single" },
  { value: "married", label: "Married" },
  { value: "widowed", label: "Widowed" },
  { value: "divorced", label: "Divorced" },
  { value: "separated", label: "Separated" },
  { value: "prefer_not_to_say", label: "Prefer not to say" },
];

export const QUALIFICATION_OPTIONS = [
  { value: "no_formal_education", label: "No Formal Education" },
  { value: "primary_education", label: "Primary Education" },
  { value: "secondary_education", label: "Secondary Education" },
  { value: "intermediate_higher_secondary", label: "Intermediate / Higher Secondary" },
  { value: "diploma", label: "Diploma" },
  { value: "undergraduate", label: "Undergraduate" },
  { value: "postgraduate", label: "Postgraduate" },
  { value: "doctoral_degree", label: "Doctoral Degree" },
  { value: "other", label: "Other" },
];

export const EDUCATION_STATUS_OPTIONS = [
  { value: "completed", label: "Completed" },
  { value: "currently_enrolled", label: "Currently Enrolled" },
  { value: "not_enrolled", label: "Not Enrolled" },
  { value: "discontinued", label: "Discontinued" },
];

export const OCCUPATION_CATEGORY_OPTIONS = [
  { value: "student", label: "Student" },
  { value: "government_employee", label: "Government Employee" },
  { value: "private_employee", label: "Private Employee" },
  { value: "self_employed", label: "Self Employed" },
  { value: "farmer", label: "Farmer" },
  { value: "daily_wage_worker", label: "Daily Wage Worker" },
  { value: "business_owner", label: "Business Owner" },
  { value: "unemployed", label: "Unemployed" },
  { value: "homemaker", label: "Homemaker" },
  { value: "other", label: "Other" },
];

export const EMPLOYMENT_STATUS_OPTIONS = [
  { value: "employed_full_time", label: "Employed (Full-Time)" },
  { value: "employed_part_time", label: "Employed (Part-Time)" },
  { value: "self_employed", label: "Self Employed" },
  { value: "seasonal_worker", label: "Seasonal Worker" },
  { value: "student", label: "Student" },
  { value: "homemaker", label: "Homemaker" },
  { value: "retired", label: "Retired" },
  { value: "unemployed", label: "Unemployed" },
];

export const INCOME_SOURCE_OPTIONS = [
  { value: "salary", label: "Salary / Wages" },
  { value: "agriculture", label: "Agriculture" },
  { value: "business", label: "Business / Trade" },
  { value: "self_employment", label: "Self-Employment" },
  { value: "daily_wages", label: "Daily Wages" },
  { value: "pension", label: "Pension" },
  { value: "multiple_sources", label: "Multiple Sources" },
  { value: "no_income", label: "No Income" },
  { value: "other", label: "Other" },
  { value: "prefer_not_to_disclose", label: "Prefer not to disclose" },
];

export const INCOME_CATEGORY_OPTIONS = [
  { value: "below_1_lakh", label: "Below ₹1 lakh" },
  { value: "1_to_3_lakh", label: "₹1 lakh – ₹3 lakh" },
  { value: "3_to_5_lakh", label: "₹3 lakh – ₹5 lakh" },
  { value: "5_to_10_lakh", label: "₹5 lakh – ₹10 lakh" },
  { value: "above_10_lakh", label: "Above ₹10 lakh" },
  { value: "prefer_not_to_disclose", label: "Prefer not to disclose" },
];

export const INCOME_DISCLOSURE_OPTIONS = [
  { value: "disclosed", label: "Disclose Income Details" },
  { value: "partial", label: "Partially Disclose" },
  { value: "prefer_not_to_disclose", label: "Prefer not to disclose" },
];

export const RELATIONSHIP_OPTIONS = [
  { value: "father", label: "Father" },
  { value: "mother", label: "Mother" },
  { value: "spouse", label: "Spouse" },
  { value: "son", label: "Son" },
  { value: "daughter", label: "Daughter" },
  { value: "brother", label: "Brother" },
  { value: "sister", label: "Sister" },
  { value: "other", label: "Other" },
];

export const EMPLOYED_OCCUPATION_CATEGORIES = new Set([
  "government_employee",
  "private_employee",
  "self_employed",
  "business_owner",
  "farmer",
  "daily_wage_worker",
  "other",
]);

export function formatOptionLabel(options, value) {
  if (!value) return "Not provided";
  const match = options.find((opt) => opt.value === value);
  return match ? match.label : value;
}

export function formatINR(amount) {
  if (amount === null || amount === undefined || amount === "") {
    return "Not disclosed";
  }
  const num = Number(amount);
  if (Number.isNaN(num)) return "Not disclosed";
  return new Intl.NumberFormat("en-IN", {
    style: "currency",
    currency: "INR",
    maximumFractionDigits: 0,
  }).format(num);
}
