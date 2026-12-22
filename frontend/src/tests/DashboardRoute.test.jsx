import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { beforeEach, describe, expect, it, vi } from "vitest";
import ProtectedRoute from "../components/ProtectedRoute";
import { AuthProvider } from "../context/AuthContext";
import DashboardPage from "../pages/DashboardPage";
import HomePage from "../pages/HomePage";
import LoginPage from "../pages/LoginPage";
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
  },
}));

describe("Protected Dashboard & Logout", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    profileService.getMyProfile.mockResolvedValue(null);
    profileService.getCompletion.mockResolvedValue({
      has_profile: false,
      percentage: 0,
      sections: {},
    });
  });

  it("redirects unauthenticated users from /dashboard to /login", async () => {
    authService.getCurrentUser.mockRejectedValue(new Error("Not authenticated"));

    render(
      <MemoryRouter initialEntries={["/dashboard"]}>
        <AuthProvider>
          <Routes>
            <Route path="/login" element={<LoginPage />} />
            <Route
              path="/dashboard"
              element={
                <ProtectedRoute>
                  <DashboardPage />
                </ProtectedRoute>
              }
            />
          </Routes>
        </AuthProvider>
      </MemoryRouter>
    );

    expect(
      await screen.findByRole("heading", { name: /citizen portal sign in/i })
    ).toBeInTheDocument();
  });

  it("logs out authenticated users and redirects to the home page", async () => {
    const user = userEvent.setup();
    authService.getCurrentUser.mockResolvedValue({
      id: "user-1",
      full_name: "Rohan Verma",
      email: "rohan@example.com",
      mobile_number: "9123456789",
      role: "user",
      profile: {
        preferred_language: "en",
        profile_completion_percentage: 20,
      },
    });
    authService.logout.mockResolvedValue({ message: "Logged out successfully." });

    render(
      <MemoryRouter initialEntries={["/dashboard"]}>
        <AuthProvider>
          <Routes>
            <Route path="/" element={<HomePage />} />
            <Route path="/login" element={<LoginPage />} />
            <Route
              path="/dashboard"
              element={
                <ProtectedRoute>
                  <DashboardPage />
                </ProtectedRoute>
              }
            />
          </Routes>
        </AuthProvider>
      </MemoryRouter>
    );

    expect(await screen.findByText(/welcome, rohan verma/i)).toBeInTheDocument();

    await user.click(screen.getByRole("button", { name: /^logout$/i }));

    await waitFor(() => {
      expect(authService.logout).toHaveBeenCalledTimes(1);
    });
    expect(
      await screen.findByRole("link", { name: /^how it works$/i })
    ).toBeInTheDocument();
    expect(screen.getByRole("link", { name: /^login$/i })).toBeInTheDocument();
    expect(
      screen.queryByRole("heading", { name: /citizen portal sign in/i })
    ).not.toBeInTheDocument();
  });
});
