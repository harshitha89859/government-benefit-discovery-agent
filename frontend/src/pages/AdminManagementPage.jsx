import { useCallback, useEffect, useState } from "react";
import {
  Activity,
  CheckCircle2,
  Database,
  FileCheck,
  Loader2,
  RefreshCw,
  Search,
  Settings2,
  ShieldAlert,
  ShieldCheck,
  Users,
} from "lucide-react";
import { Link } from "react-router-dom";
import AlertBanner from "../components/AlertBanner";
import PortalShell from "../components/PortalShell";
import { useAuth } from "../context/AuthContext";
import { adminService } from "../services/adminService";
import { extractApiErrorMessage } from "../services/api";
import { useLanguage } from "../context/LanguageContext";

const TABS = [
  { id: "overview", label: "Overview & Queues", icon: Settings2 },
  { id: "users", label: "User & Role Management", icon: Users },
  { id: "schemes", label: "Schemes & Catalog Governance", icon: Database },
];

export default function AdminManagementPage() {
  const { tr } = useLanguage();
  const { user } = useAuth();
  const isAdmin = user?.role === "admin";

  const [activeTab, setActiveTab] = useState("overview");
  const [stats, setStats] = useState(null);

  const [users, setUsers] = useState([]);
  const [userSearch, setUserSearch] = useState("");
  const [roleFilter, setRoleFilter] = useState("");

  const [schemes, setSchemes] = useState([]);
  const [schemeSearch, setSchemeSearch] = useState("");
  const [schemeStatusFilter, setSchemeStatusFilter] = useState("");

  const [isLoading, setIsLoading] = useState(true);
  const [busyId, setBusyId] = useState("");
  const [isIngesting, setIsIngesting] = useState(false);
  const [errorMsg, setErrorMsg] = useState("");
  const [successMsg, setSuccessMsg] = useState("");

  const loadAllAdminData = useCallback(async () => {
    if (!isAdmin) {
      setIsLoading(false);
      return;
    }
    setIsLoading(true);
    setErrorMsg("");
    try {
      const userParams = {};
      if (userSearch.trim()) userParams.search = userSearch.trim();
      if (roleFilter) userParams.role = roleFilter;

      const schemeParams = {};
      if (schemeSearch.trim()) schemeParams.search = schemeSearch.trim();
      if (schemeStatusFilter) schemeParams.verification_status = schemeStatusFilter;

      const [overviewRes, usersRes, schemesRes] = await Promise.all([
        adminService.getOverview(),
        adminService.listUsers(userParams),
        adminService.listSchemes(schemeParams),
      ]);
      setStats(overviewRes);
      setUsers(usersRes.items || []);
      setSchemes(schemesRes.items || []);
    } catch (error) {
      setErrorMsg(extractApiErrorMessage(error, tr("Unable to load admin management console.")));
    } finally {
      setIsLoading(false);
    }
  }, [isAdmin, userSearch, roleFilter, schemeSearch, schemeStatusFilter]);

  useEffect(() => {
    loadAllAdminData();
  }, [loadAllAdminData]);

  async function handleToggleUserRole(target) {
    const nextRole = target.role === "admin" ? "user" : "admin";
    setBusyId(target.id);
    setErrorMsg("");
    setSuccessMsg("");
    try {
      const updated = await adminService.updateUserAccess(target.id, { role: nextRole });
      setSuccessMsg(`Updated ${updated.email} role to '${updated.role}'.`);
      await loadAllAdminData();
    } catch (error) {
      setErrorMsg(extractApiErrorMessage(error, tr("Unable to update user role.")));
    } finally {
      setBusyId("");
    }
  }

  async function handleToggleUserActive(target) {
    setBusyId(target.id);
    setErrorMsg("");
    setSuccessMsg("");
    try {
      const updated = await adminService.updateUserAccess(target.id, {
        is_active: !target.is_active,
      });
      setSuccessMsg(
        `${updated.email} is now ${updated.is_active ? "Active" : "Inactive"}.`
      );
      await loadAllAdminData();
    } catch (error) {
      setErrorMsg(extractApiErrorMessage(error, tr("Unable to update user status.")));
    } finally {
      setBusyId("");
    }
  }

  async function handleVerifyScheme(scheme) {
    const nextStatus = scheme.verification_status === "verified" ? "needs_review" : "verified";
    setBusyId(scheme.id);
    setErrorMsg("");
    setSuccessMsg("");
    try {
      const updated = await adminService.updateScheme(scheme.id, {
        verification_status: nextStatus,
      });
      setSuccessMsg(
        `Updated '${updated.scheme_name}' verification status to '${updated.verification_status}'.`
      );
      await loadAllAdminData();
    } catch (error) {
      setErrorMsg(extractApiErrorMessage(error, tr("Unable to update scheme status.")));
    } finally {
      setBusyId("");
    }
  }

  async function handleToggleSchemeActive(scheme) {
    setBusyId(scheme.id);
    setErrorMsg("");
    setSuccessMsg("");
    try {
      const updated = await adminService.updateScheme(scheme.id, {
        is_active: !scheme.is_active,
      });
      setSuccessMsg(
        `'${updated.scheme_name}' is now ${updated.is_active ? "Active" : "Disabled"}.`
      );
      await loadAllAdminData();
    } catch (error) {
      setErrorMsg(extractApiErrorMessage(error, tr("Unable to update scheme activation.")));
    } finally {
      setBusyId("");
    }
  }

  async function handleTriggerIngestion() {
    setIsIngesting(true);
    setErrorMsg("");
    setSuccessMsg("");
    try {
      const res = await adminService.triggerCatalogIngestion();
      setSuccessMsg(
        `Catalog & RAG ingestion triggered (Job ID: ${res.id}, Status: ${res.status}).`
      );
    } catch (error) {
      setErrorMsg(extractApiErrorMessage(error, tr("Unable to trigger scheme catalog ingestion.")));
    } finally {
      setIsIngesting(false);
    }
  }

  return (
    <PortalShell>
      <div className="mx-auto max-w-6xl space-y-6">
        <section className="rounded-2xl bg-gradient-to-r from-gov-navy via-gov-blue to-gov-slate p-6 text-white shadow-md">
          <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
            <div>
              <span className="inline-flex items-center gap-1.5 rounded-full bg-gov-teal/20 px-3 py-1 text-xs font-semibold text-teal-200 ring-1 ring-teal-300/30">
                <ShieldCheck className="h-3.5 w-3.5" aria-hidden="true" /> {tr("Administration Console")} </span>
              <h1 className="mt-2.5 text-2xl font-bold tracking-tight">{tr("Admin Management")}</h1>
              <p className="mt-1 text-sm text-slate-200"> {tr("Central governance for user access, scheme catalog verification, document queues, and application tracking updates.")} </p>
            </div>

            {isAdmin && (
              <button
                type="button"
                onClick={loadAllAdminData}
                disabled={isLoading}
                className="inline-flex shrink-0 items-center gap-2 self-start rounded-lg border border-white/25 bg-white/10 px-4 py-2 text-xs font-semibold text-white hover:bg-white/20 sm:self-center"
              >
                <RefreshCw className={`h-3.5 w-3.5 ${isLoading ? "animate-spin" : ""}`} aria-hidden="true" /> {tr("Refresh Stats")} </button>
            )}
          </div>
        </section>

        {!isAdmin ? (
          <div className="flex items-start gap-3 rounded-xl border border-red-200 bg-red-50 p-6 text-sm text-red-800">
            <ShieldAlert className="mt-0.5 h-5 w-5 shrink-0" aria-hidden="true" />
            <div>
              <p className="font-bold">{tr("Administrator Access Required")}</p>
              <p className="mt-1"> {tr("You are signed in as a citizen account. Only users with role")}{" "}
                <code className="font-mono font-semibold">admin</code> {tr("can access Admin Management.")} </p>
            </div>
          </div>
        ) : (
          <>
            <AlertBanner variant="error" message={errorMsg} onDismiss={() => setErrorMsg("")} />
            <AlertBanner variant="success" message={successMsg} onDismiss={() => setSuccessMsg("")} />

            {/* Tabs */}
            <div className="flex flex-wrap gap-2 border-b border-slate-200 pb-3">
              {TABS.map((tab) => {
                const Icon = tab.icon;
                return (
                  <button
                    key={tab.id}
                    type="button"
                    onClick={() => setActiveTab(tab.id)}
                    className={`inline-flex items-center gap-2 rounded-lg px-4 py-2 text-xs font-semibold transition ${
                      activeTab === tab.id
                        ? "bg-gov-navy text-white shadow-sm"
                        : "bg-white text-slate-700 ring-1 ring-slate-200 hover:bg-slate-50"
                    }`}
                  >
                    <Icon className="h-3.5 w-3.5" aria-hidden="true" />
                    {tr(tab.label)}
                  </button>
                );
              })}
            </div>

            {isLoading && !stats ? (
              <div className="flex justify-center rounded-xl bg-white p-12 shadow-sm ring-1 ring-slate-200">
                <Loader2 className="h-7 w-7 animate-spin text-gov-teal" aria-hidden="true" />
              </div>
            ) : (
              <>
                {activeTab === "overview" && stats && (
                  <div className="space-y-6">
                    <div className="grid grid-cols-2 gap-4 sm:grid-cols-4">
                      <div className="rounded-xl bg-white p-4 shadow-sm ring-1 ring-slate-200">
                        <p className="text-xs font-medium text-slate-500">{tr("Registered Users")}</p>
                        <p className="mt-1 text-2xl font-bold text-gov-navy">{stats.total_users}</p>
                        <p className="mt-0.5 text-[11px] text-slate-500">
                          {stats.active_users} {tr("active •")} {stats.admin_users} {tr("admin(s)")} </p>
                      </div>
                      <div className="rounded-xl bg-white p-4 shadow-sm ring-1 ring-slate-200">
                        <p className="text-xs font-medium text-slate-500">{tr("Scheme Catalog")}</p>
                        <p className="mt-1 text-2xl font-bold text-gov-navy">{stats.total_schemes}</p>
                        <p className="mt-0.5 text-[11px] text-amber-700">
                          {stats.schemes_needing_review} {tr("needing review")} </p>
                      </div>
                      <div className="rounded-xl bg-white p-4 shadow-sm ring-1 ring-slate-200">
                        <p className="text-xs font-medium text-slate-500">{tr("Document Queue")}</p>
                        <p className="mt-1 text-2xl font-bold text-amber-600">
                          {stats.pending_documents}
                        </p>
                        <p className="mt-0.5 text-[11px] text-slate-500">
                          {stats.verified_documents} {tr("verified of")} {stats.total_documents}
                        </p>
                      </div>
                      <div className="rounded-xl bg-white p-4 shadow-sm ring-1 ring-slate-200">
                        <p className="text-xs font-medium text-slate-500">{tr("Tracked Applications")}</p>
                        <p className="mt-1 text-2xl font-bold text-gov-teal">
                          {stats.tracked_applications}
                        </p>
                        <p className="mt-0.5 text-[11px] text-slate-500">
                          {stats.confirmed_applications} {tr("prepared •")} {stats.additional_info_requests_open} {tr("awaiting info")} </p>
                      </div>
                    </div>

                    <div className="grid gap-4 md:grid-cols-2">
                      <div className="flex flex-col justify-between rounded-xl bg-white p-5 shadow-sm ring-1 ring-slate-200 space-y-3">
                        <div>
                          <h2 className="flex items-center gap-2 text-base font-bold text-gov-navy">
                            <FileCheck className="h-5 w-5 text-gov-teal" aria-hidden="true" /> {tr("Citizen Document Verification Queue")} </h2>
                          <p className="mt-1 text-xs text-slate-600"> {tr("Preview uploaded Aadhaar, Income, Caste, and Educational certificates and approve or reject them with audit remarks.")} </p>
                        </div>
                        <Link
                          to="/admin/documents"
                          className="inline-flex w-fit items-center gap-1.5 rounded-lg bg-gov-navy px-4 py-2 text-xs font-semibold text-white hover:bg-gov-blue"
                        > {tr("Open Document Verification (")}{stats.pending_documents} {tr("Pending)")} </Link>
                      </div>

                      <div className="flex flex-col justify-between rounded-xl bg-white p-5 shadow-sm ring-1 ring-slate-200 space-y-3">
                        <div>
                          <h2 className="flex items-center gap-2 text-base font-bold text-gov-navy">
                            <Activity className="h-5 w-5 text-gov-teal" aria-hidden="true" /> {tr("Application Tracking Verification")} </h2>
                          <p className="mt-1 text-xs text-slate-600"> {tr("Issue administrator-verified application status updates and trigger Additional Information Required notifications.")} </p>
                        </div>
                        <Link
                          to="/admin/tracking"
                          className="inline-flex w-fit items-center gap-1.5 rounded-lg bg-gov-teal px-4 py-2 text-xs font-semibold text-white hover:bg-gov-tealDark"
                        > {tr("Open Tracking Management (")}{stats.tracked_applications} {tr("Tracked)")} </Link>
                      </div>
                    </div>
                  </div>
                )}

                {activeTab === "users" && (
                  <section className="rounded-xl bg-white p-5 shadow-sm ring-1 ring-slate-200 space-y-4">
                    <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
                      <div className="relative flex-1 max-w-md">
                        <Search className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-slate-400" aria-hidden="true" />
                        <input
                          type="search"
                          value={userSearch}
                          onChange={(e) => setUserSearch(e.target.value)}
                          placeholder={tr("Search users by name, email, or mobile...")}
                          aria-label={tr("Search users")}
                          className="w-full rounded-lg border border-slate-300 py-2 pl-9 pr-3 text-sm text-slate-900"
                        />
                      </div>
                      <select
                        value={roleFilter}
                        onChange={(e) => setRoleFilter(e.target.value)}
                        aria-label={tr("Filter users by role")}
                        className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-xs font-medium text-slate-700"
                      >
                        <option value="">{tr("All Roles")}</option>
                        <option value="user">{tr("Citizen (user)")}</option>
                        <option value="admin">{tr("Administrator (admin)")}</option>
                      </select>
                    </div>

                    <div className="overflow-x-auto">
                      <table className="min-w-full divide-y divide-slate-200 text-xs">
                        <thead className="bg-slate-50 text-left font-semibold text-slate-600">
                          <tr>
                            <th className="px-3 py-2.5">{tr("Name")}</th>
                            <th className="px-3 py-2.5">{tr("Email & Mobile")}</th>
                            <th className="px-3 py-2.5">{tr("Role")}</th>
                            <th className="px-3 py-2.5">{tr("Account")}</th>
                            <th className="px-3 py-2.5 text-right">{tr("Actions")}</th>
                          </tr>
                        </thead>
                        <tbody className="divide-y divide-slate-100">
                          {users.map((u) => {
                            const isSelf = u.id === user?.id;
                            return (
                              <tr key={u.id}>
                                <td className="px-3 py-3 font-semibold text-gov-navy">
                                  {u.full_name} {isSelf && "(You)"}
                                </td>
                                <td className="px-3 py-3 text-slate-600">
                                  <div>{u.email}</div>
                                  <div className="text-[11px] text-slate-400">{u.mobile_number}</div>
                                </td>
                                <td className="px-3 py-3">
                                  <span
                                    className={`rounded-full px-2.5 py-0.5 font-semibold ${
                                      u.role === "admin"
                                        ? "bg-indigo-50 text-indigo-700 ring-1 ring-indigo-200"
                                        : "bg-slate-100 text-slate-700"
                                    }`}
                                  >
                                    {u.role}
                                  </span>
                                </td>
                                <td className="px-3 py-3">
                                  <span
                                    className={`rounded-full px-2.5 py-0.5 font-semibold ${
                                      u.is_active
                                        ? "bg-emerald-50 text-emerald-700"
                                        : "bg-red-50 text-red-700"
                                    }`}
                                  >
                                    {u.is_active ? tr("Active") : tr("Inactive")}
                                  </span>
                                </td>
                                <td className="px-3 py-3 text-right space-x-2">
                                  <button
                                    type="button"
                                    disabled={isSelf || busyId === u.id}
                                    onClick={() => handleToggleUserRole(u)}
                                    className="rounded-lg border border-slate-300 px-2.5 py-1 font-semibold text-gov-navy hover:bg-slate-50 disabled:opacity-40"
                                  >
                                    {u.role === "admin" ? tr("Set Citizen") : tr("Make Admin")}
                                  </button>
                                  <button
                                    type="button"
                                    disabled={isSelf || busyId === u.id}
                                    onClick={() => handleToggleUserActive(u)}
                                    className="rounded-lg border border-slate-300 px-2.5 py-1 font-semibold text-slate-700 hover:bg-slate-50 disabled:opacity-40"
                                  >
                                    {u.is_active ? tr("Deactivate") : tr("Activate")}
                                  </button>
                                </td>
                              </tr>
                            );
                          })}
                        </tbody>
                      </table>
                    </div>
                  </section>
                )}

                {activeTab === "schemes" && (
                  <section className="rounded-xl bg-white p-5 shadow-sm ring-1 ring-slate-200 space-y-4">
                    <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
                      <div className="flex flex-1 gap-2 max-w-xl">
                        <input
                          type="search"
                          value={schemeSearch}
                          onChange={(e) => setSchemeSearch(e.target.value)}
                          placeholder={tr("Search scheme name, code, or department...")}
                          aria-label={tr("Search schemes")}
                          className="flex-1 rounded-lg border border-slate-300 px-3 py-2 text-sm text-slate-900"
                        />
                        <select
                          value={schemeStatusFilter}
                          onChange={(e) => setSchemeStatusFilter(e.target.value)}
                          aria-label={tr("Filter scheme verification")}
                          className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-xs font-medium text-slate-700"
                        >
                          <option value="">{tr("All Statuses")}</option>
                          <option value="verified">{tr("Verified")}</option>
                          <option value="needs_review">{tr("Needs Review")}</option>
                        </select>
                      </div>

                      <button
                        type="button"
                        onClick={handleTriggerIngestion}
                        disabled={isIngesting}
                        className="inline-flex items-center gap-1.5 rounded-lg bg-gov-teal px-4 py-2 text-xs font-semibold text-white hover:bg-gov-tealDark disabled:opacity-60"
                      >
                        {isIngesting ? (
                          <Loader2 className="h-3.5 w-3.5 animate-spin" aria-hidden="true" />
                        ) : (
                          <Database className="h-3.5 w-3.5" aria-hidden="true" />
                        )} {tr("Run Catalog & RAG Ingestion")} </button>
                    </div>

                    <div className="space-y-2.5">
                      {schemes.map((s) => (
                        <div
                          key={s.id}
                          className="flex flex-col justify-between gap-3 rounded-xl border border-slate-200 bg-slate-50/70 p-4 sm:flex-row sm:items-center text-xs"
                        >
                          <div className="space-y-1">
                            <div className="flex flex-wrap items-center gap-2">
                              <span className="font-bold text-gov-navy">{s.scheme_name}</span>
                              <span
                                className={`rounded-full px-2 py-0.5 text-[11px] font-semibold ${
                                  s.verification_status === "verified"
                                    ? "bg-emerald-50 text-emerald-700"
                                    : "bg-amber-50 text-amber-800"
                                }`}
                              >
                                {s.verification_status}
                              </span>
                              {!s.is_active && (
                                <span className="rounded-full bg-red-50 px-2 py-0.5 text-[11px] font-semibold text-red-700"> {tr("Disabled")} </span>
                              )}
                            </div>
                            <p className="text-slate-600">
                              {s.department} • {s.category} ({tr(s.applicable_state || "Central")})
                            </p>
                          </div>

                          <div className="flex flex-wrap gap-2 shrink-0">
                            <button
                              type="button"
                              disabled={busyId === s.id}
                              onClick={() => handleVerifyScheme(s)}
                              className="inline-flex items-center gap-1 rounded-lg bg-gov-navy px-3 py-1.5 font-semibold text-white hover:bg-gov-blue disabled:opacity-50"
                            >
                              <CheckCircle2 className="h-3.5 w-3.5" aria-hidden="true" />
                              {s.verification_status === "verified"
                                ? tr("Mark Needs Review")
                                : tr("Verify Scheme")}
                            </button>
                            <button
                              type="button"
                              disabled={busyId === s.id}
                              onClick={() => handleToggleSchemeActive(s)}
                              className="rounded-lg border border-slate-300 bg-white px-3 py-1.5 font-semibold text-slate-700 hover:bg-slate-100 disabled:opacity-50"
                            >
                              {s.is_active ? tr("Disable") : tr("Enable")}
                            </button>
                          </div>
                        </div>
                      ))}
                    </div>
                  </section>
                )}
              </>
            )}
          </>
        )}
      </div>
    </PortalShell>
  );
}
