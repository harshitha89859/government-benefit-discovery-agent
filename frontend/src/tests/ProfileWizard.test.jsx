import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { beforeEach, describe, expect, it, vi } from "vitest";
import ProtectedRoute from "../components/ProtectedRoute";
import { AuthProvider } from "../context/AuthContext";
import DashboardPage from "../pages/DashboardPage";
import ProfileWizardPage from "../pages/ProfileWizardPage";
import { authService } from "../services/authService";
import { profileService } from "../services/profileService";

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
    getCompletion: vi.fn(),
    createProfile: vi.fn(),
    updateProfile: vi.fn(),
    getFamilyMembers: vi.fn(),
    addFamilyMember: vi.fn(),
    updateFamilyMember: vi.fn(),
    deleteFamilyMember: vi.fn(),
  },
}));

const MOCK_USER = {
  id: "user-1",
  full_name: "Ananya Reddy",
  email: "ananya@example.com",
  mobile_number: "9876543210",
  role: "user",
  is_verified: false,
  profile: {
    preferred_language: "en",
    profile_completion_percentage: 20,
  },
};

function renderProfileApp(initialRoute = "/profile/edit") {
  return render(
    <MemoryRouter initialEntries={[initialRoute]}>
      <AuthProvider>
        <Routes>
          <Route
            path="/dashboard"
            element={
              <ProtectedRoute>
                <DashboardPage />
              </ProtectedRoute>
            }
          />
          <Route
            path="/profile/edit"
            element={
              <ProtectedRoute>
                <ProfileWizardPage />
              </ProtectedRoute>
            }
          />
        </Routes>
      </AuthProvider>
    </MemoryRouter>
  );
}

