import { useEffect, useState } from "react";

import { Button } from "@/components/ui/button";
import { Dialog } from "@/components/ui/dialog";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Select } from "@/components/ui/select";
import { useCreateStudent, useUpdateStudent } from "@/hooks/useStudents";
import type { Branch } from "@/types/branch";
import type { Student } from "@/types/student";

interface StudentFormDialogProps {
  open: boolean;
  student: Student | null;
  branches: Branch[];
  onClose: () => void;
}

export function StudentFormDialog({ open, student, branches, onClose }: StudentFormDialogProps) {
  const isEditing = student !== null;
  const createMutation = useCreateStudent();
  const updateMutation = useUpdateStudent();

  const [usn, setUsn] = useState("");
  const [firstName, setFirstName] = useState("");
  const [middleName, setMiddleName] = useState("");
  const [lastName, setLastName] = useState("");
  const [fullName, setFullName] = useState("");
  const [branchId, setBranchId] = useState("");
  const [admissionYear, setAdmissionYear] = useState(String(new Date().getFullYear()));
  const [academicYear, setAcademicYear] = useState("");
  const [semester, setSemester] = useState("");
  const [section, setSection] = useState("");
  const [email, setEmail] = useState("");
  const [phone, setPhone] = useState("");
  const [isActive, setIsActive] = useState(true);
  const [formError, setFormError] = useState<string | null>(null);

  useEffect(() => {
    if (!open) return;
    setFormError(null);
    if (student) {
      setUsn(student.usn);
      setFirstName(student.first_name);
      setMiddleName(student.middle_name ?? "");
      setLastName(student.last_name);
      setFullName(student.full_name);
      setBranchId(student.branch_id);
      setAdmissionYear(String(student.admission_year));
      setAcademicYear(student.current_academic_year ? String(student.current_academic_year) : "");
      setSemester(student.semester ? String(student.semester) : "");
      setSection(student.section ?? "");
      setEmail(student.email ?? "");
      setPhone(student.phone ?? "");
      setIsActive(student.is_active);
    } else {
      setUsn("");
      setFirstName("");
      setMiddleName("");
      setLastName("");
      setFullName("");
      setBranchId(branches[0]?.id ?? "");
      setAdmissionYear(String(new Date().getFullYear()));
      setAcademicYear("");
      setSemester("");
      setSection("");
      setEmail("");
      setPhone("");
      setIsActive(true);
    }
  }, [open, student, branches]);

  const isPending = createMutation.isPending || updateMutation.isPending;

  const handleSubmit = async (event: React.FormEvent) => {
    event.preventDefault();
    setFormError(null);

    if (!branchId) {
      setFormError("Please select or create a Branch before saving a student.");
      return;
    }

    const parsedAdmYear = Number(admissionYear);
    if (!Number.isInteger(parsedAdmYear) || parsedAdmYear < 1990 || parsedAdmYear > 2100) {
      setFormError("Admission year must be between 1990 and 2100.");
      return;
    }

    const basePayload = {
      usn: usn.trim(),
      first_name: firstName.trim(),
      middle_name: middleName.trim() || null,
      last_name: lastName.trim(),
      full_name: fullName.trim() || null,
      branch_id: branchId,
      admission_year: parsedAdmYear,
      current_academic_year: academicYear ? Number(academicYear) : null,
      semester: semester ? Number(semester) : null,
      section: section.trim() || null,
      email: email.trim() || null,
      phone: phone.trim() || null,
      is_active: isActive,
    };

    try {
      if (isEditing && student) {
        await updateMutation.mutateAsync({ studentId: student.id, payload: basePayload });
      } else {
        await createMutation.mutateAsync(basePayload);
      }
      onClose();
    } catch (error) {
      setFormError(error instanceof Error ? error.message : "Failed to save student record.");
    }
  };

  return (
    <Dialog
      open={open}
      onClose={onClose}
      title={isEditing ? `Edit Student — ${student?.usn}` : "Add New Student"}
      description="Students are stored in the reusable master registry across examinations."
    >
      <form onSubmit={(e) => void handleSubmit(e)} className="space-y-4">
        {formError ? (
          <div className="rounded-lg border border-rose-200 bg-rose-50 px-3 py-2 text-xs text-rose-700">
            {formError}
          </div>
        ) : null}

        <div className="grid gap-4 sm:grid-cols-2">
          <div className="space-y-1.5">
            <Label htmlFor="student-usn">USN *</Label>
            <Input
              id="student-usn"
              required
              placeholder="e.g. 2082408047"
              value={usn}
              onChange={(e) => setUsn(e.target.value)}
            />
          </div>

          <div className="space-y-1.5">
            <Label htmlFor="student-branch">Branch *</Label>
            <Select id="student-branch" required value={branchId} onChange={(e) => setBranchId(e.target.value)}>
              <option value="" disabled>
                Select branch
              </option>
              {branches.map((branch) => (
                <option key={branch.id} value={branch.id}>
                  {branch.code} — {branch.display_name}
                </option>
              ))}
            </Select>
          </div>

          <div className="space-y-1.5">
            <Label htmlFor="student-first-name">First Name *</Label>
            <Input
              id="student-first-name"
              required
              value={firstName}
              onChange={(e) => setFirstName(e.target.value)}
            />
          </div>

          <div className="space-y-1.5">
            <Label htmlFor="student-middle-name">Middle Name</Label>
            <Input id="student-middle-name" value={middleName} onChange={(e) => setMiddleName(e.target.value)} />
          </div>

          <div className="space-y-1.5">
            <Label htmlFor="student-last-name">Last Name *</Label>
            <Input id="student-last-name" required value={lastName} onChange={(e) => setLastName(e.target.value)} />
          </div>

          <div className="space-y-1.5">
            <Label htmlFor="student-full-name">Full Name (auto if blank)</Label>
            <Input
              id="student-full-name"
              placeholder="Derived automatically if empty"
              value={fullName}
              onChange={(e) => setFullName(e.target.value)}
            />
          </div>

          <div className="space-y-1.5">
            <Label htmlFor="student-adm-year">Admission Year *</Label>
            <Input
              id="student-adm-year"
              type="number"
              min={1990}
              max={2100}
              required
              value={admissionYear}
              onChange={(e) => setAdmissionYear(e.target.value)}
            />
          </div>

          <div className="space-y-1.5">
            <Label htmlFor="student-acad-year">Current Academic Year</Label>
            <Input
              id="student-acad-year"
              type="number"
              min={1}
              max={10}
              value={academicYear}
              onChange={(e) => setAcademicYear(e.target.value)}
            />
          </div>

          <div className="space-y-1.5">
            <Label htmlFor="student-semester">Semester</Label>
            <Input
              id="student-semester"
              type="number"
              min={1}
              max={16}
              value={semester}
              onChange={(e) => setSemester(e.target.value)}
            />
          </div>

          <div className="space-y-1.5">
            <Label htmlFor="student-section">Section</Label>
            <Input id="student-section" placeholder="e.g. A" value={section} onChange={(e) => setSection(e.target.value)} />
          </div>

          <div className="space-y-1.5">
            <Label htmlFor="student-email">Email</Label>
            <Input id="student-email" type="email" value={email} onChange={(e) => setEmail(e.target.value)} />
          </div>

          <div className="space-y-1.5">
            <Label htmlFor="student-phone">Phone</Label>
            <Input id="student-phone" value={phone} onChange={(e) => setPhone(e.target.value)} />
          </div>
        </div>

        <label className="flex items-center gap-2 text-xs font-medium text-slate-700">
          <input
            type="checkbox"
            checked={isActive}
            onChange={(e) => setIsActive(e.target.checked)}
            className="h-4 w-4 rounded border-slate-300"
          />
          <span>Active student record</span>
        </label>

        <div className="flex justify-end gap-2 border-t border-slate-200 pt-4">
          <Button type="button" variant="outline" onClick={onClose}>
            Cancel
          </Button>
          <Button type="submit" disabled={isPending}>
            {isPending ? "Saving..." : isEditing ? "Save Changes" : "Create Student"}
          </Button>
        </div>
      </form>
    </Dialog>
  );
}
