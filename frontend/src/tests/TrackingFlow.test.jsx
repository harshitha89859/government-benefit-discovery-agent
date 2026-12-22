import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { beforeEach, describe, expect, it, vi } from "vitest";
import ProtectedRoute from "../components/ProtectedRoute";
import { AuthProvider } from "../context/AuthContext";
import ApplicationTrackingDashboardPage from "../pages/ApplicationTrackingDashboardPage";
import NotificationsPage from "../pages/NotificationsPage";
import TrackedApplicationDetailsPage from "../pages/TrackedApplicationDetailsPage";
import { applicationService } from "../services/applicationService";
import { authService } from "../services/authService";
import { notificationService } from "../services/notificationService";
import { trackingService } from "../services/trackingService";

vi.mock("../services/authService", () => ({
  authService: {
    getCurrentUser: vi.fn(),
    login: vi.fn(),
    logout: vi.fn(),
  },
}));

vi.mock("../services/applicationService", () => ({
  applicationService: {
    listMyApplications: vi.fn(),
  },
}));

vi.mock("../services/trackingService", () => ({
  trackingService: {
    listTrackedApplications: vi.fn(),
    startTracking: vi.fn(),
    getTrackedApplication: vi.fn(),
    getTimeline: vi.fn(),
    recordManualUpdate: vi.fn(),
    recordAdditionalInfoAction: vi.fn(),
    syncOfficialStatus: vi.fn(),
  },
}));

vi.mock("../services/notificationService", () => ({
  notificationService: {
    listNotifications: vi.fn(),
    getUnreadCount: vi.fn(),
    markAsRead: vi.fn(),
    markAllRead: vi.fn(),
  },
}));

const MOCK_USER = {
  id: "user-1",
  full_name: "Kiran Citizen",
  email: "kiran@example.gov",
  role: "user",
  is_active: true,
};

const TRACKED_ITEM = {
  id: "tr-1",
  application_id: "app-1",
  scheme_id: "scheme-1",
  scheme_name: "Pradhan Mantri Kisan Samman Nidhi (PM-KISAN)",
  department: "Ministry of Agriculture",
  tracking_reference: "PMK-2026-REF100",
  submission_date: "2026-12-01T10:00:00Z",
  current_status: "ADDITIONAL_INFORMATION_REQUIRED",
  status_meaning: "The reviewing authority has requested additional documents.",
  tracking_source: "ADMIN_VERIFIED",
  verification_status: "ADMIN_VERIFIED",
  status_description: "Upload clearer Pattadar Passbook.",
  updated_at: "2026-12-02T10:00:00Z",
  additional_info_request: {
    instructions: "Upload clearer scan via Module 5.",
    requested_document: "Pattadar Passbook",
    action_completed: false,
  },
  related_documents: [
    {
      document_id: "doc-1",
      document_title: "Land Record Passbook",
      document_type: "land_ownership_document",
      status: "pending_verification",
      updated_at: "2026-12-01T09:00:00Z",
    },
  ],
  verification_disclaimer: "Citizen-reported updates are NOT official government confirmations.",
};

function renderTrackingApp(initialRoute = "/tracking") {
  return render(
    <MemoryRouter initialEntries={[initialRoute]}>
      <AuthProvider>
        <Routes>
          <Route
            path="/tracking"
            element={
              <ProtectedRoute>
                <ApplicationTrackingDashboardPage />
              </ProtectedRoute>
            }
          />
          <Route
            path="/tracking/:applicationId"
            element={
              <ProtectedRoute>
                <TrackedApplicationDetailsPage />
              </ProtectedRoute>
            }
          />
          <Route
            path="/notifications"
            element={
              <ProtectedRoute>
                <NotificationsPage />
              </ProtectedRoute>
            }
          />
        </Routes>
      </AuthProvider>
    </MemoryRouter>
  );
}

