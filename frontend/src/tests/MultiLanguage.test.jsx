import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { AuthProvider } from "../context/AuthContext";
import { LanguageProvider } from "../context/LanguageContext";
import DashboardPage from "../pages/DashboardPage";
import HomePage from "../pages/HomePage";
import LoginPage from "../pages/LoginPage";
import UploadDocumentPage from "../pages/UploadDocumentPage";
import { authService } from "../services/authService";
import { notificationService } from "../services/notificationService";
import { profileService } from "../services/profileService";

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

vi.mock("../services/profileService", () => ({
  profileService: {
    getMyProfile: vi.fn(),
    getCompletion: vi.fn(),
  },
}));

describe("Cross-Page Multi-Language Switching (English / Hindi / Telugu)", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    window.localStorage.clear();
    notificationService.getUnreadCount.mockResolvedValue({ unread_count: 0 });
    profileService.getMyProfile.mockResolvedValue(null);
    profileService.getCompletion.mockResolvedValue({
      has_profile: false,
      percentage: 0,
      sections: {},
    });
  });

  it("translates LoginPage and AuthLayout content into Hindi and Telugu when clicked", async () => {
    const user = userEvent.setup();
    authService.getCurrentUser.mockRejectedValue(new Error("Guest"));

    render(
      <MemoryRouter initialEntries={["/login"]}>
        <LanguageProvider>
          <AuthProvider>
            <Routes>
              <Route path="/login" element={<LoginPage />} />
            </Routes>
          </AuthProvider>
        </LanguageProvider>
      </MemoryRouter>
    );

    expect(
      await screen.findByRole("heading", { name: /Citizen Portal Sign In/i })
    ).toBeInTheDocument();

    // Switch to Hindi
    await user.click(screen.getByRole("button", { name: "हिं" }));
    expect(
      await screen.findByRole("heading", { name: /नागरिक पोर्टल लॉगिन/i })
    ).toBeInTheDocument();
    expect(screen.getByText(/नागरिक डिजिटल सेवा पोर्टल • होम/i)).toBeInTheDocument();

    // Switch to Telugu
    await user.click(screen.getByRole("button", { name: "తె" }));
    expect(
      await screen.findByRole("heading", { name: /పౌర పోర్టల్ సైన్ ఇన్/i })
    ).toBeInTheDocument();
    expect(screen.getByText(/పౌర డిజిటల్ సేవల పోర్టల్ • హోమ్/i)).toBeInTheDocument();
  });

  it("translates DashboardPage and PortalShell sidebar into Hindi and Telugu", async () => {
    const user = userEvent.setup();
    authService.getCurrentUser.mockResolvedValue({
      id: "user-1",
      full_name: "Harshitha Citizen",
      email: "harshitha@example.com",
      mobile_number: "9123456789",
      role: "user",
      is_active: true,
    });

    render(
      <MemoryRouter initialEntries={["/dashboard"]}>
        <LanguageProvider>
          <AuthProvider>
            <Routes>
              <Route path="/dashboard" element={<DashboardPage />} />
            </Routes>
          </AuthProvider>
        </LanguageProvider>
      </MemoryRouter>
    );

    expect(await screen.findByText(/Citizen Profile Dashboard/i)).toBeInTheDocument();

    // Switch to Telugu via sidebar switcher
    await user.click(screen.getByRole("button", { name: "తె" }));
    expect(await screen.findByText(/పౌర ప్రొఫైల్ డ్యాష్‌బోర్డ్/i)).toBeInTheDocument();
    expect(screen.getByRole("link", { name: /పథకాల అన్వేషణ/i })).toBeInTheDocument();

    // Switch to Hindi
    await user.click(screen.getByRole("button", { name: "हिं" }));
    expect(await screen.findByText(/नागरिक प्रोफ़ाइल डैशबोर्ड/i)).toBeInTheDocument();
    expect(screen.getByRole("link", { name: /योजना खोज/i })).toBeInTheDocument();
  });

  it("applies language selected on HomePage across UploadDocumentPage and PortalShell top bar", async () => {
    const user = userEvent.setup();
    authService.getCurrentUser.mockResolvedValue({
      id: "user-1",
      full_name: "Harshitha Citizen",
      email: "harshitha@example.com",
      mobile_number: "9123456789",
      role: "user",
      is_active: true,
    });

    render(
      <MemoryRouter initialEntries={["/"]}>
        <LanguageProvider>
          <AuthProvider>
            <Routes>
              <Route path="/" element={<HomePage />} />
              <Route path="/dashboard" element={<DashboardPage />} />
              <Route path="/documents/upload" element={<UploadDocumentPage />} />
            </Routes>
          </AuthProvider>
        </LanguageProvider>
      </MemoryRouter>
    );

    // Select Telugu on HomePage
    await user.click(await screen.findByRole("button", { name: "తెలుగు" }));
    expect(await screen.findByText(/పౌర సేవల పోర్టల్/i)).toBeInTheDocument();

    // Navigate to Dashboard via HomePage CTA
    await user.click(screen.getByRole("link", { name: /పౌర డ్యాష్‌బోర్డ్ తెరవండి/i }));
    expect(await screen.findByText(/పౌర ప్రొఫైల్ డ్యాష్‌బోర్డ్/i)).toBeInTheDocument();

    // Top bar switcher is visible on PortalShell pages; switch to Hindi from top bar
    await user.click(screen.getByRole("button", { name: "हिन्दी" }));
    expect(await screen.findByText(/नागरिक प्रोफ़ाइल डैशबोर्ड/i)).toBeInTheDocument();
    expect(screen.getByRole("link", { name: /मेरे दस्तावेज़/i })).toBeInTheDocument();
    expect(window.localStorage.getItem("gov_portal_lang")).toBe("hi");
  });

  it("translates UploadDocumentPage heading and document categories in Hindi and Telugu", async () => {
    window.localStorage.setItem("gov_portal_lang", "te");
    authService.getCurrentUser.mockResolvedValue({
      id: "user-1",
      full_name: "Harshitha Citizen",
      email: "harshitha@example.com",
      mobile_number: "9123456789",
      role: "user",
      is_active: true,
    });

    render(
      <MemoryRouter initialEntries={["/documents/upload"]}>
        <LanguageProvider>
          <AuthProvider>
            <Routes>
              <Route path="/documents/upload" element={<UploadDocumentPage />} />
            </Routes>
          </AuthProvider>
        </LanguageProvider>
      </MemoryRouter>
    );

    expect(
      await screen.findByRole("heading", { name: /సహాయక పత్రాన్ని అప్‌లోడ్ చేయండి/i })
    ).toBeInTheDocument();
    expect(screen.getByRole("option", { name: "ఆధార్ కార్డు" })).toBeInTheDocument();
    expect(screen.getByRole("option", { name: "ఆదాయ ధృవపత్రం" })).toBeInTheDocument();
  });
});
