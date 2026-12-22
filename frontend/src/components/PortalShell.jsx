import { useEffect, useState } from "react";
import {
  Activity,
  Bell,
  ClipboardCheck,
  Compass,
  FileCheck,
  FileSpreadsheet,
  FileText,
  LayoutDashboard,
  Loader2,
  LogOut,
  Menu,
  Send,
  Settings2,
  UserCheck,
  UserCircle,
  X,
} from "lucide-react";
import { NavLink, useNavigate } from "react-router-dom";
import { useAuth } from "../context/AuthContext";
import { useLanguage } from "../context/LanguageContext";
import { notificationService } from "../services/notificationService";
import { GovEmblem } from "./GovIllustration";
import LanguageSwitcher from "./LanguageSwitcher";

const NAV_LINKS = [
  { to: "/dashboard", label: "Profile Dashboard", icon: LayoutDashboard },
  { to: "/profile/edit", label: "Citizen Profile Form", icon: UserCheck },
  { to: "/discover", label: "Scheme Discovery", icon: Compass },
  { to: "/eligibility/history", label: "Eligibility History", icon: ClipboardCheck },
  { to: "/documents", label: "My Documents", icon: FileText },
  { to: "/applications", label: "Application Prep", icon: FileSpreadsheet },
  { to: "/submission", label: "Application Submission", icon: Send },
  { to: "/tracking", label: "Application Tracking", icon: Activity },
  { to: "/notifications", label: "Notifications", icon: Bell, showUnreadBadge: true },
];

