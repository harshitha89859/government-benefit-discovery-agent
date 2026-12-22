import { validateFullName, validateMobile } from "./validators";

const PINCODE_REGEX = /^[1-9][0-9]{5}$/;

export function calculateAge(dobString) {
  if (!dobString) return null;
  const dob = new Date(`${dobString}T00:00:00`);
  if (Number.isNaN(dob.getTime())) return null;

  const today = new Date();
  let age = today.getFullYear() - dob.getFullYear();
  const monthDiff = today.getMonth() - dob.getMonth();
  if (monthDiff < 0 || (monthDiff === 0 && today.getDate() < dob.getDate())) {
    age -= 1;
  }
  return age;
}

export function validateDateOfBirth(dobString, { required = true } = {}) {
  if (!dobString) {
    return required ? "Date of birth is required." : "";
  }
  const dob = new Date(`${dobString}T00:00:00`);
  if (Number.isNaN(dob.getTime())) {
    return "Enter a valid date of birth.";
  }
  const today = new Date();
  today.setHours(0, 0, 0, 0);
  if (dob > today) {
    return "Date of birth cannot be in the future.";
  }
  const age = calculateAge(dobString);
  if (age === null || age > 125) {
    return "Please enter a realistic date of birth.";
  }
  return "";
}

export function validateStep1Personal(form) {
  const errors = {};
  const nameErr = validateFullName(form.full_name || "");
  if (nameErr) errors.full_name = nameErr;

  const mobileErr = validateMobile(form.mobile_number || "");
  if (mobileErr) errors.mobile_number = mobileErr;

  const dobErr = validateDateOfBirth(form.date_of_birth, { required: true });
  if (dobErr) errors.date_of_birth = dobErr;

  return errors;
}

export function validateStep2Location(form) {
  const errors = {};
  if (!form.state || !form.state.trim()) {
    errors.state = "Please select your state.";
  }
  if (!form.district || form.district.trim().length < 2) {
    errors.district = "Please enter or select your district.";
  }
  if (!form.pincode || !PINCODE_REGEX.test(form.pincode.trim())) {
    errors.pincode = "PIN code must be a valid 6-digit Indian postal code.";
  }
  return errors;
}

export function validateStep3Education(form) {
  const errors = {};
  if (form.completion_year !== "" && form.completion_year !== null && form.completion_year !== undefined) {
    const yearNum = Number(form.completion_year);
    const currentYear = new Date().getFullYear();
    const isStudying =
      form.currently_studying === true || form.current_education_status === "currently_enrolled";
    const maxYear = isStudying ? currentYear + 8 : currentYear;
    if (!Number.isInteger(yearNum) || yearNum < 1940 || yearNum > maxYear) {
      errors.completion_year = `Completion year must be between 1940 and ${maxYear}.`;
    }
  }
  return errors;
}

export function validateStep4Occupation(form) {
  const errors = {};
  if (form.monthly_income !== "" && form.monthly_income !== null && form.monthly_income !== undefined) {
    const val = Number(form.monthly_income);
    if (Number.isNaN(val) || val < 0) {
      errors.monthly_income = "Monthly income cannot be negative.";
    }
  }
  return errors;
}

export function validateStep5Income(form) {
  const errors = {};
  if (form.income_disclosure_status !== "prefer_not_to_disclose") {
    if (form.annual_personal_income !== "" && form.annual_personal_income !== null) {
      const val = Number(form.annual_personal_income);
      if (Number.isNaN(val) || val < 0) {
        errors.annual_personal_income = "Annual personal income cannot be negative.";
      }
    }
    if (form.annual_family_income !== "" && form.annual_family_income !== null) {
      const val = Number(form.annual_family_income);
      if (Number.isNaN(val) || val < 0) {
        errors.annual_family_income = "Annual family income cannot be negative.";
      }
    }
  }
  return errors;
}

export function validateFamilyMemberForm(member) {
  const errors = {};
  if (!member.relationship) {
    errors.relationship = "Relationship is required.";
  }
  const trimmedName = (member.name || "").trim();
  if (trimmedName.length < 2) {
    errors.name = "Name must be at least 2 characters.";
  }
  if (member.date_of_birth) {
    const dobErr = validateDateOfBirth(member.date_of_birth, { required: false });
    if (dobErr) errors.date_of_birth = dobErr;
  } else if (member.age !== "" && member.age !== null && member.age !== undefined) {
    const ageNum = Number(member.age);
    if (!Number.isInteger(ageNum) || ageNum < 0 || ageNum > 125) {
      errors.age = "Age must be between 0 and 125.";
    }
  }
  if (member.income !== "" && member.income !== null && member.income !== undefined) {
    const inc = Number(member.income);
    if (Number.isNaN(inc) || inc < 0) {
      errors.income = "Income cannot be negative.";
    }
  }
  return errors;
}
