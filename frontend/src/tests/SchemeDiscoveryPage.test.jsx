import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { beforeEach, describe, expect, it, vi } from "vitest";
import ProtectedRoute from "../components/ProtectedRoute";
import { AuthProvider } from "../context/AuthContext";
import EligibilityCheckerPage from "../pages/EligibilityCheckerPage";
import SchemeDetailsPage from "../pages/SchemeDetailsPage";
import SchemeDiscoveryPage from "../pages/SchemeDiscoveryPage";
import { authService } from "../services/authService";
import { eligibilityService } from "../services/eligibilityService";
import { profileService } from "../services/profileService";
import { schemeService } from "../services/schemeService";

vi.mock("../services/authService", () => ({
  authService: {
    getCurrentUser: vi.fn(),
    login: vi.fn(),
    logout: vi.fn(),
  },
}));

vi.mock("../services/profileService", () => ({
  profileService: {
    getMyProfile: vi.fn(),
  },
}));

vi.mock("../services/schemeService", () => ({
  schemeService: {
    listSchemes: vi.fn(),
    getEligibleSchemes: vi.fn(),
    listCategories: vi.fn(),
    getSchemeDetails: vi.fn(),
    discoverSchemes: vi.fn(),
    searchSchemesWithAgent: vi.fn(),
  },
}));

vi.mock("../services/eligibilityService", () => ({
  eligibilityService: {
    getSchemeRequirements: vi.fn(),
    analyzeEligibility: vi.fn(),
  },
}));

const MOCK_USER = {
  id: "user-1",
  full_name: "Karthik Rao",
  email: "karthik@example.com",
  mobile_number: "9876543210",
  role: "user",
};

function renderDiscoveryRoutes(initialRoute = "/discover") {
  return render(
    <MemoryRouter initialEntries={[initialRoute]}>
      <AuthProvider>
        <Routes>
          <Route
            path="/discover"
            element={
              <ProtectedRoute>
                <SchemeDiscoveryPage />
              </ProtectedRoute>
            }
          />
          <Route
            path="/schemes/:schemeId"
            element={
              <ProtectedRoute>
                <SchemeDetailsPage />
              </ProtectedRoute>
            }
          />
          <Route
            path="/eligibility/check/:schemeId"
            element={
              <ProtectedRoute>
                <EligibilityCheckerPage />
              </ProtectedRoute>
            }
          />
        </Routes>
      </AuthProvider>
    </MemoryRouter>
  );
}

