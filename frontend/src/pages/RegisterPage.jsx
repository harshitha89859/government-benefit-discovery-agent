import { useState } from "react";
import { ArrowRight, Loader2, Mail, Phone, User } from "lucide-react";
import { Link, useNavigate } from "react-router-dom";
import AlertBanner from "../components/AlertBanner";
import AuthLayout from "../components/AuthLayout";
import PasswordInput from "../components/PasswordInput";
import { extractApiErrorMessage } from "../services/api";
import { authService } from "../services/authService";
import {
  normalizeMobile,
  validateEmail,
  validateFullName,
  validateMobile,
  validatePassword,
} from "../utils/validators";
import { useLanguage } from "../context/LanguageContext";

export default function RegisterPage() {
  const { tr } = useLanguage();
  const navigate = useNavigate();

  const [form, setForm] = useState({
    full_name: "",
    email: "",
    mobile_number: "",
    password: "",
    confirm_password: "",
    accept_terms: false,
  });
  const [errors, setErrors] = useState({});
  const [apiError, setApiError] = useState("");
  const [isSubmitting, setIsSubmitting] = useState(false);

  function handleChange(event) {
    const { name, value, type, checked } = event.target;
    const nextValue = type === "checkbox" ? checked : value;
    setForm((prev) => ({ ...prev, [name]: nextValue }));
    if (errors[name]) {
      setErrors((prev) => ({ ...prev, [name]: "" }));
    }
    if (apiError) {
      setApiError("");
    }
  }

  function validateAll() {
    const nextErrors = {};
    const nameErr = validateFullName(form.full_name);
    if (nameErr) nextErrors.full_name = nameErr;

    const emailErr = validateEmail(form.email);
    if (emailErr) nextErrors.email = emailErr;

    const mobileErr = validateMobile(form.mobile_number);
    if (mobileErr) nextErrors.mobile_number = mobileErr;

    const passwordErr = validatePassword(form.password);
    if (passwordErr) nextErrors.password = passwordErr;

    if (!form.confirm_password) {
      nextErrors.confirm_password = "Please confirm your password.";
    } else if (form.password !== form.confirm_password) {
      nextErrors.confirm_password = "Passwords do not match.";
    }

    if (!form.accept_terms) {
      nextErrors.accept_terms = "You must accept the Terms and Conditions to continue.";
    }

    setErrors(nextErrors);
    return Object.keys(nextErrors).length === 0;
  }

  async function handleSubmit(event) {
    event.preventDefault();
    setApiError("");

    if (!validateAll()) {
      return;
    }

    setIsSubmitting(true);
    try {
      const payload = {
        full_name: form.full_name.trim(),
        email: form.email.trim().toLowerCase(),
        mobile_number: normalizeMobile(form.mobile_number),
        password: form.password,
        confirm_password: form.confirm_password,
        accept_terms: form.accept_terms,
      };
      const result = await authService.register(payload);
      navigate("/login", {
        replace: true,
        state: {
          registrationSuccess:
            result?.message || "Account created successfully. Please sign in to continue.",
          prefillEmail: payload.email,
        },
      });
    } catch (error) {
      setApiError(extractApiErrorMessage(error, tr("Unable to complete registration.")));
    } finally {
      setIsSubmitting(false);
    }
  }

  return (
    <AuthLayout
      title={tr("Create Citizen Account")}
      subtitle="Register to discover eligible government schemes and track applications."
    >
      <form onSubmit={handleSubmit} noValidate className="space-y-4">
        <AlertBanner variant="error" message={apiError} onDismiss={() => setApiError("")} />

        <div>
          <label htmlFor="full_name" className="mb-1.5 block text-sm font-medium text-slate-700"> {tr("Full Name")} <span className="text-red-600">*</span>
          </label>
          <div className="relative">
            <User
              className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400"
              aria-hidden="true"
            />
            <input
              id="full_name"
              name="full_name"
              type="text"
              value={form.full_name}
              onChange={handleChange}
              placeholder="e.g., Aarav Sharma"
              autoComplete="name"
              required
              aria-invalid={Boolean(errors.full_name)}
              className={`w-full rounded-lg border bg-white py-2.5 pl-10 pr-3 text-sm text-slate-900 placeholder:text-slate-400 ${
                errors.full_name ? "border-red-400" : "border-slate-300 focus:border-gov-teal"
              }`}
            />
          </div>
          {errors.full_name && <p className="mt-1 text-xs text-red-600">{errors.full_name}</p>}
        </div>

        <div>
          <label htmlFor="email" className="mb-1.5 block text-sm font-medium text-slate-700"> {tr("Email Address")} <span className="text-red-600">*</span>
          </label>
          <div className="relative">
            <Mail
              className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400"
              aria-hidden="true"
            />
            <input
              id="email"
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

        <div>
          <label htmlFor="mobile_number" className="mb-1.5 block text-sm font-medium text-slate-700"> {tr("Mobile Number")} <span className="text-red-600">*</span>
          </label>
          <div className="relative">
            <Phone
              className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400"
              aria-hidden="true"
            />
            <input
              id="mobile_number"
              name="mobile_number"
              type="tel"
              value={form.mobile_number}
              onChange={handleChange}
              placeholder="9876543210 or +919876543210"
              autoComplete="tel"
              required
              aria-invalid={Boolean(errors.mobile_number)}
              className={`w-full rounded-lg border bg-white py-2.5 pl-10 pr-3 text-sm text-slate-900 placeholder:text-slate-400 ${
                errors.mobile_number ? "border-red-400" : "border-slate-300 focus:border-gov-teal"
              }`}
            />
          </div>
          {errors.mobile_number && (
            <p className="mt-1 text-xs text-red-600">{errors.mobile_number}</p>
          )}
        </div>

        <PasswordInput
          id="password"
          name="password"
          label={tr("Password")}
          value={form.password}
          onChange={handleChange}
          placeholder={tr("Create a strong password")}
          autoComplete="new-password"
          error={errors.password}
          helperText="Minimum 8 characters with uppercase, lowercase, number, and symbol."
        />

        <PasswordInput
          id="confirm_password"
          name="confirm_password"
          label={tr("Confirm Password")}
          value={form.confirm_password}
          onChange={handleChange}
          placeholder={tr("Re-enter your password")}
          autoComplete="new-password"
          error={errors.confirm_password}
        />

        <div>
          <label className="flex items-start gap-2.5 text-sm text-slate-700 cursor-pointer">
            <input
              id="accept_terms"
              name="accept_terms"
              type="checkbox"
              checked={form.accept_terms}
              onChange={handleChange}
              className="mt-0.5 h-4 w-4 rounded border-slate-300 text-gov-teal focus:ring-gov-teal"
            />
            <span className="leading-snug"> {tr("I accept the")}{" "}
              <span className="font-medium text-gov-navy">{tr("Terms and Conditions")}</span> and{" "}
              <span className="font-medium text-gov-navy">{tr("Citizen Data Privacy Notice")}</span>.
            </span>
          </label>
          {errors.accept_terms && (
            <p className="mt-1 text-xs text-red-600">{errors.accept_terms}</p>
          )}
        </div>

        <button
          type="submit"
          disabled={isSubmitting}
          className="inline-flex w-full items-center justify-center gap-2 rounded-lg bg-gov-navy px-4 py-2.5 text-sm font-semibold text-white shadow-sm transition hover:bg-gov-blue disabled:cursor-not-allowed disabled:opacity-60"
        >
          {isSubmitting ? (
            <>
              <Loader2 className="h-4 w-4 animate-spin" aria-hidden="true" /> {tr("Creating Account...")} </>
          ) : (
            <> {tr("Register")} <ArrowRight className="h-4 w-4" aria-hidden="true" />
            </>
          )}
        </button>

        <p className="pt-2 text-center text-sm text-slate-600"> {tr("Already have an account?")}{" "}
          <Link to="/login" className="font-semibold text-gov-teal hover:text-gov-tealDark"> {tr("Sign in")} </Link>
        </p>
      </form>
    </AuthLayout>
  );
}
