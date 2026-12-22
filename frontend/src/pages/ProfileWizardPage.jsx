import { useEffect, useState } from "react";
import {
  ArrowLeft,
  ArrowRight,
  Briefcase,
  Check,
  CheckCircle2,
  GraduationCap,
  IndianRupee,
  Loader2,
  MapPin,
  Pencil,
  Save,
  ShieldAlert,
  ShieldCheck,
  User,
  Users,
} from "lucide-react";
import { useNavigate } from "react-router-dom";
import AlertBanner from "../components/AlertBanner";
import FamilyMemberManager from "../components/FamilyMemberManager";
import PortalShell from "../components/PortalShell";
import { useAuth } from "../context/AuthContext";
import { ALL_INDIAN_STATES, getDistrictsForState } from "../data/indianLocations";
import {
  EDUCATION_STATUS_OPTIONS,
  EMPLOYED_OCCUPATION_CATEGORIES,
  EMPLOYMENT_STATUS_OPTIONS,
  GENDER_OPTIONS,
  INCOME_CATEGORY_OPTIONS,
  INCOME_DISCLOSURE_OPTIONS,
  INCOME_SOURCE_OPTIONS,
  MARITAL_STATUS_OPTIONS,
  OCCUPATION_CATEGORY_OPTIONS,
  QUALIFICATION_OPTIONS,
  formatINR,
  formatOptionLabel,
} from "../data/profileOptions";
import { extractApiErrorMessage } from "../services/api";
import { profileService } from "../services/profileService";
import {
  calculateAge,
  validateStep1Personal,
  validateStep2Location,
  validateStep3Education,
  validateStep4Occupation,
  validateStep5Income,
} from "../utils/profileValidators";
import { normalizeMobile } from "../utils/validators";
import { useLanguage } from "../context/LanguageContext";

const WIZARD_STEPS = [
  { id: 1, title: "Personal", icon: User },
  { id: 2, title: "Location", icon: MapPin },
  { id: 3, title: "Education", icon: GraduationCap },
  { id: 4, title: "Occupation", icon: Briefcase },
  { id: 5, title: "Income", icon: IndianRupee },
  { id: 6, title: "Family", icon: Users },
  { id: 7, title: "Review", icon: CheckCircle2 },
];

function buildInitialForm(user, profile) {
  return {
    full_name: profile?.personal?.full_name || user?.full_name || "",
    email: profile?.personal?.email || user?.email || "",
    mobile_number: profile?.personal?.mobile_number || user?.mobile_number || "",
    date_of_birth: profile?.personal?.date_of_birth || "",
    gender: profile?.personal?.gender || "",
    marital_status: profile?.personal?.marital_status || "",

    state: profile?.location?.state || "Telangana",
    district: profile?.location?.district || "",
    mandal: profile?.location?.mandal || "",
    village_or_city: profile?.location?.village_or_city || "",
    pincode: profile?.location?.pincode || "",
    residential_address: profile?.location?.residential_address || "",

    highest_qualification: profile?.education?.highest_qualification || "",
    current_education_status: profile?.education?.current_education_status || "",
    course_name: profile?.education?.course_name || "",
    institution_name: profile?.education?.institution_name || "",
    completion_year:
      profile?.education?.completion_year !== null &&
      profile?.education?.completion_year !== undefined
        ? String(profile.education.completion_year)
        : "",
    currently_studying:
      profile?.education?.currently_studying === true
        ? "yes"
        : profile?.education?.currently_studying === false
        ? "no"
        : "",

    occupation_category: profile?.occupation?.occupation_category || "",
    occupation: profile?.occupation?.occupation || "",
    employment_status: profile?.occupation?.employment_status || "",
    organization_name: profile?.occupation?.organization_name || "",
    monthly_income:
      profile?.occupation?.monthly_income !== null &&
      profile?.occupation?.monthly_income !== undefined
        ? String(profile.occupation.monthly_income)
        : "",

    annual_personal_income:
      profile?.income?.annual_personal_income !== null &&
      profile?.income?.annual_personal_income !== undefined
        ? String(profile.income.annual_personal_income)
        : "",
    annual_family_income:
      profile?.income?.annual_family_income !== null &&
      profile?.income?.annual_family_income !== undefined
        ? String(profile.income.annual_family_income)
        : "",
    income_source: profile?.income?.income_source || "",
    income_category: profile?.income?.income_category || "",
    income_disclosure_status: profile?.income?.income_disclosure_status || "disclosed",
  };
}

