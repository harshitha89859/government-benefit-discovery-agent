import { useCallback, useEffect, useState } from "react";
import { Bell, CheckCheck, ExternalLink, Loader2 } from "lucide-react";
import { Link } from "react-router-dom";
import AlertBanner from "../components/AlertBanner";
import PortalShell from "../components/PortalShell";
import { extractApiErrorMessage } from "../services/api";
import { notificationService } from "../services/notificationService";
import { useLanguage } from "../context/LanguageContext";

export default function NotificationsPage() {
  const { tr } = useLanguage();
  const [notifications, setNotifications] = useState([]);
  const [unreadCount, setUnreadCount] = useState(0);
  const [unreadOnly, setUnreadOnly] = useState(false);

  const [isLoading, setIsLoading] = useState(true);
  const [isMarkingAll, setIsMarkingAll] = useState(false);
  const [errorMsg, setErrorMsg] = useState("");
  const [successMsg, setSuccessMsg] = useState("");

  const loadNotifications = useCallback(async () => {
    setIsLoading(true);
    setErrorMsg("");
    try {
      const data = await notificationService.listNotifications(unreadOnly);
      setNotifications(data.items || []);
      setUnreadCount(data.unread_count || 0);
    } catch (error) {
      setErrorMsg(extractApiErrorMessage(error, tr("Unable to load notifications.")));
    } finally {
      setIsLoading(false);
    }
  }, [unreadOnly]);

  useEffect(() => {
    loadNotifications();
  }, [loadNotifications]);

  async function handleMarkRead(notificationId) {
    setErrorMsg("");
    try {
      await notificationService.markAsRead(notificationId);
      await loadNotifications();
    } catch (error) {
      setErrorMsg(extractApiErrorMessage(error, tr("Unable to mark notification as read.")));
    }
  }

  async function handleMarkAllRead() {
    setIsMarkingAll(true);
    setErrorMsg("");
    try {
      const res = await notificationService.markAllRead();
      setSuccessMsg(res.message || "All notifications marked as read.");
      await loadNotifications();
    } catch (error) {
      setErrorMsg(extractApiErrorMessage(error, tr("Unable to mark notifications as read.")));
    } finally {
      setIsMarkingAll(false);
    }
  }

  return (
    <PortalShell>
      <div className="mx-auto max-w-5xl space-y-6">
        <section className="rounded-2xl bg-gradient-to-r from-gov-navy via-gov-blue to-gov-slate p-6 text-white shadow-md">
          <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
            <div>
              <span className="inline-flex items-center gap-1.5 rounded-full bg-gov-teal/20 px-3 py-1 text-xs font-semibold text-teal-200 ring-1 ring-teal-300/30">
                <Bell className="h-3.5 w-3.5" aria-hidden="true" /> {tr("Notification Center")} </span>
              <h1 className="mt-2.5 text-2xl font-bold tracking-tight"> {tr("Application Alerts & History")} </h1>
              <p className="mt-1 text-sm text-slate-200"> {tr("Notifications generated from real status changes, additional information requests, and verified updates.")} </p>
            </div>

            <div className="rounded-xl bg-white/10 px-4 py-3 text-right ring-1 ring-white/15">
              <p className="text-[11px] uppercase tracking-wider text-teal-200">{tr("Unread")}</p>
              <p className="text-2xl font-bold">{unreadCount}</p>
            </div>
          </div>
        </section>

        <AlertBanner variant="error" message={errorMsg} onDismiss={() => setErrorMsg("")} />
        <AlertBanner variant="success" message={successMsg} onDismiss={() => setSuccessMsg("")} />

        <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl bg-white p-4 shadow-sm ring-1 ring-slate-200">
          <div className="flex gap-2">
            <button
              type="button"
              onClick={() => setUnreadOnly(false)}
              className={`rounded-full px-3.5 py-1.5 text-xs font-semibold ${
                !unreadOnly ? "bg-gov-navy text-white" : "bg-slate-100 text-slate-700"
              }`}
            > {tr("All Notifications")} </button>
            <button
              type="button"
              onClick={() => setUnreadOnly(true)}
              className={`rounded-full px-3.5 py-1.5 text-xs font-semibold ${
                unreadOnly ? "bg-gov-navy text-white" : "bg-slate-100 text-slate-700"
              }`}
            > {tr("Unread Only (")}{unreadCount})
            </button>
          </div>

          <button
            type="button"
            onClick={handleMarkAllRead}
            disabled={isMarkingAll || unreadCount === 0}
            className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 px-3.5 py-1.5 text-xs font-semibold text-gov-navy hover:bg-slate-50 disabled:opacity-50"
          >
            <CheckCheck className="h-3.5 w-3.5 text-gov-teal" aria-hidden="true" /> {tr("Mark All as Read")} </button>
        </div>

        {isLoading ? (
          <div className="flex justify-center rounded-xl bg-white p-12 shadow-sm ring-1 ring-slate-200">
            <Loader2 className="h-7 w-7 animate-spin text-gov-teal" aria-hidden="true" />
          </div>
        ) : notifications.length === 0 ? (
          <section className="rounded-2xl bg-white p-10 text-center shadow-sm ring-1 ring-slate-200">
            <Bell className="mx-auto h-10 w-10 text-slate-400" aria-hidden="true" />
            <h2 className="mt-3 text-base font-semibold text-gov-navy">
              {tr(unreadOnly ? "No Unread Notifications" : "No Notifications Yet")}
            </h2>
            <p className="mt-1 text-sm text-slate-600"> {tr("Status updates and additional information requests for your tracked applications will appear here.")} </p>
          </section>
        ) : (
          <ul className="space-y-3">
            {notifications.map((n) => (
              <li
                key={n.id}
                className={`rounded-xl border p-4 shadow-sm transition ${
                  n.is_read
                    ? "border-slate-200 bg-white"
                    : "border-gov-teal/40 bg-teal-50/40"
                }`}
              >
                <div className="flex flex-col justify-between gap-3 sm:flex-row sm:items-start">
                  <div className="space-y-1">
                    <div className="flex flex-wrap items-center gap-2">
                      {!n.is_read && (
                        <span className="h-2 w-2 rounded-full bg-gov-teal" aria-label={tr("Unread")} />
                      )}
                      <h3 className="text-sm font-bold text-gov-navy">{n.title}</h3>
                      <span className="rounded-full bg-slate-100 px-2 py-0.5 text-[10px] font-semibold text-slate-600">
                        {n.notification_type}
                      </span>
                    </div>
                    <p className="text-xs text-slate-700">{n.message}</p>
                    <p className="text-[11px] text-slate-500">
                      {n.tracking_reference ? `Ref: ${n.tracking_reference} • ` : ""}
                      {new Date(n.created_at).toLocaleString()}
                    </p>
                  </div>

                  <div className="flex flex-wrap items-center gap-2 shrink-0">
                    <Link
                      to={`/tracking/${n.application_id}`}
                      className="inline-flex items-center gap-1 rounded-lg bg-gov-navy px-3 py-1.5 text-xs font-semibold text-white hover:bg-gov-blue"
                    >
                      <ExternalLink className="h-3 w-3" aria-hidden="true" /> {tr("Open Application")} </Link>
                    {!n.is_read && (
                      <button
                        type="button"
                        onClick={() => handleMarkRead(n.id)}
                        className="rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-xs font-semibold text-slate-700 hover:bg-slate-50"
                      > {tr("Mark as Read")} </button>
                    )}
                  </div>
                </div>
              </li>
            ))}
          </ul>
        )}
      </div>
    </PortalShell>
  );
}