describe("Module 2: Citizen Profile Multi-Step Wizard & Dashboard", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    authService.getCurrentUser.mockResolvedValue(MOCK_USER);
    profileService.getMyProfile.mockResolvedValue(null);
    profileService.getCompletion.mockResolvedValue({
      has_profile: false,
      percentage: 0,
      sections: {
        personal: "pending",
        location: "pending",
        education: "pending",
        occupation: "pending",
        income: "pending",
        family: "optional",
      },
    });
  });

  it("validates steps, preserves data across Previous/Next navigation, manages staged family, and submits profile", async () => {
    const user = userEvent.setup();
    profileService.createProfile.mockResolvedValue({ id: "profile-1" });
    profileService.addFamilyMember.mockResolvedValue({ id: "fam-1" });

    renderProfileApp("/profile/edit");

    expect(await screen.findByRole("heading", { name: /complete citizen profile/i })).toBeInTheDocument();

    // Step 1 validation: cannot proceed without DOB
    await user.click(screen.getByRole("button", { name: /^next$/i }));
    expect(screen.getByText(/date of birth is required/i)).toBeInTheDocument();

    // Enter valid DOB -> displays auto-calculated age
    await user.type(screen.getByLabelText(/date of birth/i), "1999-03-20");
    expect(screen.getByText(/age:/i)).toBeInTheDocument();
    await user.selectOptions(screen.getByLabelText(/gender/i), "female");
    await user.click(screen.getByRole("button", { name: /^next$/i }));

    // Step 2: Location (Telangana -> Hyderabad, test invalid PIN first)
    expect(screen.getByRole("heading", { name: /location information/i })).toBeInTheDocument();
    await user.selectOptions(screen.getByLabelText(/district/i), "Hyderabad");
    await user.type(screen.getByLabelText(/pin code/i), "0123");
    await user.click(screen.getByRole("button", { name: /^next$/i }));
    expect(screen.getByText(/6-digit indian postal code/i)).toBeInTheDocument();

    // Fix PIN code and test Previous/Next data preservation
    const pinInput = screen.getByLabelText(/pin code/i);
    await user.clear(pinInput);
    await user.type(pinInput, "500032");
    await user.click(screen.getByRole("button", { name: /^previous$/i }));
    expect(screen.getByLabelText(/date of birth/i)).toHaveValue("1999-03-20");

    await user.click(screen.getByRole("button", { name: /^next$/i }));
    expect(screen.getByLabelText(/pin code/i)).toHaveValue("500032");
    await user.click(screen.getByRole("button", { name: /^next$/i }));

    // Step 3: Education
    expect(screen.getByRole("heading", { name: /education information/i })).toBeInTheDocument();
    await user.selectOptions(screen.getByLabelText(/highest educational qualification/i), "undergraduate");
    await user.click(screen.getByRole("button", { name: /^next$/i }));

    // Step 4: Occupation (conditional fields appear for private_employee)
    expect(screen.getByRole("heading", { name: /occupation information/i })).toBeInTheDocument();
    await user.selectOptions(screen.getByLabelText(/occupation category/i), "private_employee");
    expect(screen.getByLabelText(/organization \/ business name/i)).toBeInTheDocument();
    await user.type(screen.getByLabelText(/organization \/ business name/i), "GovTech India");
    await user.click(screen.getByRole("button", { name: /^next$/i }));

    // Step 5: Income (negative validation then Prefer not to disclose)
    expect(screen.getByRole("heading", { name: /income information/i })).toBeInTheDocument();
    await user.type(screen.getByLabelText(/annual family income/i), "-500");
    await user.click(screen.getByRole("button", { name: /^next$/i }));
    expect(screen.getByText(/cannot be negative/i)).toBeInTheDocument();

    await user.selectOptions(
      screen.getByLabelText(/income disclosure preference/i),
      "prefer_not_to_disclose"
    );
    await user.click(screen.getByRole("button", { name: /^next$/i }));

    // Step 6: Family (add staged member, then delete with confirmation, then add final member)
    expect(screen.getByRole("heading", { name: /family information/i })).toBeInTheDocument();
    await user.click(screen.getByRole("button", { name: /add family member/i }));
    await user.type(screen.getByLabelText(/full name/i), "Lakshmi Reddy");
    await user.type(screen.getByLabelText(/age \(years\)/i), "52");
    await user.click(screen.getByRole("button", { name: /save member/i }));
    expect(screen.getByText("Lakshmi Reddy")).toBeInTheDocument();

    // Confirm delete flow
    await user.click(screen.getByRole("button", { name: /delete lakshmi reddy/i }));
    expect(screen.getByRole("dialog")).toBeInTheDocument();
    await user.click(screen.getByRole("button", { name: /yes, remove/i }));
    expect(screen.queryByText("Lakshmi Reddy")).not.toBeInTheDocument();

    // Add member to persist on submit
    await user.click(screen.getByRole("button", { name: /add family member/i }));
    await user.type(screen.getByLabelText(/full name/i), "Srinivas Reddy");
    await user.type(screen.getByLabelText(/age \(years\)/i), "58");
    await user.click(screen.getByRole("button", { name: /save member/i }));
    await user.click(screen.getByRole("button", { name: /^next$/i }));

    // Step 7: Review and Submit
    expect(screen.getByRole("heading", { name: /review & submit profile/i })).toBeInTheDocument();
    expect(screen.getByText(/srinivas reddy/i)).toBeInTheDocument();

    // Prepare dashboard mock for post-submit redirect
    profileService.getMyProfile.mockResolvedValue({
      id: "profile-1",
      user_id: "user-1",
      personal: {
        full_name: "Ananya Reddy",
        email: "ananya@example.com",
        mobile_number: "9876543210",
        email_verified: false,
        profile_verified: false,
        date_of_birth: "1999-03-20",
        age: 27,
        gender: "female",
        marital_status: null,
        preferred_language: "en",
      },
      location: {
        state: "Telangana",
        district: "Hyderabad",
        mandal: null,
        village_or_city: null,
        pincode: "500032",
        residential_address: null,
      },
      education: {
        highest_qualification: "undergraduate",
        current_education_status: null,
        course_name: null,
        institution_name: null,
        completion_year: null,
        currently_studying: null,
      },
      occupation: {
        occupation_category: "private_employee",
        occupation: null,
        employment_status: null,
        organization_name: "GovTech India",
        monthly_income: null,
      },
      income: {
        currency: "INR",
        annual_personal_income: null,
        annual_family_income: null,
        income_source: "prefer_not_to_disclose",
        income_category: "prefer_not_to_disclose",
        income_disclosure_status: "prefer_not_to_disclose",
      },
      family: {
        members: [
          {
            id: "fam-1",
            relationship: "mother",
            name: "Srinivas Reddy",
            age: 58,
            occupation: null,
            income: null,
            dependency_status: false,
          },
        ],
        member_count: 1,
        dependent_count: 0,
        declared_members_income_total: null,
      },
      completion: {
        has_profile: true,
        percentage: 100,
        sections: {
          personal: "completed",
          location: "completed",
          education: "completed",
          occupation: "completed",
          income: "completed",
          family: "completed",
        },
      },
    });
    profileService.getCompletion.mockResolvedValue({
      has_profile: true,
      percentage: 100,
      sections: {
        personal: "completed",
        location: "completed",
        education: "completed",
        occupation: "completed",
        income: "completed",
        family: "completed",
      },
    });

    await user.click(screen.getByRole("button", { name: /submit citizen profile/i }));

    await waitFor(() => {
      expect(profileService.createProfile).toHaveBeenCalledTimes(1);
      expect(profileService.addFamilyMember).toHaveBeenCalledTimes(1);
    });

    expect(await screen.findByText(/citizen profile created successfully/i)).toBeInTheDocument();
    expect(screen.getByText(/100% complete/i)).toBeInTheDocument();
    expect(screen.queryByText(/Self-declared/i)).not.toBeInTheDocument();
  });

  it("loads existing profile in edit mode and submits PUT update", async () => {
    const user = userEvent.setup();
    profileService.getMyProfile.mockResolvedValue({
      id: "profile-1",
      user_id: "user-1",
      personal: {
        full_name: "Ananya Reddy",
        email: "ananya@example.com",
        mobile_number: "9876543210",
        date_of_birth: "1999-03-20",
        gender: "female",
        marital_status: "single",
      },
      location: {
        state: "Telangana",
        district: "Hyderabad",
        mandal: "",
        village_or_city: "",
        pincode: "500032",
        residential_address: "",
      },
      education: {},
      occupation: {},
      income: { income_disclosure_status: "disclosed" },
      family: { members: [] },
    });
    profileService.updateProfile.mockResolvedValue({ id: "profile-1" });

    renderProfileApp("/profile/edit");

    expect(await screen.findByRole("heading", { name: /update citizen profile/i })).toBeInTheDocument();
    expect(screen.getByLabelText(/date of birth/i)).toHaveValue("1999-03-20");

    // Jump straight to Review step via step nav (validating step 1 passes)
    await user.click(screen.getByRole("button", { name: /7\. review/i }));
    await user.click(screen.getByRole("button", { name: /save profile changes/i }));

    await waitFor(() => {
      expect(profileService.updateProfile).toHaveBeenCalledTimes(1);
    });
  });
});