export default function ProfileWizardPage() {
  const { tr } = useLanguage();
  const { user, refreshUser } = useAuth();
  const navigate = useNavigate();

  const [currentStep, setCurrentStep] = useState(1);
  const [hasExistingProfile, setHasExistingProfile] = useState(false);
  const [form, setForm] = useState(() => buildInitialForm(user, null));
  const [familyMembers, setFamilyMembers] = useState([]);
  const [useCustomDistrict, setUseCustomDistrict] = useState(false);

  const [errors, setErrors] = useState({});
  const [apiError, setApiError] = useState("");
  const [isLoadingProfile, setIsLoadingProfile] = useState(true);
  const [isSubmitting, setIsSubmitting] = useState(false);

  useEffect(() => {
    let active = true;
    async function loadProfile() {
      setIsLoadingProfile(true);
      try {
        const existing = await profileService.getMyProfile();
        if (!active) return;
        if (existing) {
          setHasExistingProfile(true);
          setForm(buildInitialForm(user, existing));
          setFamilyMembers(existing.family?.members || []);
          const knownDistricts = getDistrictsForState(existing.location?.state);
          if (
            existing.location?.district &&
            knownDistricts.length > 0 &&
            !knownDistricts.includes(existing.location.district)
          ) {
            setUseCustomDistrict(true);
          }
        } else {
          setHasExistingProfile(false);
          setForm(buildInitialForm(user, null));
        }
      } catch (error) {
        if (active) {
          setApiError(extractApiErrorMessage(error, tr("Unable to load profile details.")));
        }
      } finally {
        if (active) setIsLoadingProfile(false);
      }
    }
    loadProfile();
    return () => {
      active = false;
    };
  }, [user]);

  function handleChange(event) {
    const { name, value } = event.target;
    setForm((prev) => {
      const next = { ...prev, [name]: value };
      if (name === "state") {
        next.district = "";
        setUseCustomDistrict(false);
      }
      if (name === "income_disclosure_status" && value === "prefer_not_to_disclose") {
        next.annual_personal_income = "";
        next.annual_family_income = "";
        next.income_source = "prefer_not_to_disclose";
        next.income_category = "prefer_not_to_disclose";
      }
      return next;
    });
    if (errors[name]) setErrors((prev) => ({ ...prev, [name]: "" }));
    if (apiError) setApiError("");
  }

  function validateStep(stepNumber) {
    let stepErrors = {};
    if (stepNumber === 1) stepErrors = validateStep1Personal(form);
    if (stepNumber === 2) stepErrors = validateStep2Location(form);
    if (stepNumber === 3) stepErrors = validateStep3Education(form);
    if (stepNumber === 4) stepErrors = validateStep4Occupation(form);
    if (stepNumber === 5) stepErrors = validateStep5Income(form);

    setErrors(stepErrors);
    return Object.keys(stepErrors).length === 0;
  }

  function handleNext() {
    if (!validateStep(currentStep)) return;
    setCurrentStep((prev) => Math.min(prev + 1, WIZARD_STEPS.length));
  }

  function handlePrevious() {
    setErrors({});
    setCurrentStep((prev) => Math.max(prev - 1, 1));
  }

  function jumpToStep(targetStep) {
    if (targetStep < currentStep || validateStep(currentStep)) {
      setErrors({});
      setCurrentStep(targetStep);
    }
  }

  function buildProfilePayload() {
    const isUndisclosed = form.income_disclosure_status === "prefer_not_to_disclose";
    const showEmployedFields = EMPLOYED_OCCUPATION_CATEGORIES.has(form.occupation_category);

    return {
      full_name: form.full_name.trim(),
      mobile_number: normalizeMobile(form.mobile_number),
      date_of_birth: form.date_of_birth,
      gender: form.gender || null,
      marital_status: form.marital_status || null,

      state: form.state,
      district: form.district.trim(),
      mandal: form.mandal.trim() || null,
      village_or_city: form.village_or_city.trim() || null,
      pincode: form.pincode.trim(),
      residential_address: form.residential_address.trim() || null,

      highest_qualification: form.highest_qualification || null,
      current_education_status: form.current_education_status || null,
      course_name:
        form.highest_qualification === "no_formal_education" ? null : form.course_name.trim() || null,
      institution_name:
        form.highest_qualification === "no_formal_education"
          ? null
          : form.institution_name.trim() || null,
      completion_year:
        form.highest_qualification === "no_formal_education" || form.completion_year === ""
          ? null
          : Number(form.completion_year),
      currently_studying:
        form.currently_studying === "yes"
          ? true
          : form.currently_studying === "no"
          ? false
          : null,

      occupation_category: form.occupation_category || null,
      occupation: form.occupation.trim() || null,
      employment_status: form.employment_status || null,
      organization_name: showEmployedFields ? form.organization_name.trim() || null : null,
      monthly_income:
        showEmployedFields && form.monthly_income !== "" ? Number(form.monthly_income) : null,

      annual_personal_income:
        !isUndisclosed && form.annual_personal_income !== ""
          ? Number(form.annual_personal_income)
          : null,
      annual_family_income:
        !isUndisclosed && form.annual_family_income !== ""
          ? Number(form.annual_family_income)
          : null,
      income_source: form.income_source || null,
      income_category: form.income_category || null,
      income_disclosure_status: form.income_disclosure_status || "disclosed",
    };
  }

  async function handleSubmitProfile() {
    setApiError("");
    for (let s = 1; s <= 5; s += 1) {
      if (!validateStep(s)) {
        setCurrentStep(s);
        return;
      }
    }

    setIsSubmitting(true);
    try {
      const payload = buildProfilePayload();
      if (hasExistingProfile) {
        await profileService.updateProfile(payload);
      } else {
        await profileService.createProfile(payload);
        for (const member of familyMembers) {
          await profileService.addFamilyMember({
            relationship: member.relationship,
            name: member.name,
            date_of_birth: member.date_of_birth || null,
            age: member.age ?? null,
            occupation: member.occupation || null,
            income: member.income ?? null,
            dependency_status: Boolean(member.dependency_status),
          });
        }
      }

      await refreshUser();
      navigate("/dashboard", {
        replace: true,
        state: {
          profileSavedMessage: hasExistingProfile
            ? "Citizen profile updated successfully."
            : "Citizen profile created successfully.",
        },
      });
    } catch (error) {
      setApiError(extractApiErrorMessage(error, tr("Unable to save citizen profile.")));
    } finally {
      setIsSubmitting(false);
    }
  }

  const computedAge = calculateAge(form.date_of_birth);
  const availableDistricts = getDistrictsForState(form.state);
  const showEmployedFields = EMPLOYED_OCCUPATION_CATEGORIES.has(form.occupation_category);
  const hideDetailedEduFields = form.highest_qualification === "no_formal_education";

  if (isLoadingProfile) {
    return (
      <PortalShell>
        <div className="flex min-h-[50vh] flex-col items-center justify-center">
          <Loader2 className="h-8 w-8 animate-spin text-gov-teal" aria-hidden="true" />
          <p className="mt-3 text-sm text-slate-600">{tr("Loading your citizen profile...")}</p>
        </div>
      </PortalShell>
    );
  }

  return (
    <PortalShell>
      <div className="mx-auto max-w-4xl space-y-6">
        <div className="flex flex-col gap-2 sm:flex-row sm:items-center sm:justify-between">
          <div>
            <h1 className="text-2xl font-bold text-gov-navy">
              {tr(hasExistingProfile ? "Update Citizen Profile" : "Complete Citizen Profile")}
            </h1>
            <p className="mt-1 text-sm text-slate-600">
              {tr("Step")} {currentStep} {tr("of")} {WIZARD_STEPS.length}:{" "}
              {tr(WIZARD_STEPS[currentStep - 1].title)} {tr("Information")}
            </p>
          </div>
          <button
            type="button"
            onClick={() => navigate("/dashboard")}
            className="inline-flex items-center gap-1.5 self-start rounded-lg border border-slate-300 bg-white px-3.5 py-2 text-xs font-semibold text-slate-700 hover:bg-slate-50"
          >
            <ArrowLeft className="h-3.5 w-3.5" aria-hidden="true" /> {tr("Back to Dashboard")} </button>
        </div>

        {/* Step Navigation */}
        <nav
          aria-label={tr("Profile form steps")}
          className="rounded-xl bg-white p-4 shadow-sm ring-1 ring-slate-200 overflow-x-auto"
        >
          <ol className="flex min-w-[600px] items-center justify-between gap-2">
            {WIZARD_STEPS.map((step) => {
              const Icon = step.icon;
              const isCurrent = step.id === currentStep;
              const isDone = step.id < currentStep;
              return (
                <li key={step.id} className="flex-1">
                  <button
                    type="button"
                    onClick={() => jumpToStep(step.id)}
                    aria-current={isCurrent ? "step" : undefined}
                    className={`flex w-full flex-col items-center gap-1.5 rounded-lg px-2 py-2 text-xs font-medium transition ${
                      isCurrent
                        ? "bg-gov-navy text-white shadow-sm"
                        : isDone
                        ? "bg-teal-50 text-gov-tealDark hover:bg-teal-100"
                        : "text-slate-500 hover:bg-slate-50"
                    }`}
                  >
                    <span className="flex items-center gap-1">
                      {isDone ? (
                        <Check className="h-3.5 w-3.5" aria-hidden="true" />
                      ) : (
                        <Icon className="h-3.5 w-3.5" aria-hidden="true" />
                      )}
                      <span>
                        {step.id}. {tr(step.title)}
                      </span>
                    </span>
                  </button>
                </li>
              );
            })}
          </ol>
        </nav>

        <AlertBanner variant="error" message={apiError} onDismiss={() => setApiError("")} />

        {/* Step Form Body */}
        <section className="rounded-2xl bg-white p-6 shadow-sm ring-1 ring-slate-200 sm:p-8">
          {currentStep === 1 && (
            <div className="space-y-5">
              <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-100 pb-3">
                <div>
                  <h2 className="text-lg font-semibold text-gov-navy">{tr("Personal Information")}</h2>
                  <p className="text-xs text-slate-500"> {tr("Registered account details are fetched from your Citizen Account.")} </p>
                </div>
                <span className="inline-flex items-center gap-1 rounded-full bg-teal-50 px-2.5 py-1 text-xs font-medium text-gov-tealDark">
                  <ShieldCheck className="h-3.5 w-3.5" aria-hidden="true" />
                  {user?.is_verified ? tr("Account Verified") : tr("Registered Account")}
                </span>
              </div>

              <div className="grid gap-4 sm:grid-cols-2">
                <div>
                  <label htmlFor="full_name" className="mb-1 block text-sm font-medium text-slate-700"> {tr("Full Name")} <span className="text-red-600">*</span>
                  </label>
                  <input
                    id="full_name"
                    name="full_name"
                    type="text"
                    value={form.full_name}
                    onChange={handleChange}
                    className={`w-full rounded-lg border px-3 py-2 text-sm ${
                      errors.full_name ? "border-red-400" : "border-slate-300"
                    }`}
                  />
                  {errors.full_name && (
                    <p className="mt-1 text-xs text-red-600">{errors.full_name}</p>
                  )}
                </div>

                <div>
                  <label htmlFor="email" className="mb-1 block text-sm font-medium text-slate-700"> {tr("Registered Email Address")} </label>
                  <input
                    id="email"
                    type="email"
                    value={form.email}
                    disabled
                    className="w-full rounded-lg border border-slate-200 bg-slate-100 px-3 py-2 text-sm text-slate-600"
                  />
                  <p className="mt-1 text-xs text-slate-500">{tr("Managed by your login account.")}</p>
                </div>

                <div>
                  <label htmlFor="mobile_number" className="mb-1 block text-sm font-medium text-slate-700"> {tr("Mobile Number")} <span className="text-red-600">*</span>
                  </label>
                  <input
                    id="mobile_number"
                    name="mobile_number"
                    type="tel"
                    value={form.mobile_number}
                    onChange={handleChange}
                    className={`w-full rounded-lg border px-3 py-2 text-sm ${
                      errors.mobile_number ? "border-red-400" : "border-slate-300"
                    }`}
                  />
                  {errors.mobile_number && (
                    <p className="mt-1 text-xs text-red-600">{errors.mobile_number}</p>
                  )}
                </div>

                <div>
                  <label htmlFor="date_of_birth" className="mb-1 block text-sm font-medium text-slate-700"> {tr("Date of Birth")} <span className="text-red-600">*</span>
                  </label>
                  <div className="flex items-center gap-3">
                    <input
                      id="date_of_birth"
                      name="date_of_birth"
                      type="date"
                      max={new Date().toISOString().split("T")[0]}
                      value={form.date_of_birth}
                      onChange={handleChange}
                      className={`w-full rounded-lg border px-3 py-2 text-sm ${
                        errors.date_of_birth ? "border-red-400" : "border-slate-300"
                      }`}
                    />
                    {computedAge !== null && !errors.date_of_birth && (
                      <span className="shrink-0 rounded-lg bg-teal-50 px-3 py-2 text-xs font-semibold text-gov-tealDark ring-1 ring-teal-200"> {tr("Age:")} {computedAge} {tr("yrs")} </span>
                    )}
                  </div>
                  {errors.date_of_birth && (
                    <p className="mt-1 text-xs text-red-600">{errors.date_of_birth}</p>
                  )}
                </div>

                <div>
                  <label htmlFor="gender" className="mb-1 block text-sm font-medium text-slate-700"> {tr("Gender (Optional)")} </label>
                  <select
                    id="gender"
                    name="gender"
                    value={form.gender}
                    onChange={handleChange}
                    className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm"
                  >
                    <option value="">{tr("Select gender")}</option>
                    {GENDER_OPTIONS.map((opt) => (
                      <option key={opt.value} value={opt.value}>
                        {tr(opt.label)}
                      </option>
                    ))}
                  </select>
                </div>

                <div>
                  <label htmlFor="marital_status" className="mb-1 block text-sm font-medium text-slate-700"> {tr("Marital Status (Optional)")} </label>
                  <select
                    id="marital_status"
                    name="marital_status"
                    value={form.marital_status}
                    onChange={handleChange}
                    className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm"
                  >
                    <option value="">{tr("Select marital status")}</option>
                    {MARITAL_STATUS_OPTIONS.map((opt) => (
                      <option key={opt.value} value={opt.value}>
                        {tr(opt.label)}
                      </option>
                    ))}
                  </select>
                </div>
              </div>
            </div>
          )}

          {currentStep === 2 && (
            <div className="space-y-5">
              <div className="border-b border-slate-100 pb-3">
                <h2 className="text-lg font-semibold text-gov-navy">{tr("Location Information")}</h2>
                <p className="text-xs text-slate-500"> {tr("Provide your residential state, district, and PIN code (used for state/central scheme eligibility).")} </p>
              </div>

              <div className="grid gap-4 sm:grid-cols-2">
                <div>
                  <label htmlFor="state" className="mb-1 block text-sm font-medium text-slate-700"> {tr("State / Union Territory")} <span className="text-red-600">*</span>
                  </label>
                  <select
                    id="state"
                    name="state"
                    value={form.state}
                    onChange={handleChange}
                    className={`w-full rounded-lg border bg-white px-3 py-2 text-sm ${
                      errors.state ? "border-red-400" : "border-slate-300"
                    }`}
                  >
                    <option value="">{tr("Select state")}</option>
                    {ALL_INDIAN_STATES.map((st) => (
                      <option key={st} value={st}>
                        {st}
                      </option>
                    ))}
                  </select>
                  {errors.state && <p className="mt-1 text-xs text-red-600">{errors.state}</p>}
                </div>

                <div>
                  <div className="mb-1 flex items-center justify-between">
                    <label htmlFor="district" className="block text-sm font-medium text-slate-700"> {tr("District")} <span className="text-red-600">*</span>
                    </label>
                    {availableDistricts.length > 0 && (
                      <button
                        type="button"
                        onClick={() => {
                          setUseCustomDistrict((prev) => !prev);
                          setForm((prev) => ({ ...prev, district: "" }));
                        }}
                        className="text-xs font-medium text-gov-teal hover:underline"
                      >
                        {tr(useCustomDistrict ? "Choose from list" : "Enter manually")}
                      </button>
                    )}
                  </div>

                  {availableDistricts.length > 0 && !useCustomDistrict ? (
                    <select
                      id="district"
                      name="district"
                      value={form.district}
                      onChange={handleChange}
                      className={`w-full rounded-lg border bg-white px-3 py-2 text-sm ${
                        errors.district ? "border-red-400" : "border-slate-300"
                      }`}
                    >
                      <option value="">{tr("Select district")}</option>
                      {availableDistricts.map((dist) => (
                        <option key={dist} value={dist}>
                          {dist}
                        </option>
                      ))}
                    </select>
                  ) : (
                    <input
                      id="district"
                      name="district"
                      type="text"
                      value={form.district}
                      onChange={handleChange}
                      placeholder={tr("Enter district name")}
                      className={`w-full rounded-lg border px-3 py-2 text-sm ${
                        errors.district ? "border-red-400" : "border-slate-300"
                      }`}
                    />
                  )}
                  {errors.district && <p className="mt-1 text-xs text-red-600">{errors.district}</p>}
                </div>

                <div>
                  <label htmlFor="mandal" className="mb-1 block text-sm font-medium text-slate-700"> {tr("Mandal / Taluk (Optional)")} </label>
                  <input
                    id="mandal"
                    name="mandal"
                    type="text"
                    value={form.mandal}
                    onChange={handleChange}
                    placeholder={tr("e.g., Serilingampally")}
                    className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
                  />
                </div>

                <div>
                  <label
                    htmlFor="village_or_city"
                    className="mb-1 block text-sm font-medium text-slate-700"
                  > {tr("Village / City (Optional)")} </label>
                  <input
                    id="village_or_city"
                    name="village_or_city"
                    type="text"
                    value={form.village_or_city}
                    onChange={handleChange}
                    placeholder={tr("e.g., Hyderabad")}
                    className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
                  />
                </div>

                <div>
                  <label htmlFor="pincode" className="mb-1 block text-sm font-medium text-slate-700"> {tr("PIN Code")} <span className="text-red-600">*</span>
                  </label>
                  <input
                    id="pincode"
                    name="pincode"
                    type="text"
                    maxLength={6}
                    value={form.pincode}
                    onChange={handleChange}
                    placeholder="e.g., 500032"
                    className={`w-full rounded-lg border px-3 py-2 text-sm ${
                      errors.pincode ? "border-red-400" : "border-slate-300"
                    }`}
                  />
                  {errors.pincode && <p className="mt-1 text-xs text-red-600">{errors.pincode}</p>}
                </div>

                <div className="sm:col-span-2">
                  <label
                    htmlFor="residential_address"
                    className="mb-1 block text-sm font-medium text-slate-700"
                  > {tr("Residential Address (Optional)")} </label>
                  <textarea
                    id="residential_address"
                    name="residential_address"
                    rows={3}
                    value={form.residential_address}
                    onChange={handleChange}
                    placeholder={tr("House no., street, locality...")}
                    className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
                  />
                </div>
              </div>
            </div>
          )}

          {currentStep === 3 && (
            <div className="space-y-5">
              <div className="border-b border-slate-100 pb-3">
                <h2 className="text-lg font-semibold text-gov-navy">{tr("Education Information")}</h2>
                <p className="text-xs text-slate-500"> {tr("Education details help match scholarships, skill training, and student benefits.")} </p>
              </div>

              <div className="grid gap-4 sm:grid-cols-2">
                <div>
                  <label
                    htmlFor="highest_qualification"
                    className="mb-1 block text-sm font-medium text-slate-700"
                  > {tr("Highest Educational Qualification")} </label>
                  <select
                    id="highest_qualification"
                    name="highest_qualification"
                    value={form.highest_qualification}
                    onChange={handleChange}
                    className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm"
                  >
                    <option value="">{tr("Select qualification")}</option>
                    {QUALIFICATION_OPTIONS.map((opt) => (
                      <option key={opt.value} value={opt.value}>
                        {tr(opt.label)}
                      </option>
                    ))}
                  </select>
                </div>

                <div>
                  <label
                    htmlFor="current_education_status"
                    className="mb-1 block text-sm font-medium text-slate-700"
                  > {tr("Current Education Status")} </label>
                  <select
                    id="current_education_status"
                    name="current_education_status"
                    value={form.current_education_status}
                    onChange={handleChange}
                    className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm"
                  >
                    <option value="">{tr("Select status")}</option>
                    {EDUCATION_STATUS_OPTIONS.map((opt) => (
                      <option key={opt.value} value={opt.value}>
                        {tr(opt.label)}
                      </option>
                    ))}
                  </select>
                </div>

                <div>
                  <label
                    htmlFor="currently_studying"
                    className="mb-1 block text-sm font-medium text-slate-700"
                  > {tr("Currently Studying?")} </label>
                  <select
                    id="currently_studying"
                    name="currently_studying"
                    value={form.currently_studying}
                    onChange={handleChange}
                    className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm"
                  >
                    <option value="">{tr("Select")}</option>
                    <option value="yes">{tr("Yes")}</option>
                    <option value="no">{tr("No")}</option>
                  </select>
                </div>

                {!hideDetailedEduFields && (
                  <>
                    <div>
                      <label
                        htmlFor="completion_year"
                        className="mb-1 block text-sm font-medium text-slate-700"
                      > {tr("Year of Completion (or Expected)")} </label>
                      <input
                        id="completion_year"
                        name="completion_year"
                        type="number"
                        placeholder="e.g., 2022"
                        value={form.completion_year}
                        onChange={handleChange}
                        className={`w-full rounded-lg border px-3 py-2 text-sm ${
                          errors.completion_year ? "border-red-400" : "border-slate-300"
                        }`}
                      />
                      {errors.completion_year && (
                        <p className="mt-1 text-xs text-red-600">{errors.completion_year}</p>
                      )}
                    </div>

                    <div>
                      <label
                        htmlFor="course_name"
                        className="mb-1 block text-sm font-medium text-slate-700"
                      > {tr("Course / Degree")} </label>
                      <input
                        id="course_name"
                        name="course_name"
                        type="text"
                        placeholder={tr("e.g., B.Sc., ITI, B.Tech")}
                        value={form.course_name}
                        onChange={handleChange}
                        className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
                      />
                    </div>

                    <div>
                      <label
                        htmlFor="institution_name"
                        className="mb-1 block text-sm font-medium text-slate-700"
                      > {tr("Institution Name (Optional)")} </label>
                      <input
                        id="institution_name"
                        name="institution_name"
                        type="text"
                        placeholder={tr("School / College / University")}
                        value={form.institution_name}
                        onChange={handleChange}
                        className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
                      />
                    </div>
                  </>
                )}
              </div>
            </div>
          )}

          {currentStep === 4 && (
            <div className="space-y-5">
              <div className="border-b border-slate-100 pb-3">
                <h2 className="text-lg font-semibold text-gov-navy">{tr("Occupation Information")}</h2>
                <p className="text-xs text-slate-500"> {tr("Additional employment fields appear automatically when applicable.")} </p>
              </div>

              <div className="grid gap-4 sm:grid-cols-2">
                <div>
                  <label
                    htmlFor="occupation_category"
                    className="mb-1 block text-sm font-medium text-slate-700"
                  > {tr("Occupation Category")} </label>
                  <select
                    id="occupation_category"
                    name="occupation_category"
                    value={form.occupation_category}
                    onChange={handleChange}
                    className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm"
                  >
                    <option value="">{tr("Select category")}</option>
                    {OCCUPATION_CATEGORY_OPTIONS.map((opt) => (
                      <option key={opt.value} value={opt.value}>
                        {tr(opt.label)}
                      </option>
                    ))}
                  </select>
                </div>

                <div>
                  <label
                    htmlFor="employment_status"
                    className="mb-1 block text-sm font-medium text-slate-700"
                  > {tr("Employment Status")} </label>
                  <select
                    id="employment_status"
                    name="employment_status"
                    value={form.employment_status}
                    onChange={handleChange}
                    className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm"
                  >
                    <option value="">{tr("Select status")}</option>
                    {EMPLOYMENT_STATUS_OPTIONS.map((opt) => (
                      <option key={opt.value} value={opt.value}>
                        {tr(opt.label)}
                      </option>
                    ))}
                  </select>
                </div>

                <div>
                  <label htmlFor="occupation" className="mb-1 block text-sm font-medium text-slate-700"> {tr("Current Occupation / Role")} </label>
                  <input
                    id="occupation"
                    name="occupation"
                    type="text"
                    value={form.occupation}
                    onChange={handleChange}
                    placeholder={tr("e.g., Paddy Farmer, Software Engineer, Student")}
                    className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
                  />
                </div>

                {showEmployedFields && (
                  <>
                    <div>
                      <label
                        htmlFor="organization_name"
                        className="mb-1 block text-sm font-medium text-slate-700"
                      > {tr("Organization / Business Name (Optional)")} </label>
                      <input
                        id="organization_name"
                        name="organization_name"
                        type="text"
                        value={form.organization_name}
                        onChange={handleChange}
                        placeholder={tr("Employer or business name")}
                        className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
                      />
                    </div>

                    <div>
                      <label
                        htmlFor="monthly_income"
                        className="mb-1 block text-sm font-medium text-slate-700"
                      > {tr("Monthly Income in INR (Optional)")} </label>
                      <input
                        id="monthly_income"
                        name="monthly_income"
                        type="number"
                        min="0"
                        step="100"
                        value={form.monthly_income}
                        onChange={handleChange}
                        placeholder="e.g., 25000"
                        className={`w-full rounded-lg border px-3 py-2 text-sm ${
                          errors.monthly_income ? "border-red-400" : "border-slate-300"
                        }`}
                      />
                      {errors.monthly_income && (
                        <p className="mt-1 text-xs text-red-600">{errors.monthly_income}</p>
                      )}
                    </div>
                  </>
                )}
              </div>
            </div>
          )}

          {currentStep === 5 && (
            <div className="space-y-5">
              <div className="border-b border-slate-100 pb-3">
                <h2 className="text-lg font-semibold text-gov-navy">{tr("Income Information (INR)")}</h2>
                <p className="text-xs text-slate-500"> {tr("Personal income and family income are tracked separately. You may choose not to disclose income without affecting profile completion.")} </p>
              </div>

              <div className="grid gap-4 sm:grid-cols-2">
                <div className="sm:col-span-2">
                  <label
                    htmlFor="income_disclosure_status"
                    className="mb-1 block text-sm font-medium text-slate-700"
                  > {tr("Income Disclosure Preference")} </label>
                  <select
                    id="income_disclosure_status"
                    name="income_disclosure_status"
                    value={form.income_disclosure_status}
                    onChange={handleChange}
                    className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm"
                  >
                    {INCOME_DISCLOSURE_OPTIONS.map((opt) => (
                      <option key={opt.value} value={opt.value}>
                        {tr(opt.label)}
                      </option>
                    ))}
                  </select>
                </div>

                {form.income_disclosure_status !== "prefer_not_to_disclose" && (
                  <>
                    <div>
                      <label
                        htmlFor="annual_personal_income"
                        className="mb-1 block text-sm font-medium text-slate-700"
                      > {tr("Annual Personal Income (₹ INR)")} </label>
                      <input
                        id="annual_personal_income"
                        name="annual_personal_income"
                        type="number"
                        min="0"
                        step="500"
                        value={form.annual_personal_income}
                        onChange={handleChange}
                        placeholder="e.g., 180000"
                        className={`w-full rounded-lg border px-3 py-2 text-sm ${
                          errors.annual_personal_income ? "border-red-400" : "border-slate-300"
                        }`}
                      />
                      {errors.annual_personal_income && (
                        <p className="mt-1 text-xs text-red-600">{errors.annual_personal_income}</p>
                      )}
                    </div>

                    <div>
                      <label
                        htmlFor="annual_family_income"
                        className="mb-1 block text-sm font-medium text-slate-700"
                      > {tr("Annual Family Income (₹ INR)")} </label>
                      <input
                        id="annual_family_income"
                        name="annual_family_income"
                        type="number"
                        min="0"
                        step="500"
                        value={form.annual_family_income}
                        onChange={handleChange}
                        placeholder="e.g., 320000"
                        className={`w-full rounded-lg border px-3 py-2 text-sm ${
                          errors.annual_family_income ? "border-red-400" : "border-slate-300"
                        }`}
                      />
                      {errors.annual_family_income && (
                        <p className="mt-1 text-xs text-red-600">{errors.annual_family_income}</p>
                      )}
                    </div>

                    <div>
                      <label
                        htmlFor="income_source"
                        className="mb-1 block text-sm font-medium text-slate-700"
                      > {tr("Primary Income Source")} </label>
                      <select
                        id="income_source"
                        name="income_source"
                        value={form.income_source}
                        onChange={handleChange}
                        className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm"
                      >
                        <option value="">{tr("Select source")}</option>
                        {INCOME_SOURCE_OPTIONS.map((opt) => (
                          <option key={opt.value} value={opt.value}>
                            {tr(opt.label)}
                          </option>
                        ))}
                      </select>
                    </div>

                    <div>
                      <label
                        htmlFor="income_category"
                        className="mb-1 block text-sm font-medium text-slate-700"
                      > {tr("Income Category")} </label>
                      <select
                        id="income_category"
                        name="income_category"
                        value={form.income_category}
                        onChange={handleChange}
                        className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm"
                      >
                        <option value="">{tr("Select category")}</option>
                        {INCOME_CATEGORY_OPTIONS.map((opt) => (
                          <option key={opt.value} value={opt.value}>
                            {tr(opt.label)}
                          </option>
                        ))}
                      </select>
                    </div>
                  </>
                )}
              </div>
            </div>
          )}

          {currentStep === 6 && (
            <div className="space-y-5">
              <div className="border-b border-slate-100 pb-3">
                <h2 className="text-lg font-semibold text-gov-navy">{tr("Family Information")}</h2>
                <p className="text-xs text-slate-500"> {tr("Add, edit, or remove family member records (optional).")} </p>
              </div>

              <FamilyMemberManager
                members={familyMembers}
                mode={hasExistingProfile ? "live" : "staged"}
                onMembersChange={(next) => {
                  if (hasExistingProfile) {
                    setFamilyMembers(next.members || []);
                  } else {
                    setFamilyMembers(next);
                  }
                }}
              />
            </div>
          )}

          {currentStep === 7 && (
            <div className="space-y-6">
              <div className="border-b border-slate-100 pb-3">
                <h2 className="text-lg font-semibold text-gov-navy">{tr("Review & Submit Profile")}</h2>
                <p className="text-xs text-slate-500"> {tr("Review your details below before saving. Click Edit on any section to adjust.")} </p>
              </div>

              <div className="grid gap-4 sm:grid-cols-2">
                <ReviewCard title={tr("1. Personal Information")} onEdit={() => setCurrentStep(1)}>
                  <p>{tr("Name:")} {form.full_name}</p>
                  <p> {tr("DOB:")} {form.date_of_birth || tr("Not set")}{" "}
                    {computedAge !== null ? `(${tr("Age:")} ${computedAge})` : ""}
                  </p>
                  <p>{tr("Mobile:")} {form.mobile_number}</p>
                  <p>{tr("Gender:")} {tr(formatOptionLabel(GENDER_OPTIONS, form.gender))}</p>
                  <p>{tr("Marital Status:")} {tr(formatOptionLabel(MARITAL_STATUS_OPTIONS, form.marital_status))}</p>
                </ReviewCard>

                <ReviewCard title={tr("2. Location Information")} onEdit={() => setCurrentStep(2)}>
                  <p> {tr("State / District:")} {form.state}, {form.district || tr("Not set")}
                  </p>
                  <p>{tr("Mandal / City:")} {form.mandal || "—"} / {form.village_or_city || "—"}</p>
                  <p>{tr("PIN Code:")} {form.pincode || tr("Not set")}</p>
                </ReviewCard>

                <ReviewCard title={tr("3. Education Information")} onEdit={() => setCurrentStep(3)}>
                  <p> {tr("Qualification:")} {tr(formatOptionLabel(QUALIFICATION_OPTIONS, form.highest_qualification))}
                  </p>
                  <p> {tr("Status:")} {tr(formatOptionLabel(EDUCATION_STATUS_OPTIONS, form.current_education_status))}
                  </p>
                  <p>{tr("Course:")} {form.course_name || tr("Not provided")}</p>
                </ReviewCard>

                <ReviewCard title={tr("4. Occupation Information")} onEdit={() => setCurrentStep(4)}>
                  <p> {tr("Category:")} {tr(formatOptionLabel(OCCUPATION_CATEGORY_OPTIONS, form.occupation_category))}
                  </p>
                  <p>{tr("Occupation:")} {form.occupation || tr("Not provided")}</p>
                  <p> {tr("Status:")} {tr(formatOptionLabel(EMPLOYMENT_STATUS_OPTIONS, form.employment_status))}
                  </p>
                </ReviewCard>

                <ReviewCard title={tr("5. Income Information")} onEdit={() => setCurrentStep(5)}>
                  <p> {tr("Preference:")} {tr(formatOptionLabel(INCOME_DISCLOSURE_OPTIONS, form.income_disclosure_status))}
                  </p>
                  {form.income_disclosure_status !== "prefer_not_to_disclose" && (
                    <>
                      <p>{tr("Personal:")} {tr(formatINR(form.annual_personal_income))}</p>
                      <p>{tr("Family:")} {tr(formatINR(form.annual_family_income))}</p>
                      <p>{tr("Category:")} {tr(formatOptionLabel(INCOME_CATEGORY_OPTIONS, form.income_category))}</p>
                    </>
                  )}
                </ReviewCard>

                <ReviewCard title={tr("6. Family Information")} onEdit={() => setCurrentStep(6)}>
                  <p>{tr("Listed Family Members:")} {familyMembers.length}</p>
                  {familyMembers.length > 0 && (
                    <p className="text-slate-500">
                      {familyMembers.map((m) => m.name).join(", ")}
                    </p>
                  )}
                </ReviewCard>
              </div>
            </div>
          )}

          {/* Wizard Navigation Footer */}
          <div className="mt-8 flex items-center justify-between border-t border-slate-100 pt-5">
            <button
              type="button"
              onClick={handlePrevious}
              disabled={currentStep === 1 || isSubmitting}
              className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-4 py-2 text-sm font-medium text-slate-700 hover:bg-slate-50 disabled:cursor-not-allowed disabled:opacity-40"
            >
              <ArrowLeft className="h-4 w-4" aria-hidden="true" /> {tr("Previous")} </button>

            {currentStep < WIZARD_STEPS.length ? (
              <button
                type="button"
                onClick={handleNext}
                className="inline-flex items-center gap-1.5 rounded-lg bg-gov-navy px-5 py-2 text-sm font-semibold text-white shadow-sm hover:bg-gov-blue"
              > {tr("Next")} <ArrowRight className="h-4 w-4" aria-hidden="true" />
              </button>
            ) : (
              <button
                type="button"
                onClick={handleSubmitProfile}
                disabled={isSubmitting}
                className="inline-flex items-center gap-2 rounded-lg bg-gov-teal px-6 py-2.5 text-sm font-semibold text-white shadow-sm hover:bg-gov-tealDark disabled:opacity-60"
              >
                {isSubmitting ? (
                  <>
                    <Loader2 className="h-4 w-4 animate-spin" aria-hidden="true" /> {tr("Saving Profile...")} </>
                ) : (
                  <>
                    <Save className="h-4 w-4" aria-hidden="true" />
                    {tr(hasExistingProfile ? "Save Profile Changes" : "Submit Citizen Profile")}
                  </>
                )}
              </button>
            )}
          </div>
        </section>
      </div>
    </PortalShell>
  );
}

function ReviewCard({ title, onEdit, children }) {
  const { tr } = useLanguage();
  return (
    <div className="rounded-xl border border-slate-200 bg-slate-50 p-4">
      <div className="mb-2 flex items-center justify-between">
        <h3 className="text-sm font-semibold text-gov-navy">{title}</h3>
        <button
          type="button"
          onClick={onEdit}
          className="inline-flex items-center gap-1 text-xs font-semibold text-gov-teal hover:underline"
        >
          <Pencil className="h-3 w-3" aria-hidden="true" /> {tr("Edit")} </button>
      </div>
      <div className="space-y-1 text-xs text-slate-700">{children}</div>
    </div>
  );
}
