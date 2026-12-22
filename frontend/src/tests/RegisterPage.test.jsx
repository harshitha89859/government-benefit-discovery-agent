import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { AuthProvider } from "../context/AuthContext";
import LoginPage from "../pages/LoginPage";
import RegisterPage from "../pages/RegisterPage";
import { authService } from "../services/authService";

vi.mock("../services/authService", () => ({
  authService: {
    getCurrentUser: vi.fn(),
    register: vi.fn(),
    login: vi.fn(),
    logout: vi.fn(),
  },
}));

function renderRegisterFlow() {
  return render(
    <MemoryRouter initialEntries={["/register"]}>
      <AuthProvider>
        <Routes>
          <Route path="/register" element={<RegisterPage />} />
          <Route path="/login" element={<LoginPage />} />
        </Routes>
      </AuthProvider>
    </MemoryRouter>
  );
}

describe("RegisterPage", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    authService.getCurrentUser.mockRejectedValue(new Error("Not authenticated"));
  });

  it("validates invalid email, password mismatch, and terms acceptance", async () => {
    const user = userEvent.setup();
    renderRegisterFlow();

    await user.type(screen.getByLabelText(/full name/i), "Aarav Sharma");
    await user.type(screen.getByLabelText(/email address/i), "invalid-email");
    await user.type(screen.getByLabelText(/mobile number/i), "9876543210");
    await user.type(screen.getByLabelText(/^password \*/i), "Citizen@123");
    await user.type(screen.getByLabelText(/confirm password/i, { selector: "input" }), "Mismatch@123");
    await user.click(screen.getByRole("button", { name: /register/i }));

    expect(screen.getByText(/please enter a valid email address/i)).toBeInTheDocument();
    expect(screen.getByText(/passwords do not match/i)).toBeInTheDocument();
    expect(screen.getByText(/must accept the terms/i)).toBeInTheDocument();
    expect(authService.register).not.toHaveBeenCalled();
  });

  it("toggles password visibility and redirects to login on successful registration", async () => {
    const user = userEvent.setup();
    authService.register.mockResolvedValue({
      message: "Registration successful. Please sign in to continue.",
      user: {
        id: "user-1",
        full_name: "Aarav Sharma",
        email: "aarav@example.com",
      },
    });

    renderRegisterFlow();

    const passwordInput = screen.getByLabelText(/^password \*/i);
    expect(passwordInput).toHaveAttribute("type", "password");
    await user.click(screen.getByRole("button", { name: /show password/i }));
    expect(passwordInput).toHaveAttribute("type", "text");

    await user.type(screen.getByLabelText(/full name/i), "Aarav Sharma");
    await user.type(screen.getByLabelText(/email address/i), "aarav@example.com");
    await user.type(screen.getByLabelText(/mobile number/i), "9876543210");
    await user.type(passwordInput, "Citizen@123");
    await user.type(screen.getByLabelText(/confirm password/i, { selector: "input" }), "Citizen@123");
    await user.click(screen.getByRole("checkbox"));
    await user.click(screen.getByRole("button", { name: /register/i }));

    await waitFor(() => {
      expect(authService.register).toHaveBeenCalledWith({
        full_name: "Aarav Sharma",
        email: "aarav@example.com",
        mobile_number: "9876543210",
        password: "Citizen@123",
        confirm_password: "Citizen@123",
        accept_terms: true,
      });
    });

    await waitFor(() => {
      expect(screen.getByRole("heading", { name: /citizen portal sign in/i })).toBeInTheDocument();
    });
    expect(screen.getByText(/registration successful/i)).toBeInTheDocument();
  });

  it("displays API conflict errors such as duplicate email", async () => {
    const user = userEvent.setup();
    authService.register.mockRejectedValue({
      response: {
        status: 409,
        data: {
          error: {
            message: "An account with this email address is already registered.",
          },
        },
      },
    });

    renderRegisterFlow();

    await user.type(screen.getByLabelText(/full name/i), "Aarav Sharma");
    await user.type(screen.getByLabelText(/email address/i), "aarav@example.com");
    await user.type(screen.getByLabelText(/mobile number/i), "9876543210");
    await user.type(screen.getByLabelText(/^password \*/i), "Citizen@123");
    await user.type(screen.getByLabelText(/confirm password/i, { selector: "input" }), "Citizen@123");
    await user.click(screen.getByRole("checkbox"));
    await user.click(screen.getByRole("button", { name: /register/i }));

    expect(
      await screen.findByText(/an account with this email address is already registered/i)
    ).toBeInTheDocument();
  });
});
