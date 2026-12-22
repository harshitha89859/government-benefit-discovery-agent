import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { beforeEach, describe, expect, it, vi } from "vitest";
import ProtectedRoute from "../components/ProtectedRoute";
import { AuthProvider } from "../context/AuthContext";
import ApplicationBuilderPage from "../pages/ApplicationBuilderPage";
import ApplicationHistoryPage from "../pages/ApplicationHistoryPage";
import ApplicationPreviewPage from "../pages/ApplicationPreviewPage";
import { applicationService } from "../services/applicationService";
import { authService } from "../services/authService";
import { documentService } from "../services/documentService";

vi.mock("../services/authService", () => ({
  authService: {
    getCurrentUser: vi.fn(),
    login: vi.fn(),
    logout: vi.fn(),
  },
}));

vi.mock("../services/applicationService", () => ({
  applicationService: {
    listSchemeForms: vi.fn(),
    listMyApplications: vi.fn(),
    startForScheme: vi.fn(),
    getApplication: vi.fn(),
    refreshAutofill: vi.fn(),
    saveDraft: vi.fn(),
    getPreview: vi.fn(),
    confirmApplication: vi.fn(),
    deleteApplication: vi.fn(),
  },
}));

vi.mock("../services/documentService", () => ({
  documentService: {
    getSchemeChecklist: vi.fn(),
    uploadDocument: vi.fn(),
    updateMyDocument: vi.fn(),
  },
}));

const MOCK_USER = {
  id: "user-1",
  full_name: "Ananya Sample",
  email: "ananya@example.gov",
  role: "user",
  is_active: true,
};

const SAMPLE_APPLICATION = {
  id: "app-1",
  scheme_id: "scheme-1",
  scheme_name: "National Scholarship Portal (NSP)",
  form_name: "NSP Preparation Form",
  status: "IN_PROGRESS",
  completion_percentage: 67,
  citizen_acknowledged: false,
  confirmed_at: null,
  created_at: "2026-12-01T10:00:00Z",
  updated_at: "2026-12-01T10:00:00Z",
  form: {
    id: "form-1",
    scheme_id: "scheme-1",
    scheme_name: "National Scholarship Portal (NSP)",
    category: "Education",
    department: "Ministry of Education",
    form_name: "NSP Preparation Form",
    form_description: "Student scholarship preparation form",
    total_fields: 3,
    form_version: 1,
    sections: [
      { key: "personal", title: "Personal Information", description: "Identity", order: 1 },
      { key: "income", title: "Income Details", description: "Income proof", order: 2 },
      { key: "scheme_specific", title: "Additional Scheme-Specific Information", description: "Declaration", order: 3 },
    ],
    fields: [
      {
        id: "f-1",
        section_key: "personal",
        field_key: "applicant_name",
        field_label: "Student Full Name",
        field_type: "text",
        is_required: true,
        display_order: 1,
      },
      {
        id: "f-2",
        section_key: "income",
        field_key: "income_certificate_number",
        field_label: "Income Certificate Number",
        field_type: "text",
        is_required: true,
        display_order: 2,
      },
      {
        id: "f-3",
        section_key: "scheme_specific",
        field_key: "attendance_confirmation",
        field_label: "Confirm regular college attendance",
        field_type: "checkbox",
        is_required: true,
        display_order: 3,
      },
    ],
  },
  field_values: {
    applicant_name: "Ananya Sample",
    income_certificate_number: "INC-2026-777",
    attendance_confirmation: false,
  },
  field_sources: {
    applicant_name: { source: "citizen_profile", source_label: "Citizen Profile" },
    income_certificate_number: { source: "confirmed_ocr", source_label: "Uploaded Document" },
    attendance_confirmation: { source: "empty", source_label: "Not Provided" },
  },
  validation_summary: {
    is_valid: false,
    missing_required_fields: [
      { field_key: "attendance_confirmation", field_label: "Confirm regular college attendance", section_key: "scheme_specific" },
    ],
    field_errors: {},
    completion_percentage: 67,
  },
  autofill_stats: {
    citizen_profile: 1,
    confirmed_ocr: 1,
    manual_or_edited: 0,
    empty: 1,
  },
};

