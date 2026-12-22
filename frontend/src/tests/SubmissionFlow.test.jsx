import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { beforeEach, describe, expect, it, vi } from "vitest";
import ProtectedRoute from "../components/ProtectedRoute";
import { AuthProvider } from "../context/AuthContext";
import ApplicationSubmissionDashboardPage from "../pages/ApplicationSubmissionDashboardPage";
import { applicationService } from "../services/applicationService";
import { authService } from "../services/authService";
import { notificationService } from "../services/notificationService";
import { submissionService } from "../services/submissionService";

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

vi.mock("../services/applicationService", () => ({
  applicationService: {
    getPreview: vi.fn(),
    confirmApplication: vi.fn(),
  },
}));

vi.mock("../services/submissionService", () => ({
  submissionService: {
    listReadyApplications: vi.fn(),
    getReadiness: vi.fn(),
    getSubmissionRecord: vi.fn(),
    recordSubmission: vi.fn(),
  },
}));

const MOCK_USER = {
  id: "user-1",
  full_name: "Ravi Farmer",
  email: "ravi@example.gov",
  role: "user",
  is_active: true,
};

const READY_APPS = [
  {
    application_id: "app-1",
    scheme_id: "scheme-1",
    scheme_name: "Pradhan Mantri Kisan Samman Nidhi (PM-KISAN)",
    department: "Ministry of Agriculture",
    form_name: "PM-KISAN Form",
    application_status: "CONFIRMED",
    completion_percentage: 100,
    citizen_acknowledged: true,
    readiness_status: "READY_FOR_SUBMISSION",
    has_submission_record: false,
  },
];

const READINESS_OK = {
  application_id: "app-1",
  scheme_id: "scheme-1",
  scheme_name: "Pradhan Mantri Kisan Samman Nidhi (PM-KISAN)",
  department: "Ministry of Agriculture",
  application_status: "CONFIRMED",
  readiness_status: "READY_FOR_SUBMISSION",
  readiness_label: "Ready for Submission",
  can_proceed_to_portal: true,
  is_application_confirmed: true,
  all_mandatory_fields_complete: true,
  missing_required_fields: [],
  field_errors: {},
  mandatory_docs_total: 2,
  mandatory_docs_uploaded: 2,
  mandatory_docs_verified: 2,
  mandatory_docs_missing: 0,
  document_items: [
    {
      document_name: "Aadhaar Card",
      document_type: "aadhaar_card",
      is_mandatory: true,
      status: "verified",
      is_satisfied: true,
      is_missing: false,
      matched_document_title: "My Aadhaar",
    },
  ],
  blockers: [],
  warnings: [],
  disclaimer: "Readiness checks confirm prepared fields and documents only.",
};

function renderSubmissionPage(initialRoute = "/submission") {
  return render(
    <MemoryRouter initialEntries={[initialRoute]}>
      <AuthProvider>
        <Routes>
          <Route
            path="/submission"
            element={
              <ProtectedRoute>
                <ApplicationSubmissionDashboardPage />
              </ProtectedRoute>
            }
          />
          <Route
            path="/submission/:applicationId"
            element={
              <ProtectedRoute>
                <ApplicationSubmissionDashboardPage />
              </ProtectedRoute>
            }
          />
        </Routes>
      </AuthProvider>
    </MemoryRouter>
  );
}

