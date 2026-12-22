const EMAIL_REGEX = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
const MOBILE_REGEX = /^(?:[6-9]\d{9}|\+[1-9]\d{9,14})$/;
const SPECIAL_CHAR_REGEX = /[!@#$%^&*()_+\-=[\]{}|;':",./<>?\\`~]/;

export function normalizeMobile(value) {
  return value.replace(/[\s\-()]+/g, "").trim();
}

export function validateEmail(email) {
  const trimmed = email.trim();
  if (!trimmed) return "Email address is required.";
  if (!EMAIL_REGEX.test(trimmed)) return "Please enter a valid email address.";
  return "";
}

export function validateMobile(mobile) {
  const cleaned = normalizeMobile(mobile);
  if (!cleaned) return "Mobile number is required.";
  if (!MOBILE_REGEX.test(cleaned)) {
    return "Enter a valid 10-digit mobile number or international format (e.g., +919876543210).";
  }
  return "";
}

export function validatePassword(password) {
  if (!password) return "Password is required.";
  if (password.length < 8) return "Password must be at least 8 characters long.";
  if (password.length > 72) return "Password must not exceed 72 characters.";
  if (!/[A-Z]/.test(password)) return "Include at least one uppercase letter.";
  if (!/[a-z]/.test(password)) return "Include at least one lowercase letter.";
  if (!/\d/.test(password)) return "Include at least one number.";
  if (!SPECIAL_CHAR_REGEX.test(password)) {
    return "Include at least one special character (e.g., @, #, $).";
  }
  return "";
}

export function validateFullName(name) {
  const cleaned = name.trim().replace(/\s+/g, " ");
  if (!cleaned) return "Full name is required.";
  if (cleaned.length < 2) return "Full name must be at least 2 characters.";
  if (cleaned.length > 150) return "Full name must not exceed 150 characters.";
  return "";
}