function renderModule7App(initialRoute = "/applications") {
  return render(
    <MemoryRouter initialEntries={[initialRoute]}>
      <AuthProvider>
        <Routes>
          <Route
            path="/applications"
            element={
              <ProtectedRoute>
                <ApplicationHistoryPage />
              </ProtectedRoute>
            }
          />
          <Route
            path="/schemes/:schemeId/apply"
            element={
              <ProtectedRoute>
                <ApplicationBuilderPage />
              </ProtectedRoute>
            }
          />
          <Route
            path="/applications/:applicationId"
            element={
              <ProtectedRoute>
                <ApplicationBuilderPage />
              </ProtectedRoute>
            }
          />
          <Route
            path="/applications/:applicationId/preview"
            element={
              <ProtectedRoute>
                <ApplicationPreviewPage />
              </ProtectedRoute>
            }
          />
        </Routes>
      </AuthProvider>
    </MemoryRouter>
  );
}

describe("Module 7: Application Form Assistance & Auto-Fill", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    authService.getCurrentUser.mockResolvedValue(MOCK_USER);
  });

  it("loads auto-filled application, shows field provenance, saves edits, previews, and confirms", async () => {
    const user = userEvent.setup();
    applicationService.getApplication.mockResolvedValue(SAMPLE_APPLICATION);
    applicationService.saveDraft.mockResolvedValue({
      ...SAMPLE_APPLICATION,
      status: "READY_FOR_REVIEW",
      completion_percentage: 100,
      field_values: { ...SAMPLE_APPLICATION.field_values, attendance_confirmation: true },
      validation_summary: {
        is_valid: true,
        missing_required_fields: [],
        field_errors: {},
        completion_percentage: 100,
      },
    });
    applicationService.getPreview.mockResolvedValue({
      application_id: "app-1",
      scheme_id: "scheme-1",
      scheme_name: "National Scholarship Portal (NSP)",
      department: "Ministry of Education",
      status: "READY_FOR_REVIEW",
      citizen_name: "Ananya Sample",
      citizen_email: "ananya@example.gov",
      completion_percentage: 100,
      is_ready_to_confirm: true,
      sections: [
        {
          section_key: "personal",
          section_title: "Personal Information",
          fields: [
            {
              field_key: "applicant_name",
              field_label: "Student Full Name",
              field_type: "text",
              is_required: true,
              value: "Ananya Sample",
              source: "citizen_profile",
              source_label: "Citizen Profile",
            },
          ],
        },
      ],
      missing_required_fields: [],
      field_errors: {},
      document_references: [
        {
          requirement_name: "Income Certificate",
          is_mandatory: true,
          status: "verified",
          matched_document_title: "Income Cert 2026",
        },
      ],
      citizen_acknowledged: false,
      disclaimer: "You are responsible for checking all entered details.",
    });
    applicationService.confirmApplication.mockResolvedValue({
      ...SAMPLE_APPLICATION,
      status: "CONFIRMED",
      citizen_acknowledged: true,
    });

    renderModule7App("/applications/app-1");

    await waitFor(() => {
      expect(screen.getByDisplayValue("Ananya Sample")).toBeInTheDocument();
      expect(screen.getByDisplayValue("INC-2026-777")).toBeInTheDocument();
      expect(screen.getByText("Citizen Profile")).toBeInTheDocument();
      expect(screen.getByText("Uploaded Document")).toBeInTheDocument();
    });

    // Check required attendance checkbox and click Review & Preview
    await user.click(screen.getByLabelText(/Confirm regular college attendance/i));
    await user.click(screen.getByRole("button", { name: /Review & Preview Application/i }));

    await waitFor(() => {
      expect(applicationService.saveDraft).toHaveBeenCalledWith(
        "app-1",
        expect.objectContaining({ attendance_confirmation: true })
      );
      expect(screen.getByText(/Application Preview/i)).toBeInTheDocument();
      expect(screen.getByText(/Income Cert 2026/i)).toBeInTheDocument();
    });

    // Confirm without checking responsibility prompt shows warning
    await user.click(screen.getByRole("button", { name: /Confirm Details/i }));
    expect(screen.getByText(/Please acknowledge that you have checked all entered details/i)).toBeInTheDocument();

    // Acknowledge and confirm
    await user.click(screen.getByRole("checkbox"));
    await user.click(screen.getByRole("button", { name: /Confirm Details/i }));

    await waitFor(() => {
      expect(applicationService.confirmApplication).toHaveBeenCalledWith("app-1", {
        acknowledgeResponsibility: true,
      });
    });
  });

  it("displays prepared applications history and supports draft deletion", async () => {
    const user = userEvent.setup();
    applicationService.listSchemeForms.mockResolvedValue([
      {
        id: "form-1",
        scheme_id: "scheme-1",
        scheme_name: "National Scholarship Portal (NSP)",
        category: "Education",
        total_fields: 10,
      },
    ]);
    applicationService.listMyApplications
      .mockResolvedValueOnce({
        items: [
          {
            id: "app-1",
            scheme_id: "scheme-1",
            scheme_name: "National Scholarship Portal (NSP)",
            form_name: "NSP Preparation Form",
            status: "IN_PROGRESS",
            completion_percentage: 67,
            citizen_acknowledged: false,
            updated_at: "2026-12-01T10:00:00Z",
          },
        ],
        total: 1,
      })
      .mockResolvedValueOnce({ items: [], total: 0 });
    applicationService.deleteApplication.mockResolvedValue({ message: "Deleted" });

    renderModule7App("/applications");

    await waitFor(() => {
      expect(screen.getByText("NSP Preparation Form")).toBeInTheDocument();
      expect(screen.getByText("67%")).toBeInTheDocument();
    });

    await user.click(
      screen.getByRole("button", { name: /Delete application for National Scholarship Portal/i })
    );
    await user.click(screen.getByRole("button", { name: /^Delete Draft$/i }));

    await waitFor(() => {
      expect(applicationService.deleteApplication).toHaveBeenCalledWith("app-1");
      expect(screen.getByText(/No prepared applications yet/i)).toBeInTheDocument();
    });
  });

  it("asks for required documents when clicking Apply before opening the application form", async () => {
    const user = userEvent.setup();
    documentService.getSchemeChecklist
      .mockResolvedValueOnce({
        scheme_id: "scheme-1",
        scheme_name: "National Scholarship Portal (NSP)",
        mandatory_documents: [
          {
            requirement: {
              id: "req-1",
              document_type: "income_certificate",
              document_name: "Income Certificate",
              description: "Annual family income proof",
              is_mandatory: true,
              accepted_formats: ["pdf", "jpg", "jpeg", "png"],
              maximum_file_size: 5 * 1024 * 1024,
              instructions: "Clear PDF or image scan",
            },
            status: "not_uploaded",
            is_satisfied: false,
            is_missing: true,
            matched_document_id: null,
          },
        ],
        optional_documents: [],
        completion: { uploaded_count: 0, verified_count: 0, mandatory_total: 1, mandatory_missing: 1 },
      })
      .mockResolvedValueOnce({
        scheme_id: "scheme-1",
        scheme_name: "National Scholarship Portal (NSP)",
        mandatory_documents: [
          {
            requirement: {
              id: "req-1",
              document_type: "income_certificate",
              document_name: "Income Certificate",
              description: "Annual family income proof",
              is_mandatory: true,
              accepted_formats: ["pdf", "jpg", "jpeg", "png"],
              maximum_file_size: 5 * 1024 * 1024,
              instructions: "Clear PDF or image scan",
            },
            status: "pending_verification",
            is_satisfied: false,
            is_missing: false,
            matched_document_id: "doc-99",
          },
        ],
        optional_documents: [],
        completion: { uploaded_count: 1, verified_count: 0, mandatory_total: 1, mandatory_missing: 0 },
      });

    documentService.uploadDocument.mockResolvedValue({ id: "doc-99" });
    applicationService.startForScheme.mockResolvedValue(SAMPLE_APPLICATION);

    renderModule7App("/schemes/scheme-1/apply");

    expect(await screen.findByText(/^Required Documents for Application$/i)).toBeInTheDocument();
    expect(screen.getByText("Income Certificate")).toBeInTheDocument();
    expect(applicationService.startForScheme).not.toHaveBeenCalled();

    const fileInput = screen.getByLabelText(/Upload Document/i);
    const file = new File(["pdf-bytes"], "income.pdf", { type: "application/pdf" });
    await user.upload(fileInput, file);

    await waitFor(() => {
      expect(documentService.uploadDocument).toHaveBeenCalled();
      expect(screen.getByText(/All mandatory documents have been uploaded/i)).toBeInTheDocument();
    });

    await user.click(screen.getByRole("button", { name: /Continue to Application Form/i }));

    await waitFor(() => {
      expect(applicationService.startForScheme).toHaveBeenCalledWith("scheme-1", true);
      expect(screen.getByDisplayValue("INC-2026-777")).toBeInTheDocument();
    });
  });
});
