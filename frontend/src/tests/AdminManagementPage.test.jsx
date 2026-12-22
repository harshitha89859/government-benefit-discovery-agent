import { render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { beforeEach, describe, expect, it, vi } from "vitest";
import ProtectedRoute from "../components/ProtectedRoute";
import { AuthProvider } from "../context/AuthContext";
import AdminManagementPage from "../pages/AdminManagementPage";
import { adminService } from "../services/adminService";
import { authService } from "../services/authService";
import { notificationService } from "../services/notificationService";

vi.mock("../services/authService", () => ({
  authService: {
    getCurrentUser: vi.fn(),
    login: vi.fn(),
    logout: vi.fn(),
  },
}));

vi.mock("../services/notificationService", () => ({
  notificationService: {
    getUnreadCount: vi.fn(),
  },
}));

vi.mock("../services/adminService", () => ({
  adminService: {
    getOverview: vi.fn(),
    listUsers: vi.fn(),
    updateUserAccess: vi.fn(),
    listSchemes: vi.fn(),
    updateScheme: vi.fn(),
    triggerCatalogIngestion: vi.fn(),
  },
}));

const MOCK_CITIZEN = {
  id: "u-cit-1",
  full_name: "Meena Citizen",
  email: "meena@example.gov",
  mobile_number: "9111111111",
  role: "user",
  is_active: true,
};

const MOCK_ADMIN = {
  id: "u-adm-1",
  full_name: "Suresh Admin",
  email: "admin@example.gov",
  mobile_number: "9222222222",
  role: "admin",
  is_active: true,
};

function renderAdminManagement() {
  return render(
    <MemoryRouter initialEntries={["/admin/management"]}>
      <AuthProvider>
        <Routes>
          <Route
            path="/admin/management"
            element={
              <ProtectedRoute>
                <AdminManagementPage />
              </ProtectedRoute>
            }
          />
          <Route path="/login" element={<div>Login Page</div>} />
        </Routes>
      </AuthProvider>
    </MemoryRouter>
  );
}

describe("Module 10 Admin Management & Sidebar Placement", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    notificationService.getUnreadCount.mockResolvedValue({ unread_count: 0 });
    adminService.getOverview.mockResolvedValue({
      total_users: 4,
      active_users: 3,
      admin_users: 1,
      total_schemes: 11,
      active_schemes: 11,
      schemes_needing_review: 1,
      total_documents: 6,
      pending_documents: 2,
      verified_documents: 4,
      total_applications: 3,
      confirmed_applications: 2,
      total_submissions: 2,
      tracked_applications: 2,
      additional_info_requests_open: 1,
    });
    adminService.listUsers.mockResolvedValue({
      total: 2,
      items: [
        MOCK_ADMIN,
        {
          ...MOCK_CITIZEN,
          is_verified: true,
          created_at: "2026-12-01T10:00:00Z",
        },
      ],
    });
    adminService.listSchemes.mockResolvedValue({
      total: 1,
      items: [
        {
          id: "sch-1",
          scheme_code: "TG-EPASS",
          scheme_name: "Telangana ePASS Scholarship",
          department: "Scheduled Castes Development Department",
          scheme_level: "state",
          applicable_state: "Telangana",
          category: "Education",
          verification_status: "needs_review",
          is_active: true,
          official_url: "https://telanganaepass.cgg.gov.in/",
          application_procedure: "Apply online via ePASS portal.",
        },
      ],
    });
    adminService.updateUserAccess.mockResolvedValue({
      ...MOCK_CITIZEN,
      role: "admin",
      is_active: true,
    });
    adminService.updateScheme.mockResolvedValue({
      id: "sch-1",
      scheme_name: "Telangana ePASS Scholarship",
      verification_status: "verified",
      is_active: true,
    });
  });

  it("blocks non-admin citizens and hides Administration links from sidebar", async () => {
    authService.getCurrentUser.mockResolvedValue(MOCK_CITIZEN);

    renderAdminManagement();

    expect(await screen.findByText(/Administrator Access Required/i)).toBeInTheDocument();
    expect(screen.queryByText(/^Administration$/i)).not.toBeInTheDocument();
    expect(screen.queryByRole("link", { name: /Document Verification/i })).not.toBeInTheDocument();
    expect(adminService.getOverview).not.toHaveBeenCalled();
  });

  it("renders bottom Administration dock, overview queues, user governance, and scheme verification for admin", async () => {
    const user = userEvent.setup();
    authService.getCurrentUser.mockResolvedValue(MOCK_ADMIN);

    renderAdminManagement();

    // Overview metrics & queue links load
    expect(
      await screen.findByRole("link", { name: /Open Document Verification \(2 Pending\)/i })
    ).toBeInTheDocument();
    expect(
      screen.getByRole("link", { name: /Open Tracking Management \(2 Tracked\)/i })
    ).toBeInTheDocument();

    // Administration section in sidebar sits below top <nav> citizen links (in bottom dock)
    const primaryNav = screen.getByRole("navigation");
    expect(within(primaryNav).queryByRole("link", { name: /^Admin Management$/i })).not.toBeInTheDocument();
    expect(screen.getByRole("link", { name: /^Admin Management$/i })).toBeInTheDocument();
    expect(screen.getByRole("link", { name: /^Document Verification$/i })).toBeInTheDocument();
    expect(screen.getByRole("link", { name: /^Tracking Management$/i })).toBeInTheDocument();

    // Switch to User & Role Management tab and promote citizen
    await user.click(screen.getByRole("button", { name: /User & Role Management/i }));
    expect(await screen.findByText(/Meena Citizen/i)).toBeInTheDocument();
    await user.click(screen.getByRole("button", { name: /Make Admin/i }));
    await waitFor(() => {
      expect(adminService.updateUserAccess).toHaveBeenCalledWith("u-cit-1", { role: "admin" });
    });

    // Switch to Schemes & Catalog Governance tab and verify scheme
    await user.click(screen.getByRole("button", { name: /Schemes & Catalog Governance/i }));
    expect(await screen.findByText(/Telangana ePASS Scholarship/i)).toBeInTheDocument();
    await user.click(screen.getByRole("button", { name: /Verify Scheme/i }));
    await waitFor(() => {
      expect(adminService.updateScheme).toHaveBeenCalledWith("sch-1", {
        verification_status: "verified",
      });
    });
  });
});
