import { useState } from "react";
import { Loader2, Pencil, Plus, Trash2, Users } from "lucide-react";
import { RELATIONSHIP_OPTIONS, formatINR, formatOptionLabel } from "../data/profileOptions";
import { extractApiErrorMessage } from "../services/api";
import { profileService } from "../services/profileService";
import { calculateAge, validateFamilyMemberForm } from "../utils/profileValidators";
import AlertBanner from "./AlertBanner";
import ConfirmDialog from "./ConfirmDialog";
import { useLanguage } from "../context/LanguageContext";

const EMPTY_MEMBER = {
  relationship: "mother",
  name: "",
  date_of_birth: "",
  age: "",
  occupation: "",
  income: "",
  dependency_status: false,
};

export default function FamilyMemberManager({
  members = [],
  mode = "live", // "live" uses API endpoints; "staged" updates local wizard array
  onMembersChange,
}) {
  const { tr } = useLanguage();
  const [showForm, setShowForm] = useState(false);
  const [editingKey, setEditingKey] = useState(null);
  const [form, setForm] = useState(EMPTY_MEMBER);
  const [errors, setErrors] = useState({});
  const [apiError, setApiError] = useState("");
  const [statusMessage, setStatusMessage] = useState("");
  const [isSaving, setIsSaving] = useState(false);

  const [pendingDelete, setPendingDelete] = useState(null);
  const [isDeleting, setIsDeleting] = useState(false);

  function openAddForm() {
    setEditingKey(null);
    setForm(EMPTY_MEMBER);
    setErrors({});
    setApiError("");
    setShowForm(true);
  }

  function openEditForm(member, index) {
    setEditingKey(mode === "live" ? member.id : index);
    setForm({
      relationship: member.relationship || "other",
      name: member.name || "",
      date_of_birth: member.date_of_birth || "",
      age: member.age !== null && member.age !== undefined ? String(member.age) : "",
      occupation: member.occupation || "",
      income: member.income !== null && member.income !== undefined ? String(member.income) : "",
      dependency_status: Boolean(member.dependency_status),
    });
    setErrors({});
    setApiError("");
    setShowForm(true);
  }

  function handleFieldChange(event) {
    const { name, value, type, checked } = event.target;
    const nextVal = type === "checkbox" ? checked : value;
    setForm((prev) => {
      const updated = { ...prev, [name]: nextVal };
      if (name === "date_of_birth" && value) {
        const computed = calculateAge(value);
        if (computed !== null) updated.age = String(computed);
      }
      return updated;
    });
    if (errors[name]) setErrors((prev) => ({ ...prev, [name]: "" }));
  }

  async function handleSaveMember(event) {
    event.preventDefault();
    setApiError("");
    setStatusMessage("");

    const validationErrors = validateFamilyMemberForm(form);
    if (Object.keys(validationErrors).length > 0) {
      setErrors(validationErrors);
      return;
    }

    const payload = {
      relationship: form.relationship,
      name: form.name.trim(),
      date_of_birth: form.date_of_birth || null,
      age: form.date_of_birth
        ? calculateAge(form.date_of_birth)
        : form.age !== ""
        ? Number(form.age)
        : null,
      occupation: form.occupation.trim() || null,
      income: form.income !== "" ? Number(form.income) : null,
      dependency_status: Boolean(form.dependency_status),
    };

    if (mode === "staged") {
      const updatedList = [...members];
      if (editingKey !== null) {
        updatedList[editingKey] = { ...updatedList[editingKey], ...payload };
        setStatusMessage("Family member updated in draft.");
      } else {
        updatedList.push({ tempId: `draft-${Date.now()}`, ...payload });
        setStatusMessage("Family member added to draft.");
      }
      onMembersChange?.(updatedList);
      setShowForm(false);
      setForm(EMPTY_MEMBER);
      return;
    }

    setIsSaving(true);
    try {
      if (editingKey !== null) {
        await profileService.updateFamilyMember(editingKey, payload);
        setStatusMessage("Family member updated successfully.");
      } else {
        await profileService.addFamilyMember(payload);
        setStatusMessage("Family member added successfully.");
      }
      const refreshed = await profileService.getFamilyMembers();
      onMembersChange?.(refreshed);
      setShowForm(false);
      setForm(EMPTY_MEMBER);
    } catch (error) {
      setApiError(extractApiErrorMessage(error, tr("Unable to save family member.")));
    } finally {
      setIsSaving(false);
    }
  }

  async function confirmDeleteMember() {
    if (!pendingDelete) return;
    setApiError("");
    setStatusMessage("");

    if (mode === "staged") {
      const updatedList = members.filter((_, idx) => idx !== pendingDelete.index);
      onMembersChange?.(updatedList);
      setPendingDelete(null);
      setStatusMessage("Family member removed.");
      return;
    }

    setIsDeleting(true);
    try {
      await profileService.deleteFamilyMember(pendingDelete.member.id);
      const refreshed = await profileService.getFamilyMembers();
      onMembersChange?.(refreshed);
      setPendingDelete(null);
      setStatusMessage("Family member removed successfully.");
    } catch (error) {
      setApiError(extractApiErrorMessage(error, tr("Unable to remove family member.")));
    } finally {
      setIsDeleting(false);
    }
  }

  return (
    <div className="space-y-4">
      <AlertBanner variant="success" message={statusMessage} onDismiss={() => setStatusMessage("")} />
      <AlertBanner variant="error" message={apiError} onDismiss={() => setApiError("")} />

      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <p className="text-sm text-slate-600"> {tr("Family details are optional. Household membership is not automatically assumed for scheme eligibility.")} </p>
        </div>
        {!showForm && (
          <button
            type="button"
            onClick={openAddForm}
            className="inline-flex items-center gap-1.5 rounded-lg bg-gov-teal px-3.5 py-2 text-xs font-semibold text-white shadow-sm hover:bg-gov-tealDark"
          >
            <Plus className="h-4 w-4" aria-hidden="true" /> {tr("Add Family Member")} </button>
        )}
      </div>

      {showForm && (
        <div className="rounded-xl border border-slate-200 bg-slate-50 p-5">
          <h4 className="mb-4 text-sm font-semibold text-gov-navy">
            {tr(editingKey !== null ? "Edit Family Member" : "Add Family Member")}
          </h4>

          <div className="grid gap-4 sm:grid-cols-2">
            <div>
              <label htmlFor="fam-relationship" className="mb-1 block text-xs font-medium text-slate-700"> {tr("Relationship")} <span className="text-red-600">*</span>
              </label>
              <select
                id="fam-relationship"
                name="relationship"
                value={form.relationship}
                onChange={handleFieldChange}
                className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm"
              >
                {RELATIONSHIP_OPTIONS.map((opt) => (
                  <option key={opt.value} value={opt.value}>
                    {tr(opt.label)}
                  </option>
                ))}
              </select>
              {errors.relationship && (
                <p className="mt-1 text-xs text-red-600">{errors.relationship}</p>
              )}
            </div>

            <div>
              <label htmlFor="fam-name" className="mb-1 block text-xs font-medium text-slate-700"> {tr("Full Name")} <span className="text-red-600">*</span>
              </label>
              <input
                id="fam-name"
                name="name"
                type="text"
                value={form.name}
                onChange={handleFieldChange}
                placeholder={tr("e.g., Sunita Sharma")}
                className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm"
              />
              {errors.name && <p className="mt-1 text-xs text-red-600">{errors.name}</p>}
            </div>

            <div>
              <label htmlFor="fam-dob" className="mb-1 block text-xs font-medium text-slate-700"> {tr("Date of Birth (Optional)")} </label>
              <input
                id="fam-dob"
                name="date_of_birth"
                type="date"
                value={form.date_of_birth}
                onChange={handleFieldChange}
                className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm"
              />
              {errors.date_of_birth && (
                <p className="mt-1 text-xs text-red-600">{errors.date_of_birth}</p>
              )}
            </div>

            <div>
              <label htmlFor="fam-age" className="mb-1 block text-xs font-medium text-slate-700"> {tr("Age (Years)")} </label>
              <input
                id="fam-age"
                name="age"
                type="number"
                min="0"
                max="125"
                value={form.age}
                onChange={handleFieldChange}
                disabled={Boolean(form.date_of_birth)}
                placeholder={tr("Enter age if DOB unknown")}
                className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm disabled:bg-slate-100"
              />
              {errors.age && <p className="mt-1 text-xs text-red-600">{errors.age}</p>}
            </div>

            <div>
              <label htmlFor="fam-occupation" className="mb-1 block text-xs font-medium text-slate-700"> {tr("Occupation (Optional)")} </label>
              <input
                id="fam-occupation"
                name="occupation"
                type="text"
                value={form.occupation}
                onChange={handleFieldChange}
                placeholder={tr("e.g., Farmer, Student, Homemaker")}
                className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm"
              />
            </div>

            <div>
              <label htmlFor="fam-income" className="mb-1 block text-xs font-medium text-slate-700"> {tr("Annual Income in INR (Optional)")} </label>
              <input
                id="fam-income"
                name="income"
                type="number"
                min="0"
                step="100"
                value={form.income}
                onChange={handleFieldChange}
                placeholder="e.g., 120000"
                className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm"
              />
              {errors.income && <p className="mt-1 text-xs text-red-600">{errors.income}</p>}
            </div>
          </div>

          <label className="mt-4 flex items-center gap-2 text-sm text-slate-700 cursor-pointer">
            <input
              type="checkbox"
              name="dependency_status"
              checked={form.dependency_status}
              onChange={handleFieldChange}
              className="h-4 w-4 rounded border-slate-300 text-gov-teal"
            />
            <span>{tr("Financially dependent on citizen / household")}</span>
          </label>

          <div className="mt-5 flex items-center gap-2.5">
            <button
              type="button"
              onClick={handleSaveMember}
              disabled={isSaving}
              className="inline-flex items-center gap-1.5 rounded-lg bg-gov-navy px-4 py-2 text-xs font-semibold text-white hover:bg-gov-blue disabled:opacity-60"
            >
              {isSaving && <Loader2 className="h-3.5 w-3.5 animate-spin" aria-hidden="true" />}
              {tr(editingKey !== null ? "Update Member" : "Save Member")}
            </button>
            <button
              type="button"
              onClick={() => {
                setShowForm(false);
                setErrors({});
              }}
              className="rounded-lg border border-slate-300 bg-white px-3.5 py-2 text-xs font-medium text-slate-700 hover:bg-slate-50"
            > {tr("Cancel")} </button>
          </div>
        </div>
      )}

      {members.length === 0 ? (
        <div className="rounded-xl border border-dashed border-slate-300 bg-slate-50/70 p-6 text-center">
          <Users className="mx-auto h-7 w-7 text-slate-400" aria-hidden="true" />
          <p className="mt-2 text-sm font-medium text-slate-700">{tr("No family members added yet")}</p>
          <p className="mt-1 text-xs text-slate-500"> {tr("You can add family members now or update them later from your Profile Dashboard.")} </p>
        </div>
      ) : (
        <div className="space-y-2.5">
          {members.map((member, index) => (
            <div
              key={member.id || member.tempId || index}
              className="flex flex-col justify-between gap-3 rounded-xl border border-slate-200 bg-white p-4 sm:flex-row sm:items-center"
            >
              <div>
                <div className="flex flex-wrap items-center gap-2">
                  <span className="font-semibold text-gov-navy">{member.name}</span>
                  <span className="rounded-full bg-slate-100 px-2.5 py-0.5 text-xs font-medium text-slate-700">
                    {tr(formatOptionLabel(RELATIONSHIP_OPTIONS, member.relationship))}
                  </span>
                  {member.dependency_status && (
                    <span className="rounded-full bg-teal-50 px-2.5 py-0.5 text-xs font-medium text-gov-tealDark ring-1 ring-teal-200"> {tr("Dependent")} </span>
                  )}
                </div>
                <p className="mt-1 text-xs text-slate-600">
                  {member.age !== null && member.age !== undefined
                    ? `${tr("Age:")} ${member.age} yrs`
                    : tr("Age: Not specified")}
                  {" • "}
                  {member.occupation
                    ? `${tr("Occupation:")} ${member.occupation}`
                    : tr("Occupation: Not specified")}
                  {" • "}
                  {member.income !== null && member.income !== undefined
                    ? `${tr("Income:")} ${tr(formatINR(member.income))}`
                    : tr("Income: Not disclosed")}
                </p>
              </div>

              <div className="flex items-center gap-2 self-end sm:self-center">
                <button
                  type="button"
                  onClick={() => openEditForm(member, index)}
                  className="inline-flex items-center gap-1 rounded-lg border border-slate-300 px-2.5 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-50"
                  aria-label={`Edit ${member.name}`}
                >
                  <Pencil className="h-3.5 w-3.5" aria-hidden="true" /> {tr("Edit")} </button>
                <button
                  type="button"
                  onClick={() => setPendingDelete({ member, index })}
                  className="inline-flex items-center gap-1 rounded-lg border border-red-200 px-2.5 py-1.5 text-xs font-medium text-red-700 hover:bg-red-50"
                  aria-label={`Delete ${member.name}`}
                >
                  <Trash2 className="h-3.5 w-3.5" aria-hidden="true" /> {tr("Delete")} </button>
              </div>
            </div>
          ))}
        </div>
      )}

      <ConfirmDialog
        open={Boolean(pendingDelete)}
        title={tr("Remove Family Member")}
        message={`Are you sure you want to remove ${pendingDelete?.member?.name || "this family member"} from your profile?`}
        confirmLabel={tr("Yes, Remove")}
        isBusy={isDeleting}
        onConfirm={confirmDeleteMember}
        onCancel={() => setPendingDelete(null)}
      />
    </div>
  );
}
