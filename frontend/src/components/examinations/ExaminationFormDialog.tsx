import { useEffect, useState } from "react";

import { Button } from "@/components/ui/button";
import { Dialog } from "@/components/ui/dialog";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Select } from "@/components/ui/select";
import { useCreateExamination, useUpdateExamination } from "@/hooks/useExaminations";
import type { Examination } from "@/types/examination";

interface ExaminationFormDialogProps {
  open: boolean;
  examination: Examination | null;
  onClose: () => void;
}

const PRESET_TYPES = [
  { value: "ia", label: "Internal Assessment (IA)" },
  { value: "see", label: "Semester End Examination (SEE)" },
  { value: "supplementary", label: "Supplementary Examination" },
  { value: "custom", label: "Custom Examination Type..." },
] as const;

export function ExaminationFormDialog({ open, examination, onClose }: ExaminationFormDialogProps) {
  const isEditing = examination !== null;
  const createMutation = useCreateExamination();
  const updateMutation = useUpdateExamination();

  const [code, setCode] = useState("");
  const [name, setName] = useState("");
  const [examTypeSelect, setExamTypeSelect] = useState("see");
  const [customExamType, setCustomExamType] = useState("");
  const [academicYear, setAcademicYear] = useState("2026-2027");
  const [semester, setSemester] = useState("");
  const [startDate, setStartDate] = useState("");
  const [endDate, setEndDate] = useState("");
  const [status, setStatus] = useState("draft");
  const [description, setDescription] = useState("");
  const [isActive, setIsActive] = useState(true);
  const [formError, setFormError] = useState<string | null>(null);

  useEffect(() => {
    if (!open) return;
    setFormError(null);
    if (examination) {
      setCode(examination.code);
      setName(examination.name);
      const isPreset = ["ia", "see", "supplementary"].includes(examination.exam_type);
      setExamTypeSelect(isPreset ? examination.exam_type : "custom");
      setCustomExamType(isPreset ? "" : examination.exam_type);
      setAcademicYear(examination.academic_year);
      setSemester(examination.semester ? String(examination.semester) : "");
      setStartDate(examination.start_date);
      setEndDate(examination.end_date);
      setStatus(examination.status);
      setDescription(examination.description ?? "");
      setIsActive(examination.is_active);
    } else {
      setCode("");
      setName("");
      setExamTypeSelect("see");
      setCustomExamType("");
      setAcademicYear("2026-2027");
      setSemester("");
      setStartDate("");
      setEndDate("");
      setStatus("draft");
      setDescription("");
      setIsActive(true);
    }
  }, [open, examination]);

  const isPending = createMutation.isPending || updateMutation.isPending;

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setFormError(null);

    const finalType = examTypeSelect === "custom" ? customExamType.trim() : examTypeSelect;
    if (!finalType) {
      setFormError("Please specify an examination type.");
      return;
    }
    if (endDate < startDate) {
      setFormError("End date cannot be earlier than start date.");
      return;
    }

    const payload = {
      code: code.trim(),
      name: name.trim(),
      exam_type: finalType,
      academic_year: academicYear.trim(),
      semester: semester ? Number(semester) : null,
      start_date: startDate,
      end_date: endDate,
      status,
      description: description.trim() || null,
      is_active: isActive,
    };

    try {
      if (isEditing && examination) {
        await updateMutation.mutateAsync({ examId: examination.id, payload });
      } else {
        await createMutation.mutateAsync(payload);
      }
      onClose();
    } catch (error) {
      setFormError(error instanceof Error ? error.message : "Failed to save examination.");
    }
  };

  return (
    <Dialog
      open={open}
      onClose={onClose}
      title={isEditing ? `Edit Examination — ${examination?.code}` : "Create Examination"}
      description="Configure an examination cycle, configurable type, academic year, and date window."
    >
      <form onSubmit={(e) => void handleSubmit(e)} className="space-y-4">
        {formError ? (
          <div className="rounded-lg border border-rose-200 bg-rose-50 px-3 py-2 text-xs text-rose-700">
            {formError}
          </div>
        ) : null}

        <div className="grid gap-4 sm:grid-cols-2">
          <div className="space-y-1.5">
            <Label htmlFor="exam-code">Examination Code *</Label>
            <Input
              id="exam-code"
              required
              placeholder="e.g. SEE-2026-ODD"
              value={code}
              onChange={(e) => setCode(e.target.value)}
            />
          </div>

          <div className="space-y-1.5">
            <Label htmlFor="exam-name">Examination Name *</Label>
            <Input
              id="exam-name"
              required
              placeholder="e.g. Semester End Exam Dec 2026"
              value={name}
              onChange={(e) => setName(e.target.value)}
            />
          </div>

          <div className="space-y-1.5">
            <Label htmlFor="exam-type">Examination Type *</Label>
            <Select id="exam-type" value={examTypeSelect} onChange={(e) => setExamTypeSelect(e.target.value)}>
              {PRESET_TYPES.map((t) => (
                <option key={t.value} value={t.value}>
                  {t.label}
                </option>
              ))}
            </Select>
          </div>

          {examTypeSelect === "custom" ? (
            <div className="space-y-1.5">
              <Label htmlFor="exam-custom-type">Custom Type Key *</Label>
              <Input
                id="exam-custom-type"
                required
                placeholder="e.g. practical_makeup"
                value={customExamType}
                onChange={(e) => setCustomExamType(e.target.value)}
              />
            </div>
          ) : (
            <div className="space-y-1.5">
              <Label htmlFor="exam-academic-year">Academic Year *</Label>
              <Input
                id="exam-academic-year"
                required
                placeholder="e.g. 2026-2027"
                value={academicYear}
                onChange={(e) => setAcademicYear(e.target.value)}
              />
            </div>
          )}

          {examTypeSelect === "custom" ? (
            <div className="space-y-1.5">
              <Label htmlFor="exam-academic-year">Academic Year *</Label>
              <Input
                id="exam-academic-year"
                required
                placeholder="e.g. 2026-2027"
                value={academicYear}
                onChange={(e) => setAcademicYear(e.target.value)}
              />
            </div>
          ) : null}

          <div className="space-y-1.5">
            <Label htmlFor="exam-semester">Semester (optional)</Label>
            <Input
              id="exam-semester"
              type="number"
              min={1}
              max={16}
              value={semester}
              onChange={(e) => setSemester(e.target.value)}
            />
          </div>

          <div className="space-y-1.5">
            <Label htmlFor="exam-status">Status *</Label>
            <Select id="exam-status" value={status} onChange={(e) => setStatus(e.target.value)}>
              <option value="draft">Draft</option>
              <option value="scheduled">Scheduled</option>
              <option value="active">Active</option>
              <option value="completed">Completed</option>
            </Select>
          </div>

          <div className="space-y-1.5">
            <Label htmlFor="exam-start-date">Start Date *</Label>
            <Input
              id="exam-start-date"
              type="date"
              required
              value={startDate}
              onChange={(e) => setStartDate(e.target.value)}
            />
          </div>

          <div className="space-y-1.5">
            <Label htmlFor="exam-end-date">End Date *</Label>
            <Input
              id="exam-end-date"
              type="date"
              required
              value={endDate}
              onChange={(e) => setEndDate(e.target.value)}
            />
          </div>

          <div className="space-y-1.5 sm:col-span-2">
            <Label htmlFor="exam-description">Description</Label>
            <textarea
              id="exam-description"
              rows={2}
              value={description}
              onChange={(e) => setDescription(e.target.value)}
              className="w-full rounded-md border border-slate-200 bg-white px-3 py-2 text-sm text-slate-900 shadow-xs focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#1e3a5f]/25"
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
          <span>Examination is active</span>
        </label>

        <div className="flex justify-end gap-2 border-t border-slate-200 pt-4">
          <Button type="button" variant="outline" onClick={onClose}>
            Cancel
          </Button>
          <Button type="submit" disabled={isPending}>
            {isPending ? "Saving..." : isEditing ? "Save Examination" : "Create Examination"}
          </Button>
        </div>
      </form>
    </Dialog>
  );
}
