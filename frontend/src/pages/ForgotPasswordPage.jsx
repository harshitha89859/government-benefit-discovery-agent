import { useState } from "react";
import { ArrowLeft, Loader2, Mail, Send } from "lucide-react";
import { Link } from "react-router-dom";
import AlertBanner from "../components/AlertBanner";
import AuthLayout from "../components/AuthLayout";
import { extractApiErrorMessage } from "../services/api";
import { authService } from "../services/authService";
import { validateEmail } from "../utils/validators";
import { useLanguage } from "../context/LanguageContext";

export default function ForgotPasswordPage() {
  const { tr } = useLanguage();
  const [email, setEmail] = useState("");
  const [emailError, setEmailError] = useState("");
  const [apiError, setApiError] = useState("");
  const [successMessage, setSuccessMessage] = useState("");
  const [isSubmitting, setIsSubmitting] = useState(false);

  async function handleSubmit(event) {
    event.preventDefault();
    setApiError("");
    setSuccessMessage("");

    const validationErr = validateEmail(email);
    if (validationErr) {
      setEmailError(validationErr);
      return;
    }

    setIsSubmitting(true);
    try {
      const response = await authService.forgotPassword(email.trim().toLowerCase());
      setSuccessMessage(
        response?.message ||
          "If an account with that email exists, password reset instructions have been sent."
      );
    } catch (error) {
      setApiError(extractApiErrorMessage(error, tr("Unable to process password reset request.")));
    } finally {
      setIsSubmitting(false);
    }
  }

  return (
    <AuthLayout
      title={tr("Forgot Password")}
      subtitle="Enter your registered email address to receive a time-limited reset link."
    >
      <form onSubmit={handleSubmit} noValidate className="space-y-4">
        <AlertBanner variant="success" message={successMessage} />
        <AlertBanner variant="error" message={apiError} onDismiss={() => setApiError("")} />

        <div>
          <label htmlFor="forgot-email" className="mb-1.5 block text-sm font-medium text-slate-700"> {tr("Registered Email Address")} <span className="text-red-600">*</span>
          </label>
          <div className="relative">
            <Mail
              className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400"
              aria-hidden="true"
            />
            <input
              id="forgot-email"
              name="email"
              type="email"
              value={email}
              onChange={(e) => {
                setEmail(e.target.value);
                if (emailError) setEmailError("");
              }}
              placeholder="you@example.com"
              autoComplete="email"
              required
              className={`w-full rounded-lg border bg-white py-2.5 pl-10 pr-3 text-sm text-slate-900 placeholder:text-slate-400 ${
                emailError ? "border-red-400" : "border-slate-300 focus:border-gov-teal"
              }`}
            />
          </div>
          {emailError && <p className="mt-1 text-xs text-red-600">{emailError}</p>}
        </div>

        <button
          type="submit"
          disabled={isSubmitting}
          className="inline-flex w-full items-center justify-center gap-2 rounded-lg bg-gov-navy px-4 py-2.5 text-sm font-semibold text-white shadow-sm transition hover:bg-gov-blue disabled:cursor-not-allowed disabled:opacity-60"
        >
          {isSubmitting ? (
            <>
              <Loader2 className="h-4 w-4 animate-spin" aria-hidden="true" /> {tr("Sending Reset Link...")} </>
          ) : (
            <>
              <Send className="h-4 w-4" aria-hidden="true" /> {tr("Send Reset Instructions")} </>
          )}
        </button>

        {successMessage && (
          <p className="rounded-lg border border-slate-200 bg-slate-50 p-3 text-xs text-slate-600"> {tr("In local development without SMTP configured, inspect the backend server logs for the generated password reset link, or")}{" "}
            <Link to="/reset-password" className="font-semibold text-gov-teal underline"> {tr("enter your reset token here")} </Link>
            .
          </p>
        )}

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
