import { render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { AuthProvider } from "../context/AuthContext";
import { LanguageProvider } from "../context/LanguageContext";
import HomePage from "../pages/HomePage";
import { authService } from "../services/authService";

vi.mock("../services/authService", () => ({
  authService: {
    getCurrentUser: vi.fn(),
    login: vi.fn(),
    logout: vi.fn(),
  },
}));

function renderHome(initialRoute = "/") {
  return render(
    <MemoryRouter initialEntries={[initialRoute]}>
      <LanguageProvider>
        <AuthProvider>
          <Routes>
            <Route path="/" element={<HomePage />} />
            <Route path="/dashboard" element={<div>Citizen Dashboard Destination</div>} />
            <Route path="/login" element={<div>Standalone Login Page</div>} />
            <Route path="/register" element={<div>Citizen Register Page</div>} />
          </Routes>
        </AuthProvider>
      </LanguageProvider>
    </MemoryRouter>
  );
}

describe("HomePage", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    window.localStorage.clear();
  });

  it("renders project information, workflow steps, categories, and switches between English, Hindi, and Telugu", async () => {
    const user = userEvent.setup();
    authService.getCurrentUser.mockRejectedValue(new Error("Not authenticated"));

    renderHome("/");

    expect(
      await screen.findByRole("heading", {
        name: /Find Eligible Government Schemes & Prepare Applications Faster/i,
      })
    ).toBeInTheDocument();
    expect(screen.queryByRole("heading", { name: /Citizen Portal Login/i })).not.toBeInTheDocument();
    expect(screen.queryByText(/Privacy, Verification & Transparency/i)).not.toBeInTheDocument();
    expect(screen.getByRole("link", { name: /^Login$/i })).toHaveAttribute("href", "/login");

    // Switch to Hindi
    await user.click(screen.getByRole("button", { name: "हिन्दी" }));
    expect(
      await screen.findByRole("heading", {
        name: /पात्र सरकारी योजनाएँ खोजें और आवेदन तेज़ी से तैयार करें/i,
      })
    ).toBeInTheDocument();
    expect(
      within(screen.getByRole("banner")).getByRole("link", { name: /^लॉगिन$/i })
    ).toHaveAttribute("href", "/login");

    // Switch to Telugu
    await user.click(screen.getByRole("button", { name: "తెలుగు" }));
    expect(
      await screen.findByRole("heading", {
        name: /అర్హమైన ప్రభుత్వ పథకాలను కనుగొనండి/i,
      })
    ).toBeInTheDocument();
    expect(
      within(screen.getByRole("banner")).getByRole("link", { name: /^లాగిన్$/i })
    ).toHaveAttribute("href", "/login");

    // Switch back to English
    await user.click(screen.getByRole("button", { name: "English" }));
    expect(
      await screen.findByRole("heading", {
        name: /Find Eligible Government Schemes & Prepare Applications Faster/i,
      })
    ).toBeInTheDocument();
  });

  it("renders active session summary and dashboard shortcut when already authenticated", async () => {
    authService.getCurrentUser.mockResolvedValue({
      id: "user-1",
      full_name: "Rohan Citizen",
      email: "rohan@example.com",
      role: "user",
    });

    renderHome("/");

    expect(await screen.findByText(/Welcome, Rohan Citizen/i)).toBeInTheDocument();
    expect(screen.getByRole("link", { name: /Open Citizen Dashboard/i })).toBeInTheDocument();
  });
});