export default function PortalShell({ children }) {
  const { user, logoutUser } = useAuth();
  const { t, tr } = useLanguage();
  const navigate = useNavigate();
  const [mobileNavOpen, setMobileNavOpen] = useState(false);
  const [isLoggingOut, setIsLoggingOut] = useState(false);
  const [unreadCount, setUnreadCount] = useState(0);

  useEffect(() => {
    let active = true;
    if (!user) return undefined;
    Promise.resolve(notificationService.getUnreadCount())
      .then((res) => {
        if (active && res && typeof res.unread_count === "number") {
          setUnreadCount(res.unread_count);
        }
      })
      .catch(() => {
        /* Ignore in test environments or transient offline state */
      });
    return () => {
      active = false;
    };
  }, [user]);

  async function handleLogout() {
    setIsLoggingOut(true);
    try {
      await logoutUser(() => navigate("/", { replace: true }));
    } finally {
      setIsLoggingOut(false);
    }
  }

  return (
    <div className="min-h-screen bg-gov-bg flex flex-col lg:flex-row">
      {/* Mobile Header */}
      <header className="flex items-center justify-between gap-2 bg-gov-navy px-4 py-3 text-white lg:hidden">
        <div className="flex min-w-0 items-center gap-2.5">
          <GovEmblem className="h-8 w-8 shrink-0 bg-white/10 text-teal-300 ring-white/20" />
          <span className="truncate text-sm font-semibold">{t.brandTitle}</span>
        </div>
        <button
          type="button"
          onClick={() => setMobileNavOpen((prev) => !prev)}
          className="rounded-lg p-1.5 text-slate-200 hover:bg-white/10"
          aria-label={tr("Toggle navigation menu")}
        >
          {mobileNavOpen ? <X className="h-5 w-5" /> : <Menu className="h-5 w-5" />}
        </button>
      </header>

      {/* Sidebar */}
      <aside
        className={`${
          mobileNavOpen ? "flex" : "hidden"
        } w-full flex-col justify-between bg-gov-navy text-white lg:flex lg:w-72 lg:shrink-0`}
      >
        <div>
          <div className="hidden items-center gap-3 border-b border-white/10 px-6 py-5 lg:flex">
            <GovEmblem className="h-10 w-10 bg-white/10 text-teal-300 ring-white/20" />
            <div>
              <p className="text-[11px] font-semibold uppercase tracking-wider text-teal-300">
                {t.sidebarPortalLabel}
              </p>
              <p className="text-sm font-bold leading-tight text-white">
                {t.brandTitle}
              </p>
            </div>
          </div>

          <nav className="space-y-1.5 px-4 py-5" aria-label={tr("Citizen portal navigation")}>
            {NAV_LINKS.map((item) => {
              const Icon = item.icon;
              return (
                <NavLink
                  key={item.to}
                  to={item.to}
                  onClick={() => setMobileNavOpen(false)}
                  className={({ isActive }) =>
                    `flex items-center gap-3 rounded-lg px-3.5 py-2.5 text-sm font-medium transition ${
                      isActive
                        ? "bg-gov-teal text-white shadow-sm"
                        : "text-slate-200 hover:bg-white/10"
                    }`
                  }
                >
                  <Icon className="h-4 w-4" aria-hidden="true" />
                  <span className="flex-1">{t.sidebarNav?.[item.to] || item.label}</span>
                  {item.showUnreadBadge && unreadCount > 0 && (
                    <span className="rounded-full bg-white px-2 py-0.5 text-[10px] font-bold text-gov-navy">
                      {unreadCount}
                    </span>
                  )}
                </NavLink>
              );
            })}
          </nav>
        </div>

        <div className="border-t border-white/10 p-4 space-y-3">
          {user?.role === "admin" && (
            <div className="space-y-1 rounded-xl border border-teal-400/35 bg-white/5 p-2.5">
              <p className="px-2 pb-1 text-[11px] font-semibold uppercase tracking-wider text-teal-300">
                {t.sidebarAdminTitle}
              </p>
              <NavLink
                to="/admin/management"
                onClick={() => setMobileNavOpen(false)}
                className={({ isActive }) =>
                  `flex items-center gap-3 rounded-lg px-3 py-2 text-xs font-medium transition ${
                    isActive
                      ? "bg-gov-teal text-white shadow-sm"
                      : "text-slate-200 hover:bg-white/10"
                  }`
                }
              >
                <Settings2 className="h-4 w-4" aria-hidden="true" />
                {t.sidebarAdminManagement}
              </NavLink>
              <NavLink
                to="/admin/documents"
                onClick={() => setMobileNavOpen(false)}
                className={({ isActive }) =>
                  `flex items-center gap-3 rounded-lg px-3 py-2 text-xs font-medium transition ${
                    isActive
                      ? "bg-gov-teal text-white shadow-sm"
                      : "text-slate-200 hover:bg-white/10"
                  }`
                }
              >
                <FileCheck className="h-4 w-4" aria-hidden="true" />
                {t.sidebarDocVerification}
              </NavLink>
              <NavLink
                to="/admin/tracking"
                onClick={() => setMobileNavOpen(false)}
                className={({ isActive }) =>
                  `flex items-center gap-3 rounded-lg px-3 py-2 text-xs font-medium transition ${
                    isActive
                      ? "bg-gov-teal text-white shadow-sm"
                      : "text-slate-200 hover:bg-white/10"
                  }`
                }
              >
                <Activity className="h-4 w-4" aria-hidden="true" />
                {t.sidebarTrackingManagement}
              </NavLink>
            </div>
          )}

          <div className="flex justify-center">
            <LanguageSwitcher compact dark />
          </div>

          <div className="flex items-center gap-3 rounded-lg bg-white/5 px-3 py-2.5">
            <UserCircle className="h-8 w-8 text-teal-300 shrink-0" aria-hidden="true" />
            <div className="min-w-0">
              <p className="truncate text-sm font-semibold text-white">{user?.full_name}</p>
              <p className="truncate text-xs text-slate-300">{user?.email}</p>
            </div>
          </div>
          <button
            type="button"
            onClick={handleLogout}
            disabled={isLoggingOut}
            className="inline-flex w-full items-center justify-center gap-2 rounded-lg border border-white/20 bg-white/10 px-4 py-2 text-sm font-medium text-white transition hover:bg-white/20 disabled:opacity-60"
          >
            {isLoggingOut ? (
              <Loader2 className="h-4 w-4 animate-spin" aria-hidden="true" />
            ) : (
              <LogOut className="h-4 w-4" aria-hidden="true" />
            )}
            {t.sidebarLogout}
          </button>
        </div>
      </aside>

      {/* Main Content */}
      <div className="flex flex-1 flex-col min-w-0">
        <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-200/80 bg-white/95 px-5 py-2.5 sm:px-8 lg:px-10">
          <p className="text-xs font-semibold text-slate-600">{t.brandSubtitle}</p>
          <LanguageSwitcher />
        </div>
        <main className="flex-1 p-5 sm:p-8 lg:p-10">{children}</main>
      </div>
    </div>
  );
}
