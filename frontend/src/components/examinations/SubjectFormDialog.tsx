import { useEffect, useState } from "react";

import { Button } from "@/components/ui/button";
import { Dialog } from "@/components/ui/dialog";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Select } from "@/components/ui/select";
import { useCreateSubject, useUpdateSubject } from "@/hooks/useExaminations";
import type { Branch } from "@/types/branch";
import type { Subject } from "@/types/examination";

interface SubjectFormDialogProps {
  open: boolean;
  subject: Subject | null;
  branches: Branch[];
  onClose: () => void;
}

export function SubjectFormDialog({ open, subject, branches, onClose }: SubjectFormDialogProps) {
  const isEditing = subject !== null;
  const createMutation = useCreateSubject();
  const updateMutation = useUpdateSubject();

  const [code, setCode] = useState("");
  const [name, setName] = useState("");
  const [branchId, setBranchId] = useState("");
  const [semester, setSemester] = useState("");
  const [category, setCategory] = useState("regular");
  const [credits, setCredits] = useState("");
  const [isActive, setIsActive] = useState(true);
  const [formError, setFormError] = useState<string | null>(null);

  useEffect(() => {
    if (!open) return;
    setFormError(null);
    if (subject) {
      setCode(subject.code);
      setName(subject.name);
      setBranchId(subject.branch_id ?? "");
      setSemester(subject.semester ? String(subject.semester) : "");
      setCategory(subject.category);
      setCredits(subject.credits !== null ? String(subject.credits) : "");
      setIsActive(subject.is_active);
    } else {
      setCode("");
      setName("");
      setBranchId("");
      setSemester("");
      setCategory("regular");
      setCredits("");
      setIsActive(true);
    }
  }, [open, subject]);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setFormError(null);
    const payload = {
      code: code.trim(),
      name: name.trim(),
      branch_id: branchId || null,
      semester: semester ? Number(semester) : null,
      category,
      credits: credits ? Number(credits) : null,
      is_active: isActive,
    };

    try {
      if (isEditing && subject) {
        await updateMutation.mutateAsync({ subjectId: subject.id, payload });
      } else {
        await createMutation.mutateAsync(payload);
      }
      onClose();
    } catch (error) {
      setFormError(error instanceof Error ? error.message : "Failed to save subject.");
    }
  };

  return (
    <Dialog
      open={open}
      onClose={onClose}
      title={isEditing ? `Edit Subject — ${subject?.code}` : "Create Reusable Subject"}
      description="Subjects are stored once in the master catalog and reused across examinations."
    >
      <form onSubmit={(e) => void handleSubmit(e)} className="space-y-4">
        {formError ? (
          <div className="rounded-lg border border-rose-200 bg-rose-50 px-3 py-2 text-xs text-rose-700">
            {formError}
          </div>
        ) : null}

        <div className="grid gap-4 sm:grid-cols-2">
          <div className="space-y-1.5">
            <Label htmlFor="subject-code">Subject Code *</Label>
            <Input
              id="subject-code"
              required
              placeholder="e.g. CS301"
              value={code}
              onChange={(e) => setCode(e.target.value)}
            />
          </div>
          <div className="space-y-1.5">
            <Label htmlFor="subject-name">Subject Name *</Label>
            <Input
              id="subject-name"
              required
              placeholder="e.g. Data Structures"
              value={name}
              onChange={(e) => setName(e.target.value)}
            />
          </div>
          <div className="space-y-1.5">
            <Label htmlFor="subject-category">Category *</Label>
            <Select id="subject-category" value={category} onChange={(e) => setCategory(e.target.value)}>
              <option value="regular">Regular</option>
              <option value="elective">Elective</option>
            </Select>
          </div>
          <div className="space-y-1.5">
            <Label htmlFor="subject-branch">Primary Branch (optional for multi-branch)</Label>
            <Select id="subject-branch" value={branchId} onChange={(e) => setBranchId(e.target.value)}>
              <option value="">Cross-Branch / Open</option>
              {branches.map((b) => (
                <option key={b.id} value={b.id}>
                  {b.code} — {b.display_name}
                </option>
              ))}
            </Select>
          </div>
          <div className="space-y-1.5">
            <Label htmlFor="subject-semester">Semester</Label>
            <Input
              id="subject-semester"
              type="number"
              min={1}
              max={16}
              value={semester}
              onChange={(e) => setSemester(e.target.value)}
            />
          </div>
          <div className="space-y-1.5">
            <Label htmlFor="subject-credits">Credits</Label>
            <Input
              id="subject-credits"
              type="number"
              step="0.5"
              min={0}
              max={30}
              value={credits}
              onChange={(e) => setCredits(e.target.value)}
            />
          </div>
        </div>

        <label className="flex items-center gap-2 text-xs font-medium text-slate-700">
          <input
            type="checkbox"
            checked={isActive}
            onChange={(e) => setIsActive(e.target.checked)}
            className="h-4 w-4 rounded border-slate-300"
          />
          <span>Subject is active</span>
        </label>

        <div className="flex justify-end gap-2 border-t border-slate-200 pt-4">
          <Button type="button" variant="outline" onClick={onClose}>
            Cancel
          </Button>
          <Button type="submit" disabled={createMutation.isPending || updateMutation.isPending}>
            {isEditing ? "Save Subject" : "Create Subject"}
          </Button>
        </div>
      </form>
    </Dialog>
  );
}