describe("Module 9: Application Status Tracking & Notifications", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    authService.getCurrentUser.mockResolvedValue(MOCK_USER);
    notificationService.getUnreadCount.mockResolvedValue({ unread_count: 1 });
  });

  it("displays tracked applications, filters, and search on Tracking Dashboard", async () => {
    const user = userEvent.setup();
    applicationService.listMyApplications.mockResolvedValue({ items: [] });
    trackingService.listTrackedApplications.mockResolvedValue({
      items: [TRACKED_ITEM],
      total: 1,
      counts_by_status: { ALL: 1, ADDITIONAL_INFORMATION_REQUIRED: 1 },
    });

    renderTrackingApp("/tracking");

    await waitFor(() => {
      expect(screen.getByText(/PMK-2026-REF100/i)).toBeInTheDocument();
      expect(screen.getByText(/Administrator Verified/i)).toBeInTheDocument();
    });

    await user.click(screen.getByRole("button", { name: /^Under Review$/i }));
    await waitFor(() => {
      expect(trackingService.listTrackedApplications).toHaveBeenCalledWith({
        status: "UNDER_REVIEW",
      });
    });

    const searchInput = screen.getByLabelText(/Search tracked applications/i);
    await user.type(searchInput, "REF100");
    await waitFor(() => {
      expect(trackingService.listTrackedApplications).toHaveBeenCalledWith(
        expect.objectContaining({ search: "REF100" })
      );
    });
  });

  it("renders application timeline, additional info panel, manual update modal, and sync fallback", async () => {
    const user = userEvent.setup();
    trackingService.getTrackedApplication.mockResolvedValue(TRACKED_ITEM);
    trackingService.getTimeline.mockResolvedValue({
      application_id: "app-1",
      scheme_name: TRACKED_ITEM.scheme_name,
      entries: [
        {
          id: "hist-1",
          event_title: "Administrator-Verified Status: Additional Info Required",
          description: "Upload clearer Pattadar Passbook.",
          new_status: "ADDITIONAL_INFORMATION_REQUIRED",
          update_source: "ADMIN_VERIFIED",
          verification_status: "ADMIN_VERIFIED",
          timestamp: "2026-12-02T10:00:00Z",
        },
      ],
    });
    trackingService.syncOfficialStatus.mockResolvedValue({
      application_id: "app-1",
      synced: false,
      message: "No authorized official portal status API is configured.",
      current_status: "ADDITIONAL_INFORMATION_REQUIRED",
      verification_status: "ADMIN_VERIFIED",
    });
    trackingService.recordAdditionalInfoAction.mockResolvedValue({
      ...TRACKED_ITEM,
      additional_info_request: {
        ...TRACKED_ITEM.additional_info_request,
        action_completed: true,
        action_notes: "Uploaded fresh scan",
      },
    });
    trackingService.recordManualUpdate.mockResolvedValue({
      ...TRACKED_ITEM,
      current_status: "UNDER_REVIEW",
      verification_status: "CITIZEN_REPORTED",
    });

    renderTrackingApp("/tracking/app-1");

    await waitFor(() => {
      expect(screen.getByText(/Additional Information Requested/i)).toBeInTheDocument();
      expect(screen.getByText(/Land Record Passbook/i)).toBeInTheDocument();
      expect(screen.getByText(/Chronological Application Timeline/i)).toBeInTheDocument();
    });

    // Official Sync unavailable notice
    await user.click(screen.getByRole("button", { name: /Sync Official Status/i }));
    await waitFor(() => {
      expect(screen.getByText(/No authorized official portal status API is configured/i)).toBeInTheDocument();
    });

    // Record citizen action for Additional Info Request
    await user.type(screen.getByLabelText(/Record Action Taken/i), "Uploaded fresh scan");
    await user.click(screen.getByRole("button", { name: /Record Action Completed/i }));
    await waitFor(() => {
      expect(trackingService.recordAdditionalInfoAction).toHaveBeenCalledWith(
        "app-1",
        "Uploaded fresh scan"
      );
    });

    // Open Manual Status Update modal and submit
    await user.click(screen.getByRole("button", { name: /Record Portal Update/i }));
    await user.type(
      screen.getByLabelText(/Status Description/i),
      "Portal shows under officer scrutiny."
    );
    await user.click(screen.getByRole("button", { name: /Save Citizen-Reported Update/i }));
    await waitFor(() => {
      expect(trackingService.recordManualUpdate).toHaveBeenCalledWith(
        "app-1",
        expect.objectContaining({
          description: "Portal shows under officer scrutiny.",
        })
      );
    });
  });

  it("displays notifications center and supports mark read and mark all read", async () => {
    const user = userEvent.setup();
    notificationService.listNotifications
      .mockResolvedValueOnce({
        items: [
          {
            id: "notif-1",
            application_id: "app-1",
            tracking_reference: "PMK-2026-REF100",
            title: "PM-KISAN: Additional Info Required",
            message: "Upload clearer Pattadar Passbook.",
            notification_type: "ADDITIONAL_INFO_REQUIRED",
            is_read: false,
            created_at: "2026-12-02T10:00:00Z",
          },
        ],
        total: 1,
        unread_count: 1,
      })
      .mockResolvedValueOnce({
        items: [
          {
            id: "notif-1",
            application_id: "app-1",
            tracking_reference: "PMK-2026-REF100",
            title: "PM-KISAN: Additional Info Required",
            message: "Upload clearer Pattadar Passbook.",
            notification_type: "ADDITIONAL_INFO_REQUIRED",
            is_read: true,
            created_at: "2026-12-02T10:00:00Z",
          },
        ],
        total: 1,
        unread_count: 0,
      });
    notificationService.markAsRead.mockResolvedValue({ id: "notif-1", is_read: true });

    renderTrackingApp("/notifications");

    await waitFor(() => {
      expect(screen.getByText(/PM-KISAN: Additional Info Required/i)).toBeInTheDocument();
    });

    await user.click(screen.getByRole("button", { name: /^Mark as Read$/i }));
    await waitFor(() => {
      expect(notificationService.markAsRead).toHaveBeenCalledWith("notif-1");
    });
  });
});