describe("Module 8: Application Submission Readiness", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    authService.getCurrentUser.mockResolvedValue(MOCK_USER);
    notificationService.getUnreadCount.mockResolvedValue({ unread_count: 0 });
    applicationService.getPreview.mockResolvedValue({
      completion_percentage: 100,
      sections: [
        {
          section_key: "personal",
          section_title: "Personal Information",
          fields: [{ field_key: "name", field_label: "Applicant Name", value: "Ravi Farmer" }],
        },
      ],
    });
    submissionService.listReadyApplications.mockResolvedValue(READY_APPS);
    submissionService.getReadiness.mockResolvedValue(READINESS_OK);
    submissionService.getSubmissionRecord.mockRejectedValue({
      response: { status: 404 },
    });
  });

  it("displays readiness panel and prepared reference without removed portal/record sections", async () => {
    const user = userEvent.setup();
    submissionService.getReadiness.mockResolvedValue({
      ...READINESS_OK,
      warnings: ["Official application portal information is currently unavailable."],
    });
    renderSubmissionPage("/submission");

    await waitFor(() => {
      expect(screen.getByText(/Ready for Submission/i)).toBeInTheDocument();
      expect(screen.getByText(/My Aadhaar/i)).toBeInTheDocument();
    });

    expect(screen.queryByText(/Official Government Portal Details/i)).not.toBeInTheDocument();
    expect(screen.queryByText(/Record Official Portal Submission Details/i)).not.toBeInTheDocument();
    expect(
      screen.queryByText(/Official application portal information is currently unavailable/i)
    ).not.toBeInTheDocument();

    await user.click(screen.getByRole("button", { name: /Prepared Application Data Reference/i }));
    expect(screen.getByText("Applicant Name")).toBeInTheDocument();
  });

  it("highlights incomplete applications with direct fix link to Module 7", async () => {
    submissionService.getReadiness.mockResolvedValue({
      ...READINESS_OK,
      readiness_status: "INCOMPLETE_APPLICATION",
      readiness_label: "Incomplete Application",
      can_proceed_to_portal: false,
      is_application_confirmed: false,
      all_mandatory_fields_complete: false,
      missing_required_fields: [{ field_key: "pincode", field_label: "PIN Code" }],
      blockers: ["Application must be reviewed and confirmed in Module 7 before submission."],
    });

    renderSubmissionPage("/submission/app-1");

    await waitFor(() => {
      expect(screen.getByText(/Incomplete Application/i)).toBeInTheDocument();
      expect(screen.getByRole("link", { name: /Fix Application/i })).toBeInTheDocument();
    });
  });

  it("confirms pending Module 7 step if needed, submits application, and pops up modal with Reference ID", async () => {
    const user = userEvent.setup();
    applicationService.confirmApplication.mockResolvedValue({ id: "app-1", status: "CONFIRMED" });
    submissionService.getReadiness.mockResolvedValue({
      ...READINESS_OK,
      readiness_status: "INCOMPLETE_APPLICATION",
      readiness_label: "Incomplete Application",
      is_application_confirmed: false,
      all_mandatory_fields_complete: true,
      mandatory_docs_total: 2,
      mandatory_docs_verified: 2,
      mandatory_docs_missing: 0,
      blockers: ["Application must be reviewed and confirmed in Module 7 before submission."],
    });
    submissionService.recordSubmission.mockResolvedValue({
      id: "sub-1",
      application_id: "app-1",
      scheme_name: "Pradhan Mantri Kisan Samman Nidhi (PM-KISAN)",
      portal_name: "Ministry of Agriculture",
      reference_number: "GBA-APP1",
      submission_date: "2026-12-17T16:15:00Z",
      submission_recorded_at: "2026-12-17T16:15:00Z",
      confirmation_source: "CITIZEN_REPORTED",
      confirmation_label: "Citizen-Reported Submission",
    });

    renderSubmissionPage("/submission/app-1");

    const checkbox = await screen.findByRole("checkbox", {
      name: /I confirm that all entered application details/i,
    });
    await user.click(checkbox);
    await user.click(screen.getByRole("button", { name: /^Submit Application$/i }));

    await waitFor(() => {
      expect(applicationService.confirmApplication).toHaveBeenCalledWith("app-1", {
        acknowledgeResponsibility: true,
      });
      expect(submissionService.recordSubmission).toHaveBeenCalled();
    });

    const dialog = await screen.findByRole("dialog");
    expect(dialog).toHaveTextContent(/Application Submitted!/i);
    expect(screen.getByTestId("submitted-reference-id")).toHaveTextContent("GBA-APP1");
  });
});