describe("Module 3: Scheme Discovery Dashboard & Details", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    authService.getCurrentUser.mockResolvedValue(MOCK_USER);
    profileService.getMyProfile.mockResolvedValue({
      location: { state: "Telangana", district: "Hyderabad" },
      occupation: { occupation_category: "student" },
      completion: { percentage: 100 },
    });
    schemeService.listCategories.mockResolvedValue([
      { id: "c1", category_name: "Education" },
      { id: "c2", category_name: "Agriculture" },
    ]);
    schemeService.listSchemes.mockResolvedValue({ items: [], total: 0 });
    schemeService.getEligibleSchemes.mockResolvedValue({
      occupation_category: "student",
      has_profile: true,
      items: [],
      total: 0,
    });
  });

  it("runs natural-language scheme discovery, renders recommendation cards, and navigates to scheme details", async () => {
    const user = userEvent.setup();

    schemeService.searchSchemesWithAgent.mockResolvedValue({
      session_id: "sess-1",
      status: "completed",
      disclaimer: "Recommendations are for discovery only.",
      agent_stages: [
        { stage: "profile_retrieval", title: "Profile Context Retrieved", detail: "Loaded profile" },
        { stage: "reflection", title: "Verified Grounding & Quality", detail: "Verified 1 scheme" },
      ],
      recommendations: [
        {
          scheme_id: "scheme-101",
          scheme_name: "Telangana ePASS Post-Matric Scholarship",
          department: "Government of Telangana",
          scheme_level: "state",
          applicable_state: "Telangana",
          category: "Education",
          benefits: "Tuition fee reimbursement and maintenance allowance.",
          eligibility_summary: "Telangana domicile post-matric students.",
          why_recommended: "Matches your Telangana residence and student profile.",
          official_url: "https://telanganaepass.cgg.gov.in/",
          source_url: "https://telanganaepass.cgg.gov.in/",
          verification_status: "verified",
        },
      ],
    });

    schemeService.getSchemeDetails.mockResolvedValue({
      id: "scheme-101",
      scheme_name: "Telangana ePASS Post-Matric Scholarship",
      department: "Government of Telangana",
      scheme_level: "state",
      applicable_state: "Telangana",
      category: "Education",
      description: "State scholarship portal for Telangana students.",
      target_beneficiaries: "Eligible students in Telangana.",
      benefits: "Tuition fee reimbursement and maintenance allowance.",
      eligibility_summary: "Telangana domicile post-matric students.",
      application_procedure: "Apply online on telanganaepass.cgg.gov.in.",
      official_url: "https://telanganaepass.cgg.gov.in/",
      source_url: "https://telanganaepass.cgg.gov.in/",
      verification_status: "verified",
      last_verified_at: "2026-12-01T00:00:00Z",
      documents: [
        {
          id: "doc-1",
          document_name: "Bonafide Certificate",
          description: "Institution proof",
          is_mandatory: true,
        },
      ],
    });

    renderDiscoveryRoutes("/discover");

    expect(await screen.findByText(/discover government schemes, karthik rao/i)).toBeInTheDocument();

    const queryBox = screen.getByLabelText(/ask the scheme discovery agent/i);
    await user.type(
      queryBox,
      "I am an undergraduate student from Telangana. Show me government education assistance schemes."
    );
    await user.click(screen.getByRole("button", { name: /discover schemes/i }));

    await waitFor(() => {
      expect(schemeService.searchSchemesWithAgent).toHaveBeenCalledTimes(1);
    });

    expect(
      await screen.findByText("Telangana ePASS Post-Matric Scholarship")
    ).toBeInTheDocument();
    expect(screen.getByText(/matches your telangana residence/i)).toBeInTheDocument();
    expect(screen.queryByRole("link", { name: /official website/i })).not.toBeInTheDocument();

    await user.click(screen.getByRole("link", { name: /view details/i }));

    expect(
      await screen.findByRole("button", { name: /check my eligibility/i })
    ).toBeInTheDocument();
    expect(screen.getByText("Bonafide Certificate")).toBeInTheDocument();

    eligibilityService.getSchemeRequirements.mockResolvedValue({
      scheme_id: "scheme-101",
      scheme_name: "Telangana ePASS Post-Matric Scholarship",
      description: "State scholarship portal for Telangana students.",
      department: "Government of Telangana",
      category: "Education",
      applicable_state: "Telangana",
      eligibility_summary: "Telangana domicile post-matric students.",
      official_url: "https://telanganaepass.cgg.gov.in/",
      rule_version: 1,
      rules: [],
    });
    eligibilityService.analyzeEligibility.mockResolvedValue({
      id: "assess-1",
      scheme_id: "scheme-101",
      scheme_name: "Telangana ePASS Post-Matric Scholarship",
      department: "Government of Telangana",
      official_url: "https://telanganaepass.cgg.gov.in/",
      overall_result: "NEEDS_MANUAL_REVIEW",
      evaluated_at: "2026-12-16T00:00:00Z",
      rule_version: 1,
      simple_explanation: "Rules require manual verification.",
      details: [],
      satisfied_conditions: [],
      unsatisfied_conditions: [],
      missing_information: [],
      manual_review_conditions: [],
      recommendations: ["Check official guidelines."],
      official_source_urls: ["https://telanganaepass.cgg.gov.in/"],
      agent_stages: [],
      disclaimer: "Preliminary guidance only.",
      created_at: "2026-12-16T00:00:00Z",
    });

    await user.click(screen.getByRole("button", { name: /check my eligibility/i }));
    expect(await screen.findByText(/eligibility checker/i)).toBeInTheDocument();
    expect(await screen.findByText(/needs manual review/i)).toBeInTheDocument();
  });

  it("shows error banner and retry button when discovery fails", async () => {
    const user = userEvent.setup();
    schemeService.discoverSchemes.mockRejectedValueOnce({
      response: { data: { error: { message: "Discovery service temporarily unavailable." } } },
    });

    renderDiscoveryRoutes("/discover");

    await screen.findByText(/discover government schemes/i);
    await user.click(screen.getByRole("button", { name: /discover schemes/i }));

    expect(
      await screen.findByText(/discovery service temporarily unavailable/i)
    ).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /retry discovery/i })).toBeInTheDocument();
  });

  it("shows eligible schemes according to citizen occupation role with Apply Now link", async () => {
    const user = userEvent.setup();
    schemeService.getEligibleSchemes
      .mockResolvedValueOnce({
        occupation_category: "student",
        has_profile: true,
        items: [
          {
            id: "scheme-101",
            scheme_name: "Telangana ePASS Post-Matric Scholarship",
            department: "Government of Telangana",
            scheme_level: "state",
            applicable_state: "Telangana",
            category: "Education",
            benefits: "Tuition fee reimbursement.",
            eligibility_summary: "Students in Telangana.",
            verification_status: "verified",
            eligibility_match: "occupation_match",
            match_reason: "Eligible for Student occupation role.",
          },
        ],
        total: 1,
      })
      .mockResolvedValueOnce({
        occupation_category: "farmer",
        has_profile: true,
        items: [
          {
            id: "scheme-202",
            scheme_name: "PM-KISAN Samman Nidhi",
            department: "Ministry of Agriculture",
            scheme_level: "central",
            applicable_state: null,
            category: "Agriculture",
            benefits: "Rs. 6,000 per year.",
            eligibility_summary: "Farmer families.",
            verification_status: "verified",
            eligibility_match: "occupation_match",
            match_reason: "Eligible for Farmer occupation role.",
          },
        ],
        total: 1,
      });

    renderDiscoveryRoutes("/discover");

    expect(await screen.findByText(/Eligible Schemes to Apply \(Student\)/i)).toBeInTheDocument();
    expect(screen.getByText(/Telangana ePASS Post-Matric Scholarship/i)).toBeInTheDocument();
    expect(screen.getByRole("link", { name: /Apply Now/i })).toHaveAttribute(
      "href",
      "/schemes/scheme-101/apply"
    );

    await user.selectOptions(screen.getByLabelText(/Occupation Role/i), "farmer");
    expect(await screen.findByText(/PM-KISAN Samman Nidhi/i)).toBeInTheDocument();
  });

  it("does not display the Needs Review badge on citizen scheme cards", async () => {
    schemeService.getEligibleSchemes.mockResolvedValue({
      occupation_category: "farmer",
      has_profile: true,
      items: [
        {
          id: "scheme-rythu",
          scheme_name: "Telangana Farmer Agriculture Investment Support (Rythu Bandhu / Rythu Bharosa)",
          department: "Department of Agriculture, Government of Telangana",
          scheme_level: "state",
          applicable_state: "Telangana",
          category: "Agriculture",
          benefits: "Seasonal crop investment assistance.",
          eligibility_summary: "Landholding farmers in Telangana.",
          verification_status: "needs_review",
          eligibility_match: "occupation_match",
          match_reason: "Matches Farmer occupation criteria.",
        },
      ],
      total: 1,
    });

    renderDiscoveryRoutes("/discover");

    expect(
      await screen.findByText(/Telangana Farmer Agriculture Investment Support/i)
    ).toBeInTheDocument();
    expect(screen.queryByText(/Needs Review/i)).not.toBeInTheDocument();
  });
});
