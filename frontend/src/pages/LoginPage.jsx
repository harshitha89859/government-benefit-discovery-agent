import { useState } from "react";
import { Loader2, LogIn, Mail } from "lucide-react";
import { Link, useLocation, useNavigate } from "react-router-dom";
import AlertBanner from "../components/AlertBanner";
import AuthLayout from "../components/AuthLayout";
import PasswordInput from "../components/PasswordInput";
import { useAuth } from "../context/AuthContext";
import { extractApiErrorMessage } from "../services/api";
import { validateEmail } from "../utils/validators";
import { useLanguage } from "../context/LanguageContext";

export default function LoginPage() {
  const { tr } = useLanguage();
  const navigate = useNavigate();
  const location = useLocation();
  const { loginUser, sessionNotice, clearSessionNotice } = useAuth();

  const initialSuccess = location.state?.registrationSuccess || "";
  const prefillEmail = location.state?.prefillEmail || "";
  const redirectPath = location.state?.from || "/dashboard";

  const [form, setForm] = useState({
    email: prefillEmail,
    password: "",
    remember_me: false,
  });
  const [errors, setErrors] = useState({});
  const [apiError, setApiError] = useState("");
  const [successMessage, setSuccessMessage] = useState(initialSuccess);
  const [isSubmitting, setIsSubmitting] = useState(false);

  function handleChange(event) {
    const { name, value, type, checked } = event.target;
    setForm((prev) => ({
      ...prev,
      [name]: type === "checkbox" ? checked : value,
    }));
    if (errors[name]) {
      setErrors((prev) => ({ ...prev, [name]: "" }));
    }
    if (apiError) setApiError("");
    if (sessionNotice) clearSessionNotice();
  }

  function validateForm() {
    const nextErrors = {};
    const emailErr = validateEmail(form.email);
    if (emailErr) nextErrors.email = emailErr;
    if (!form.password) nextErrors.password = "Password is required.";
    setErrors(nextErrors);
    return Object.keys(nextErrors).length === 0;
  }

  async function handleSubmit(event) {
    event.preventDefault();
    setApiError("");
    setSuccessMessage("");

    if (!validateForm()) return;

    setIsSubmitting(true);
    try {
      await loginUser({
        email: form.email.trim().toLowerCase(),
        password: form.password,
        remember_me: form.remember_me,
      });
      navigate(redirectPath, { replace: true });
    } catch (error) {
      setApiError(extractApiErrorMessage(error, tr("Invalid email address or password.")));
    } finally {
      setIsSubmitting(false);
    }
  }

  return (
    <AuthLayout
      title={tr("Citizen Portal Sign In")}
      subtitle="Access your Government Benefit Discovery dashboard securely."
    >
      <form onSubmit={handleSubmit} noValidate className="space-y-4">
        <AlertBanner
          variant="success"
          message={successMessage}
          onDismiss={() => setSuccessMessage("")}
        />
        <AlertBanner
          variant="info"
          message={sessionNotice}
          onDismiss={clearSessionNotice}
        />
        <AlertBanner variant="error" message={apiError} onDismiss={() => setApiError("")} />

        <div>
          <label htmlFor="login-email" className="mb-1.5 block text-sm font-medium text-slate-700"> {tr("Email Address")} <span className="text-red-600">*</span>
          </label>
          <div className="relative">
            <Mail
              className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400"
              aria-hidden="true"
            />
            <input
              id="login-email"
              name="email"
              type="email"
              value={form.email}
              onChange={handleChange}
              placeholder="you@example.com"
              autoComplete="email"
              required
              aria-invalid={Boolean(errors.email)}
              className={`w-full rounded-lg border bg-white py-2.5 pl-10 pr-3 text-sm text-slate-900 placeholder:text-slate-400 ${
                errors.email ? "border-red-400" : "border-slate-300 focus:border-gov-teal"
              }`}
            />
          </div>
          {errors.email && <p className="mt-1 text-xs text-red-600">{errors.email}</p>}
        </div>

        <PasswordInput
          id="login-password"
          name="password"
          label={tr("Password")}
          value={form.password}
          onChange={handleChange}
          placeholder={tr("Enter your password")}
          autoComplete="current-password"
          error={errors.password}
        />

        <div className="flex items-center justify-between text-sm">
          <label className="flex items-center gap-2 text-slate-700 cursor-pointer">
            <input
              id="remember_me"
              name="remember_me"
              type="checkbox"
              checked={form.remember_me}
              onChange={handleChange}
              className="h-4 w-4 rounded border-slate-300 text-gov-teal focus:ring-gov-teal"
            />
            <span>{tr("Remember me")}</span>
          </label>

          <Link
            to="/forgot-password"
            className="font-medium text-gov-teal hover:text-gov-tealDark"
          > {tr("Forgot Password?")} </Link>
        </div>

        <button
          type="submit"
          disabled={isSubmitting}
          className="inline-flex w-full items-center justify-center gap-2 rounded-lg bg-gov-navy px-4 py-2.5 text-sm font-semibold text-white shadow-sm transition hover:bg-gov-blue disabled:cursor-not-allowed disabled:opacity-60"
        >
          {isSubmitting ? (
            <>
              <Loader2 className="h-4 w-4 animate-spin" aria-hidden="true" /> {tr("Signing In...")} </>
          ) : (
            <>
              <LogIn className="h-4 w-4" aria-hidden="true" /> {tr("Login")} </>
          )}
        </button>

        <p className="pt-2 text-center text-sm text-slate-600"> {tr("New to the portal?")}{" "}
          <Link to="/register" className="font-semibold text-gov-teal hover:text-gov-tealDark"> {tr("Create Account")} </Link>
        </p>
      </form>
    </AuthLayout>
  );
}
