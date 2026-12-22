import { useState } from "react";
import { ArrowLeft, KeyRound, Loader2 } from "lucide-react";
import { Link, useNavigate, useSearchParams } from "react-router-dom";
import AlertBanner from "../components/AlertBanner";
import AuthLayout from "../components/AuthLayout";
import PasswordInput from "../components/PasswordInput";
import { extractApiErrorMessage } from "../services/api";
import { authService } from "../services/authService";
import { validatePassword } from "../utils/validators";
import { useLanguage } from "../context/LanguageContext";

export default function ResetPasswordPage() {
  const { tr } = useLanguage();
  const [searchParams] = useSearchParams();
  const navigate = useNavigate();

  const tokenFromUrl = searchParams.get("token") || "";

  const [form, setForm] = useState({
    token: tokenFromUrl,
    new_password: "",
    confirm_password: "",
  });
  const [errors, setErrors] = useState({});
  const [apiError, setApiError] = useState("");
  const [successMessage, setSuccessMessage] = useState("");
  const [isSubmitting, setIsSubmitting] = useState(false);

  function handleChange(event) {
    const { name, value } = event.target;
    setForm((prev) => ({ ...prev, [name]: value }));
    if (errors[name]) setErrors((prev) => ({ ...prev, [name]: "" }));
    if (apiError) setApiError("");
  }

  function validateForm() {
    const nextErrors = {};
    if (!form.token.trim()) {
      nextErrors.token = "Reset token is required.";
    }
    const pwdErr = validatePassword(form.new_password);
    if (pwdErr) nextErrors.new_password = pwdErr;

    if (!form.confirm_password) {
      nextErrors.confirm_password = "Please confirm your new password.";
    } else if (form.new_password !== form.confirm_password) {
      nextErrors.confirm_password = "Passwords do not match.";
    }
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
      const response = await authService.resetPassword({
        token: form.token.trim(),
        new_password: form.new_password,
        confirm_password: form.confirm_password,
      });
      setSuccessMessage(
        response?.message || "Password reset successfully. Redirecting to login..."
      );
      setTimeout(() => {
        navigate("/login", {
          replace: true,
          state: { registrationSuccess: "Password reset complete. Sign in with your new password." },
        });
      }, 1500);
    } catch (error) {
      setApiError(extractApiErrorMessage(error, tr("Unable to reset password.")));
    } finally {
      setIsSubmitting(false);
    }
  }

  return (
    <AuthLayout
      title={tr("Reset Your Password")}
      subtitle="Create a new strong password for your citizen portal account."
    >
      <form onSubmit={handleSubmit} noValidate className="space-y-4">
        <AlertBanner variant="success" message={successMessage} />
        <AlertBanner variant="error" message={apiError} onDismiss={() => setApiError("")} />

        {!tokenFromUrl && (
          <div>
            <label htmlFor="reset-token" className="mb-1.5 block text-sm font-medium text-slate-700"> {tr("Reset Token")} <span className="text-red-600">*</span>
            </label>
            <input
              id="reset-token"
              name="token"
              type="text"
              value={form.token}
              onChange={handleChange}
              placeholder={tr("Paste the reset token from your email or dev logs")}
              required
              className={`w-full rounded-lg border bg-white px-3 py-2.5 text-sm text-slate-900 placeholder:text-slate-400 ${
                errors.token ? "border-red-400" : "border-slate-300 focus:border-gov-teal"
              }`}
            />
            {errors.token && <p className="mt-1 text-xs text-red-600">{errors.token}</p>}
          </div>
        )}

        <PasswordInput
          id="new_password"
          name="new_password"
          label={tr("New Password")}
          value={form.new_password}
          onChange={handleChange}
          placeholder={tr("Enter new password")}
          autoComplete="new-password"
          error={errors.new_password}
          helperText="Minimum 8 characters with uppercase, lowercase, number, and symbol."
        />

        <PasswordInput
          id="confirm_new_password"
          name="confirm_password"
          label={tr("Confirm New Password")}
          value={form.confirm_password}
          onChange={handleChange}
          placeholder={tr("Re-enter new password")}
          autoComplete="new-password"
          error={errors.confirm_password}
        />

        <button
          type="submit"
          disabled={isSubmitting}
          className="inline-flex w-full items-center justify-center gap-2 rounded-lg bg-gov-navy px-4 py-2.5 text-sm font-semibold text-white shadow-sm transition hover:bg-gov-blue disabled:cursor-not-allowed disabled:opacity-60"
        >
          {isSubmitting ? (
            <>
              <Loader2 className="h-4 w-4 animate-spin" aria-hidden="true" /> {tr("Updating Password...")} </>
          ) : (
            <>
              <KeyRound className="h-4 w-4" aria-hidden="true" /> {tr("Reset Password")} </>
          )}
        </button>

        <div className="pt-2 text-center">
          <Link
            to="/login"
            className="inline-flex items-center gap-1.5 text-sm font-medium text-gov-teal hover:text-gov-tealDark"
          >
            <ArrowLeft className="h-4 w-4" aria-hidden="true" /> {tr("Back to Sign In")} </Link>
        </div>
      </form>
    </AuthLayout>
  );
}
