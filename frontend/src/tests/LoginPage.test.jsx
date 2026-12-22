import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { beforeEach, describe, expect, it, vi } from "vitest";
import ProtectedRoute from "../components/ProtectedRoute";
import { AuthProvider } from "../context/AuthContext";
import DashboardPage from "../pages/DashboardPage";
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

function renderLoginFlow() {
  return render(
    <MemoryRouter initialEntries={["/login"]}>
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
}

describe("LoginPage", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    authService.getCurrentUser.mockRejectedValue(new Error("Unauthenticated"));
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

  it("logs in a citizen with Remember Me and redirects to dashboard", async () => {
    const user = userEvent.setup();
    authService.login.mockResolvedValue({
      message: "Login successful.",
      user: {
        id: "user-1",
        full_name: "Priya Nair",
        email: "priya@example.com",
        mobile_number: "9988776655",
        role: "user",
        profile: {
          preferred_language: "en",
          profile_completion_percentage: 20,
        },
      },
    });

    renderLoginFlow();

    await user.type(screen.getByLabelText(/email address/i), "priya@example.com");
    await user.type(screen.getByLabelText(/^password \*/i), "Citizen@123");
    await user.click(screen.getByLabelText(/remember me/i));
    await user.click(screen.getByRole("button", { name: /login/i }));

    await waitFor(() => {
      expect(authService.login).toHaveBeenCalledWith({
        email: "priya@example.com",
        password: "Citizen@123",
        remember_me: true,
      });
    });

    expect(await screen.findByText(/welcome, priya nair/i)).toBeInTheDocument();
    expect(await screen.findByText(/0% complete/i)).toBeInTheDocument();
  });

  it("shows server error on invalid credentials", async () => {
    const user = userEvent.setup();
    authService.login.mockRejectedValue({
      response: {
        status: 401,
        data: {
          error: {
            message: "Invalid email address or password.",
          },
        },
      },
    });

    renderLoginFlow();

    await user.type(screen.getByLabelText(/email address/i), "priya@example.com");
    await user.type(screen.getByLabelText(/^password \*/i), "Wrong@123");
    await user.click(screen.getByRole("button", { name: /login/i }));

    expect(await screen.findByText(/invalid email address or password/i)).toBeInTheDocument();
  });
});
