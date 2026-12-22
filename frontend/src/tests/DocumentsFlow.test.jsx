import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { beforeEach, describe, expect, it, vi } from "vitest";
import ProtectedRoute from "../components/ProtectedRoute";
import { AuthProvider } from "../context/AuthContext";
import AdminDocumentVerificationPage from "../pages/AdminDocumentVerificationPage";
import DocumentDetailsPage from "../pages/DocumentDetailsPage";
import MyDocumentsPage from "../pages/MyDocumentsPage";
import SchemeDocumentChecklistPage from "../pages/SchemeDocumentChecklistPage";
import UploadDocumentPage from "../pages/UploadDocumentPage";
import { authService } from "../services/authService";
import { documentService } from "../services/documentService";

vi.mock("../services/authService", () => ({
  authService: {
    getCurrentUser: vi.fn(),
    login: vi.fn(),
    logout: vi.fn(),
  },
}));

vi.mock("../services/documentService", () => ({
  documentService: {
    listMyDocuments: vi.fn(),
    getMyDocument: vi.fn(),
    uploadDocument: vi.fn(),
    updateMyDocument: vi.fn(),
    deleteMyDocument: vi.fn(),
    downloadMyDocumentBlob: vi.fn(),
    getSchemeChecklist: vi.fn(),
    listPendingDocuments: vi.fn(),
    getAdminDocument: vi.fn(),
    previewAdminDocumentBlob: vi.fn(),
    approveDocument: vi.fn(),
    rejectDocument: vi.fn(),
  },
}));

function renderDocsApp(initialRoute) {
  return render(
    <MemoryRouter initialEntries={[initialRoute]}>
      <AuthProvider>
        <Routes>
          <Route
            path="/documents"
            element={
              <ProtectedRoute>
                <MyDocumentsPage />
              </ProtectedRoute>
            }
          />
          <Route
            path="/documents/upload"
            element={
              <ProtectedRoute>
                <UploadDocumentPage />
              </ProtectedRoute>
            }
          />
          <Route
            path="/documents/:documentId"
            element={
              <ProtectedRoute>
                <DocumentDetailsPage />
              </ProtectedRoute>
            }
          />
          <Route
            path="/schemes/:schemeId/documents"
            element={
              <ProtectedRoute>
                <SchemeDocumentChecklistPage />
              </ProtectedRoute>
            }
          />
          <Route
            path="/admin/documents"
            element={
              <ProtectedRoute>
                <AdminDocumentVerificationPage />
              </ProtectedRoute>
            }
          />
        </Routes>
      </AuthProvider>
    </MemoryRouter>
  );
}

