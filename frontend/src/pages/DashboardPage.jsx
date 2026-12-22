import { useEffect, useState } from "react";
import {
  Briefcase,
  CheckCircle2,
  Clock,
  Edit3,
  GraduationCap,
  IndianRupee,
  Loader2,
  MapPin,
  PlusCircle,
  ShieldAlert,
  ShieldCheck,
  User,
  Users,
} from "lucide-react";
import { Link, useLocation } from "react-router-dom";
import AlertBanner from "../components/AlertBanner";
import FamilyMemberManager from "../components/FamilyMemberManager";
import PortalShell from "../components/PortalShell";
import { useAuth } from "../context/AuthContext";
import {
  EDUCATION_STATUS_OPTIONS,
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
import { useLanguage } from "../context/LanguageContext";

const SECTION_LABELS = [
  { key: "personal", label: "Personal Information" },
  { key: "location", label: "Location Information" },
  { key: "education", label: "Education Information" },
  { key: "occupation", label: "Occupation Information" },
  { key: "income", label: "Income Information" },
  { key: "family", label: "Family Information" },
];

export default function DashboardPage() {
  const { tr } = useLanguage();
  const { user } = useAuth();
  const location = useLocation();

  const [profile, setProfile] = useState(null);
  const [completion, setCompletion] = useState(null);
  const [isLoading, setIsLoading] = useState(true);
  const [errorMsg, setErrorMsg] = useState("");
  const [bannerMessage, setBannerMessage] = useState(
    location.state?.profileSavedMessage || ""
  );

  async function loadDashboardData() {
    setIsLoading(true);
    setErrorMsg("");
    try {
      const [profileData, completionData] = await Promise.all([
        profileService.getMyProfile(),
        profileService.getCompletion(),
      ]);
      setProfile(profileData);
      setCompletion(completionData);
    } catch (error) {
      setErrorMsg(extractApiErrorMessage(error, tr("Unable to load profile dashboard.")));
    } finally {
      setIsLoading(false);
    }
  }

  useEffect(() => {
    loadDashboardData();
  }, []);

  const percentage = completion?.percentage ?? profile?.completion?.percentage ?? 0;
  const sectionStates = completion?.sections ?? profile?.completion?.sections ?? {};

  return (
    <PortalShell>
      <div className="mx-auto max-w-5xl space-y-6">
        {/* Welcome Banner */}
        <section className="rounded-2xl bg-gradient-to-r from-gov-navy via-gov-blue to-gov-slate p-6 text-white shadow-md sm:p-8">
          <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
            <div>
              <span className="inline-flex items-center gap-1.5 rounded-full bg-gov-teal/20 px-3 py-1 text-xs font-semibold text-teal-200 ring-1 ring-teal-300/30">
                <ShieldCheck className="h-3.5 w-3.5" aria-hidden="true" /> {tr("Citizen Profile Dashboard")} </span>
              <h1 className="mt-3 text-2xl font-bold tracking-tight sm:text-3xl"> {tr("Welcome,")} {profile?.personal?.full_name || user?.full_name || tr("Citizen")}
              </h1>
              <p className="mt-1.5 text-sm text-slate-200"> {tr("Manage your personal, location, education, occupation, income, and family profile to prepare for AI-guided scheme discovery and eligibility checks.")} </p>
            </div>

            <Link
              to="/profile/edit"
              className="inline-flex shrink-0 items-center justify-center gap-2 self-start rounded-lg bg-gov-teal px-4 py-2.5 text-sm font-semibold text-white shadow-sm transition hover:bg-gov-tealDark sm:self-center"
            >
              {profile ? (
                <>
                  <Edit3 className="h-4 w-4" aria-hidden="true" /> {tr("Edit Profile")} </>
              ) : (
                <>
                  <PlusCircle className="h-4 w-4" aria-hidden="true" /> {tr("Complete Profile")} </>
              )}
            </Link>
          </div>
        </section>

        <AlertBanner
          variant="success"
          message={bannerMessage}
          onDismiss={() => setBannerMessage("")}
        />
        <AlertBanner variant="error" message={errorMsg} onDismiss={() => setErrorMsg("")} />

        {isLoading ? (
          <div className="flex flex-col items-center justify-center rounded-xl bg-white p-12 shadow-sm ring-1 ring-slate-200">
            <Loader2 className="h-7 w-7 animate-spin text-gov-teal" aria-hidden="true" />
            <p className="mt-3 text-sm text-slate-600">{tr("Loading your citizen profile...")}</p>
          </div>
        ) : (
          <>
            {/* Profile Completion Card */}
            <section className="rounded-xl bg-white p-6 shadow-sm ring-1 ring-slate-200">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div>
                  <h2 className="text-lg font-semibold text-gov-navy">{tr("Profile Completion")}</h2>
                  <p className="text-xs text-slate-500"> {tr("Optional or undisclosed items never penalize your completion progress.")} </p>
                </div>
                <span className="rounded-full bg-teal-50 px-3.5 py-1 text-sm font-bold text-gov-tealDark ring-1 ring-teal-200">
                  {percentage}{tr("% Complete")} </span>
              </div>

              <div
                className="mt-4 h-3 w-full overflow-hidden rounded-full bg-slate-100"
                role="progressbar"
                aria-valuenow={percentage}
                aria-valuemin={0}
                aria-valuemax={100}
              >
                <div
                  className="h-full rounded-full bg-gov-teal transition-all duration-300"
                  style={{ width: `${percentage}%` }}
                />
              </div>

              <div className="mt-5 grid gap-2.5 sm:grid-cols-2 lg:grid-cols-3">
                {SECTION_LABELS.map((sec) => {
                  const status = sectionStates[sec.key] || "pending";
                  const isDone = status === "completed";
                  const isOptional = status === "optional";
                  return (
                    <div
                      key={sec.key}
                      className="flex items-center justify-between rounded-lg border border-slate-200 bg-slate-50/70 px-3 py-2 text-xs"
                    >
                      <span className="font-medium text-slate-700">{tr(sec.label)}</span>
                      <span
                        className={`inline-flex items-center gap-1 rounded-full px-2 py-0.5 font-semibold capitalize ${
                          isDone
                            ? "bg-teal-50 text-gov-tealDark"
                            : isOptional
                            ? "bg-slate-200 text-slate-700"
                            : "bg-amber-50 text-amber-800"
                        }`}
                      >
                        {isDone ? (
                          <CheckCircle2 className="h-3 w-3" aria-hidden="true" />
                        ) : (
                          <Clock className="h-3 w-3" aria-hidden="true" />
                        )}
                        {tr(status)}
                      </span>
                    </div>
                  );
                })}
              </div>
            </section>

            {!profile ? (
              <section className="rounded-2xl border border-dashed border-slate-300 bg-white p-8 text-center shadow-sm">
                <User className="mx-auto h-10 w-10 text-gov-teal" aria-hidden="true" />
                <h2 className="mt-3 text-xl font-bold text-gov-navy"> {tr("No Citizen Profile Created Yet")} </h2>
                <p className="mx-auto mt-2 max-w-lg text-sm text-slate-600">
                  {tr("Your account is active. Fill out the 7-step Citizen Profile Form to record your personal, location, education, occupation, income, and optional family details.")}{" "}
                  {user?.email ? `(${user.email})` : ""}
                </p>
                <Link
                  to="/profile/edit"
                  className="mt-5 inline-flex items-center gap-2 rounded-lg bg-gov-navy px-5 py-2.5 text-sm font-semibold text-white shadow-sm hover:bg-gov-blue"
                >
                  <PlusCircle className="h-4 w-4" aria-hidden="true" /> {tr("Start Citizen Profile Setup")} </Link>
              </section>
            ) : (
              <>
                <div className="grid gap-6 lg:grid-cols-2">
                  {/* Personal Summary */}
                  <SummaryCard title={tr("Personal Information")} icon={User}>
                    <SummaryRow label={tr("Full Name")} value={profile.personal.full_name} />
                    <SummaryRow
                      label={tr("Email")}
                      value={profile.personal.email}
                      badge={
                        profile.personal.email_verified ? (
                          <VerifiedBadge verified text="Verified" />
                        ) : (
                          <VerifiedBadge verified text="Registered" />
                        )
                      }
                    />
                    <SummaryRow label={tr("Mobile Number")} value={profile.personal.mobile_number} />
                    <SummaryRow
                      label={tr("Date of Birth & Age")}
                      value={`${profile.personal.date_of_birth} (${profile.personal.age} yrs)`}
                    />
                    <SummaryRow
                      label={tr("Gender")}
                      value={tr(formatOptionLabel(GENDER_OPTIONS, profile.personal.gender))}
                    />
                    <SummaryRow
                      label={tr("Marital Status")}
                      value={tr(
                        formatOptionLabel(
                          MARITAL_STATUS_OPTIONS,
                          profile.personal.marital_status
                        )
                      )}
                    />
                  </SummaryCard>

                  {/* Location Summary */}
                  <SummaryCard title={tr("Location Information")} icon={MapPin}>
                    <SummaryRow label={tr("State")} value={profile.location.state} />
                    <SummaryRow label={tr("District")} value={profile.location.district} />
                    <SummaryRow
                      label={tr("Mandal / Taluk")}
                      value={profile.location.mandal || tr("Not provided")}
                    />
                    <SummaryRow
                      label={tr("Village / City")}
                      value={profile.location.village_or_city || tr("Not provided")}
                    />
                    <SummaryRow label={tr("PIN Code")} value={profile.location.pincode} />
                    <SummaryRow
                      label={tr("Address")}
                      value={profile.location.residential_address || tr("Not provided")}
                    />
                  </SummaryCard>

                  {/* Education Summary */}
                  <SummaryCard title={tr("Education Information")} icon={GraduationCap}>
                    <SummaryRow
                      label={tr("Highest Qualification")}
                      value={tr(
                        formatOptionLabel(
                          QUALIFICATION_OPTIONS,
                          profile.education.highest_qualification
                        )
                      )}
                    />
                    <SummaryRow
                      label={tr("Education Status")}
                      value={tr(
                        formatOptionLabel(
                          EDUCATION_STATUS_OPTIONS,
                          profile.education.current_education_status
                        )
                      )}
                    />
                    <SummaryRow
                      label={tr("Currently Studying")}
                      value={
                        profile.education.currently_studying === true
                          ? tr("Yes")
                          : profile.education.currently_studying === false
                          ? tr("No")
                          : tr("Not specified")
                      }
                    />
                    <SummaryRow
                      label={tr("Course / Degree")}
                      value={profile.education.course_name || tr("Not provided")}
                    />
                    <SummaryRow
                      label={tr("Institution")}
                      value={profile.education.institution_name || tr("Not provided")}
                    />
                    <SummaryRow
                      label={tr("Completion Year")}
                      value={profile.education.completion_year || tr("Not provided")}
                    />
                  </SummaryCard>

                  {/* Occupation & Income Summary */}
                  <div className="space-y-6">
                    <SummaryCard title={tr("Occupation Information")} icon={Briefcase}>
                      <SummaryRow
                        label={tr("Category")}
                        value={tr(
                          formatOptionLabel(
                            OCCUPATION_CATEGORY_OPTIONS,
                            profile.occupation.occupation_category
                          )
                        )}
                      />
                      <SummaryRow
                        label={tr("Occupation")}
                        value={profile.occupation.occupation || tr("Not provided")}
                      />
                      <SummaryRow
                        label={tr("Employment Status")}
                        value={tr(
                          formatOptionLabel(
                            EMPLOYMENT_STATUS_OPTIONS,
                            profile.occupation.employment_status
                          )
                        )}
                      />
                      <SummaryRow
                        label={tr("Organization")}
                        value={profile.occupation.organization_name || tr("Not applicable / provided")}
                      />
                      <SummaryRow
                        label={tr("Monthly Income")}
                        value={tr(formatINR(profile.occupation.monthly_income))}
                      />
                    </SummaryCard>

                    <SummaryCard title={tr("Income Summary (INR)")} icon={IndianRupee}>
                      <SummaryRow
                        label={tr("Disclosure Preference")}
                        value={tr(
                          formatOptionLabel(
                            INCOME_DISCLOSURE_OPTIONS,
                            profile.income.income_disclosure_status
                          )
                        )}
                      />
                      <SummaryRow
                        label={tr("Annual Personal Income")}
                        value={tr(formatINR(profile.income.annual_personal_income))}
                      />
                      <SummaryRow
                        label={tr("Annual Family Income")}
                        value={tr(formatINR(profile.income.annual_family_income))}
                      />
                      <SummaryRow
                        label={tr("Income Source")}
                        value={tr(
                          formatOptionLabel(
                            INCOME_SOURCE_OPTIONS,
                            profile.income.income_source
                          )
                        )}
                      />
                      <SummaryRow
                        label={tr("Income Category")}
                        value={tr(
                          formatOptionLabel(
                            INCOME_CATEGORY_OPTIONS,
                            profile.income.income_category
                          )
                        )}
                      />
                    </SummaryCard>
                  </div>
                </div>

                {/* Family Management Section */}
                <section className="rounded-xl bg-white p-6 shadow-sm ring-1 ring-slate-200">
                  <div className="mb-4 flex flex-wrap items-center justify-between gap-2 border-b border-slate-100 pb-3">
                    <div className="flex items-center gap-2">
                      <Users className="h-5 w-5 text-gov-teal" aria-hidden="true" />
                      <h2 className="text-lg font-semibold text-gov-navy">{tr("Family Members")}</h2>
                    </div>
                    {profile.family?.declared_members_income_total !== null &&
                      profile.family?.declared_members_income_total !== undefined && (
                        <span className="rounded-full bg-slate-100 px-3 py-1 text-xs font-semibold text-gov-navy"> {tr("Declared Members Total:")}{" "}
                          {formatINR(profile.family.declared_members_income_total)}
                        </span>
                      )}
                  </div>

                  <FamilyMemberManager
                    members={profile.family?.members || []}
                    mode="live"
                    onMembersChange={(updatedFamily) => {
                      setProfile((prev) =>
                        prev ? { ...prev, family: updatedFamily } : prev
                      );
                      profileService.getCompletion().then(setCompletion).catch(() => {});
                    }}
                  />
                </section>
              </>
            )}
          </>
        )}
      </div>
    </PortalShell>
  );
}

function SummaryCard({ title, icon: Icon, children }) {
  const { tr } = useLanguage();
  return (
    <section className="rounded-xl bg-white p-6 shadow-sm ring-1 ring-slate-200">
      <div className="mb-3 flex items-center gap-2 border-b border-slate-100 pb-3">
        <Icon className="h-5 w-5 text-gov-teal" aria-hidden="true" />
        <h2 className="text-base font-semibold text-gov-navy">{title}</h2>
      </div>
      <dl className="divide-y divide-slate-100 text-sm">{children}</dl>
    </section>
  );
}

function SummaryRow({ label, value, badge = null }) {
  const { tr } = useLanguage();
  return (
    <div className="flex flex-wrap items-center justify-between gap-2 py-2.5">
      <dt className="text-slate-500">{label}</dt>
      <dd className="flex items-center gap-2 font-medium text-slate-900 text-right">
        <span>{value}</span>
        {badge}
      </dd>
    </div>
  );
}

function VerifiedBadge({ verified, text }) {
  const { tr } = useLanguage();
  return (
    <span
      className={`inline-flex items-center gap-1 rounded-full px-2 py-0.5 text-[11px] font-medium ${
        verified ? "bg-teal-50 text-gov-tealDark" : "bg-slate-100 text-slate-600"
      }`}
    >
      {verified ? (
        <ShieldCheck className="h-3 w-3" aria-hidden="true" />
      ) : (
        <ShieldAlert className="h-3 w-3" aria-hidden="true" />
      )}
      {tr(text)}
    </span>
  );
}
