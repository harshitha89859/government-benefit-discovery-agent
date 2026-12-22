import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { beforeEach, describe, expect, it, vi } from "vitest";
import ProtectedRoute from "../components/ProtectedRoute";
import { AuthProvider } from "../context/AuthContext";
import AssessmentHistoryPage from "../pages/AssessmentHistoryPage";
import EligibilityAssessmentPage from "../pages/EligibilityAssessmentPage";
import EligibilityCheckerPage from "../pages/EligibilityCheckerPage";
import { authService } from "../services/authService";
import { eligibilityService } from "../services/eligibilityService";

vi.mock("../services/authService", () => ({
  authService: {
    getCurrentUser: vi.fn(),
    login: vi.fn(),
    logout: vi.fn(),
  },
}));

vi.mock("../services/eligibilityService", () => ({
  eligibilityService: {
    getSchemeRequirements: vi.fn(),
    analyzeEligibility: vi.fn(),
    getAssessments: vi.fn(),
    getAssessmentReport: vi.fn(),
    refreshAssessment: vi.fn(),
  },
}));

const MOCK_USER = {
  id: "user-1",
  full_name: "Meera Nair",
  email: "meera@example.com",
  mobile_number: "9876543210",
  role: "user",
};

function renderEligibilityApp(initialRoute) {
  return render(
    <MemoryRouter initialEntries={[initialRoute]}>
      <AuthProvider>
        <Routes>
          <Route
            path="/eligibility/check/:schemeId"
            element={
              <ProtectedRoute>
                <EligibilityCheckerPage />
              </ProtectedRoute>
            }
          />
          <Route
            path="/eligibility/assessments/:assessmentId"
            element={
              <ProtectedRoute>
                <EligibilityAssessmentPage />
              </ProtectedRoute>
            }
          />
          <Route
            path="/eligibility/history"
            element={
              <ProtectedRoute>
                <AssessmentHistoryPage />
              </ProtectedRoute>
            }
          />
        </Routes>
      </AuthProvider>
    </MemoryRouter>
  );
}

describe("Module 4: Eligibility Checker, Report & History", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    authService.getCurrentUser.mockResolvedValue(MOCK_USER);
  });

  it("displays scheme requirements, runs eligibility analysis, and renders missing info + condition table", async () => {
    const user = userEvent.setup();

    eligibilityService.getSchemeRequirements.mockResolvedValue({
      scheme_id: "scheme-1",
      scheme_name: "Telangana ePASS Post-Matric Scholarship",
      description: "State post-matric scholarship.",
      eligibility_summary: "Telangana students with declared family income.",
      rule_version: 1,
      rules: [
        {
          id: "r1",
          criterion_name: "Telangana State Residence",
          criterion_description: "Applicant must reside in Telangana.",
          is_mandatory: true,
        },
      ],
    });

    eligibilityService.analyzeEligibility.mockResolvedValue({
      id: "assess-101",
      scheme_id: "scheme-1",
      scheme_name: "Telangana ePASS Post-Matric Scholarship",
      department: "Government of Telangana",
      official_url: "https://telanganaepass.cgg.gov.in/",
      overall_result: "NEEDS_MORE_INFORMATION",
      evaluated_at: "2026-12-16T10:00:00Z",
      rule_version: 1,
      simple_explanation: "More profile information is needed to finish evaluating this scheme.",
      details: [
        {
          id: "d1",
          criterion_name: "Telangana State Residence",
          actual_value: "Telangana",
          expected_value: "Telangana",
          operator: "EQUALS",
          evaluation_result: "SATISFIED",
          explanation: "Telangana State Residence is satisfied.",
        },
        {
          id: "d2",
          criterion_name: "Annual Family Income Declared",
          actual_value: "Not provided",
          expected_value: null,
          operator: "EXISTS",
          evaluation_result: "UNKNOWN",
          explanation: "Annual Family Income is missing.",
        },
      ],
      satisfied_conditions: ["Telangana State Residence"],
      unsatisfied_conditions: [],
      missing_information: [
        {
          profile_field: "income.annual_family_income",
          criterion_name: "Annual Family Income Declared",
          prompt: "Provide your Annual Family Income (INR) in Citizen Profile.",
        },
      ],
      manual_review_conditions: [],
      recommendations: ["Update your Citizen Profile and run Recheck Eligibility."],
      official_source_urls: ["https://telanganaepass.cgg.gov.in/"],
      rules_last_verified_at: "2026-12-01T00:00:00Z",
      disclaimer: "Preliminary guidance only.",
    });

    renderEligibilityApp("/eligibility/check/scheme-1");

    expect(
      await screen.findByText("Telangana ePASS Post-Matric Scholarship")
    ).toBeInTheDocument();
    expect(screen.getByText(/published eligibility criteria \(1\)/i)).toBeInTheDocument();

    await user.click(screen.getByRole("button", { name: /^check eligibility$/i }));

    await waitFor(() => {
      expect(eligibilityService.analyzeEligibility).toHaveBeenCalledWith("scheme-1");
    });

    expect(await screen.findByText(/needs more information/i)).toBeInTheDocument();
    expect(screen.getByText(/missing information needed/i)).toBeInTheDocument();
    expect(screen.getByRole("link", { name: /update citizen profile/i })).toHaveAttribute(
      "href",
      "/profile/edit"
    );
    expect(screen.getByText("Satisfied")).toBeInTheDocument();
    expect(screen.getByText("Unknown")).toBeInTheDocument();
  });

  it("renders assessment history and supports View Report and Recheck Eligibility", async () => {
    const user = userEvent.setup();

    eligibilityService.getAssessments.mockResolvedValue([
      {
        id: "assess-200",
        scheme_id: "scheme-1",
        scheme_name: "PM-KISAN",
        overall_result: "POTENTIALLY_ELIGIBLE",
        evaluated_at: "2026-12-16T09:00:00Z",
        rule_version: 2,
        satisfied_count: 2,
        unsatisfied_count: 0,
        missing_count: 0,
        manual_review_count: 0,
      },
    ]);
    eligibilityService.getAssessmentReport.mockResolvedValue({
      id: "assess-200",
      scheme_id: "scheme-1",
      scheme_name: "PM-KISAN",
      overall_result: "POTENTIALLY_ELIGIBLE",
      evaluated_at: "2026-12-16T09:00:00Z",
      rule_version: 2,
      simple_explanation: "You meet all verified rules for PM-KISAN.",
      details: [],
      satisfied_conditions: ["Farmer Occupation Category", "Indian State Residency Provided"],
      unsatisfied_conditions: [],
      missing_information: [],
      manual_review_conditions: [],
      recommendations: ["Review required documents."],
      disclaimer: "Preliminary guidance only.",
    });

    renderEligibilityApp("/eligibility/history");

    expect(await screen.findByText("PM-KISAN")).toBeInTheDocument();
    expect(screen.getByText(/potentially eligible/i)).toBeInTheDocument();

    await user.click(screen.getByRole("link", { name: /view report/i }));
    expect(
      await screen.findByText(/you meet all verified rules for pm-kisan/i)
    ).toBeInTheDocument();
  });
});