describe("Module 5: Documents, Checklist & Admin Verification", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    authService.getCurrentUser.mockResolvedValue({
      id: "user-1",
      full_name: "Sita Devi",
      email: "sita@example.com",
      role: "user",
    });
  });

  it("displays My Documents summary, filters, and deletes with confirmation", async () => {
    const user = userEvent.setup();
    documentService.listMyDocuments.mockResolvedValue({
      items: [
        {
          id: "doc-1",
          document_type: "income_certificate",
          document_title: "Income Certificate 2026",
          original_filename: "income.pdf",
          file_size: 2048,
          status: "rejected",
          latest_rejection_reason: "Blurry scan",
          uploaded_at: "2026-12-17T08:00:00Z",
        },
      ],
      summary: { total: 1, uploaded: 0, pending: 0, verified: 0, rejected: 1, expired: 0 },
    });
    documentService.deleteMyDocument.mockResolvedValue({ message: "Deleted" });

    renderDocsApp("/documents");

    expect(await screen.findByText("Income Certificate 2026")).toBeInTheDocument();
    expect(screen.getByText(/blurry scan/i)).toBeInTheDocument();

    await user.click(screen.getByRole("button", { name: /delete income certificate 2026/i }));
    expect(screen.getByRole("dialog")).toBeInTheDocument();
    await user.click(screen.getByRole("button", { name: /delete document/i }));

    await waitFor(() => {
      expect(documentService.deleteMyDocument).toHaveBeenCalledWith("doc-1");
    });
  });

  it("renders Scheme Document Checklist with mandatory/optional split and completion", async () => {
    documentService.getSchemeChecklist.mockResolvedValue({
      scheme_id: "scheme-1",
      scheme_name: "PM-KISAN",
      mandatory_documents: [
        {
          requirement: {
            id: "req-1",
            document_type: "aadhaar_card",
            document_name: "Aadhaar Card",
            is_mandatory: true,
            accepted_formats: ["pdf", "jpg", "jpeg", "png"],
            maximum_file_size: 5242880,
          },
          status: "not_uploaded",
          is_satisfied: false,
          is_missing: true,
        },
      ],
      optional_documents: [],
      completion: {
        mandatory_total: 1,
        mandatory_verified: 0,
        mandatory_uploaded: 0,
        mandatory_missing: 1,
        uploaded_count: 0,
        verified_count: 0,
        completion_percentage: 0,
      },
    });

    renderDocsApp("/schemes/scheme-1/documents");

    expect(await screen.findByText("PM-KISAN")).toBeInTheDocument();
    expect(screen.getByText("Aadhaar Card")).toBeInTheDocument();
    expect(screen.getByText("Not Uploaded")).toBeInTheDocument();
    expect(screen.getByRole("link", { name: /^upload$/i })).toBeInTheDocument();
  });

  it("blocks non-admin users from Admin Document Verification and allows admin approval", async () => {
    const user = userEvent.setup();
    renderDocsApp("/admin/documents");
    expect(await screen.findByText(/administrator access required/i)).toBeInTheDocument();

    // Switch to admin user
    authService.getCurrentUser.mockResolvedValue({
      id: "admin-1",
      full_name: "Admin Reviewer",
      email: "admin@example.com",
      role: "admin",
    });
    documentService.listPendingDocuments.mockResolvedValue([
      {
        id: "doc-99",
        citizen_name: "Sita Devi",
        document_type: "aadhaar_card",
        document_title: "Aadhaar Scan",
        status: "pending_verification",
      },
    ]);
    documentService.getAdminDocument.mockResolvedValue({
      id: "doc-99",
      document_title: "Aadhaar Scan",
      original_filename: "aadhaar.png",
      mime_type: "image/png",
      file_size: 1024,
      status: "pending_verification",
    });
    documentService.previewAdminDocumentBlob.mockResolvedValue(new Blob(["png"]));
    documentService.approveDocument.mockResolvedValue({ id: "doc-99", status: "verified" });
    global.URL.createObjectURL = vi.fn(() => "blob:mock-url");
    global.URL.revokeObjectURL = vi.fn();

    renderDocsApp("/admin/documents");
    expect(await screen.findByText("Aadhaar Scan")).toBeInTheDocument();

    await user.click(screen.getByRole("button", { name: /review document/i }));
    await user.click(await screen.findByRole("button", { name: /approve document/i }));

    await waitFor(() => {
      expect(documentService.approveDocument).toHaveBeenCalledWith("doc-99", "");
    });
  });

  it("hides issue date and expiry date fields only for Aadhaar on upload and details", async () => {
    const user = userEvent.setup();
    renderDocsApp("/documents/upload");

    expect(await screen.findByLabelText(/document category/i)).toHaveValue("aadhaar_card");
    expect(screen.queryByLabelText(/issue date/i)).not.toBeInTheDocument();
    expect(screen.queryByLabelText(/expiry date/i)).not.toBeInTheDocument();

    await user.selectOptions(screen.getByLabelText(/document category/i), "income_certificate");
    expect(screen.getByLabelText(/issue date/i)).toBeInTheDocument();
    expect(screen.getByLabelText(/expiry date/i)).toBeInTheDocument();

    await user.selectOptions(screen.getByLabelText(/document category/i), "aadhaar_card");
    expect(screen.queryByLabelText(/issue date/i)).not.toBeInTheDocument();
    expect(screen.queryByLabelText(/expiry date/i)).not.toBeInTheDocument();

    documentService.getMyDocument.mockResolvedValue({
      id: "doc-aadhaar",
      document_type: "aadhaar_card",
      document_title: "My Aadhaar",
      original_filename: "aadhaar.pdf",
      file_size: 1024,
      status: "pending_verification",
      issuing_authority: "UIDAI",
      issue_date: null,
      expiry_date: null,
      uploaded_at: "2026-12-17T08:00:00Z",
      verification_history: [],
    });

    renderDocsApp("/documents/doc-aadhaar");
    expect(await screen.findByText("My Aadhaar")).toBeInTheDocument();
    expect(screen.queryByText(/^Issue Date$/i)).not.toBeInTheDocument();
    expect(screen.queryByText(/^Expiry Date$/i)).not.toBeInTheDocument();
  });

  it("opens document preview modal from My Documents and renders inline preview in Document Details", async () => {
    const user = userEvent.setup();
    const originalCreateObjectURL = URL.createObjectURL;
    const originalRevokeObjectURL = URL.revokeObjectURL;
    URL.createObjectURL = vi.fn(() => "blob:http://localhost/doc-preview");
    URL.revokeObjectURL = vi.fn();

    try {
      documentService.listMyDocuments.mockResolvedValue({
        items: [
          {
            id: "doc-preview-1",
            document_type: "income_certificate",
            document_title: "Income Certificate Preview",
            original_filename: "income.png",
            mime_type: "image/png",
            file_size: 4096,
            status: "pending_verification",
            uploaded_at: "2026-12-17T08:00:00Z",
          },
        ],
        summary: { total: 1, uploaded: 0, pending: 1, verified: 0, rejected: 0, expired: 0 },
      });
      documentService.downloadMyDocumentBlob.mockResolvedValue(
        new Blob(["png-bytes"], { type: "image/png" })
      );

      renderDocsApp("/documents");

      expect(await screen.findByText("Income Certificate Preview")).toBeInTheDocument();
      await user.click(
        screen.getByRole("button", { name: /preview income certificate preview/i })
      );

      expect(documentService.downloadMyDocumentBlob).toHaveBeenCalledWith("doc-preview-1", true);
      expect(await screen.findByRole("dialog")).toBeInTheDocument();
      expect(screen.getByRole("img", { name: "Income Certificate Preview" })).toHaveAttribute(
        "src",
        "blob:http://localhost/doc-preview"
      );

      await user.click(screen.getByRole("button", { name: /^Close$/i }));
      await waitFor(() => {
        expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
      });

      documentService.getMyDocument.mockResolvedValue({
        id: "doc-preview-1",
        document_type: "income_certificate",
        document_title: "Income Certificate Preview",
        original_filename: "income.png",
        mime_type: "image/png",
        file_size: 4096,
        status: "pending_verification",
        issuing_authority: "Tahsildar",
        issue_date: "2026-06-01",
        expiry_date: "2027-06-01",
        uploaded_at: "2026-12-17T08:00:00Z",
        verification_history: [],
      });

      renderDocsApp("/documents/doc-preview-1");
      expect(await screen.findByText("Document Preview")).toBeInTheDocument();
      expect(await screen.findByRole("img", { name: "Income Certificate Preview" })).toHaveAttribute(
        "src",
        "blob:http://localhost/doc-preview"
      );
    } finally {
      URL.createObjectURL = originalCreateObjectURL;
      URL.revokeObjectURL = originalRevokeObjectURL;
    }
  });
});
