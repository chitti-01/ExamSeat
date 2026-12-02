import { AlertTriangle } from "lucide-react";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Dialog } from "@/components/ui/dialog";
import type { Student } from "@/types/student";

interface StudentDetailDialogProps {
  student: Student | null;
  onClose: () => void;
  onEdit: (student: Student) => void;
}

export function StudentDetailDialog({ student, onClose, onEdit }: StudentDetailDialogProps) {
  if (!student) return null;

  const details: Array<[string, string]> = [
    ["UUID", student.id],
    ["USN", student.usn],
    ["Full Name", student.full_name],
    ["First / Middle / Last", [student.first_name, student.middle_name, student.last_name].filter(Boolean).join(" ")],
    ["Branch", `${student.branch.code} — ${student.branch.name} (${student.branch.display_name})`],
    ["Admission Year", String(student.admission_year)],
    ["Current Academic Year", student.current_academic_year ? `Year ${student.current_academic_year}` : "—"],
    ["Semester", student.semester ? `Semester ${student.semester}` : "—"],
    ["Section", student.section ?? "—"],
    ["Email", student.email ?? "—"],
    ["Phone", student.phone ?? "—"],
    ["Created At", new Date(student.created_at).toLocaleString()],
    ["Updated At", new Date(student.updated_at).toLocaleString()],
  ];

  return (
    <Dialog
      open={student !== null}
      onClose={onClose}
      title={`Student Details — ${student.usn}`}
      description="Reusable central student master record."
    >
      <div className="space-y-4">
        <div className="flex items-center justify-between">
          <Badge variant={student.is_active ? "success" : "secondary"}>
            {student.is_active ? "Active" : "Deactivated"}
          </Badge>
          {student.deactivated_at ? (
            <span className="text-xs text-slate-500">
              Deactivated on {new Date(student.deactivated_at).toLocaleString()}
            </span>
          ) : null}
        </div>

        {student.usn_warnings.length > 0 ? (
          <div className="rounded-lg border border-amber-200 bg-amber-50 p-3 text-xs text-amber-800">
            <div className="flex items-center gap-1.5 font-semibold">
              <AlertTriangle className="h-4 w-4" />
              <span>USN Parser Warnings</span>
            </div>
            <ul className="mt-1 list-disc pl-5">
              {student.usn_warnings.map((warning) => (
                <li key={warning}>{warning}</li>
              ))}
            </ul>
          </div>
        ) : null}

        <dl className="grid gap-3 rounded-lg border border-slate-200 bg-slate-50 p-4 sm:grid-cols-2">
          {details.map(([label, value]) => (
            <div key={label} className="space-y-0.5">
              <dt className="text-[11px] font-semibold uppercase tracking-wider text-slate-400">{label}</dt>
              <dd className="break-all text-sm font-medium text-slate-800">{value}</dd>
            </div>
          ))}
        </dl>

        <div className="flex justify-end gap-2 border-t border-slate-200 pt-4">
          <Button type="button" variant="outline" onClick={onClose}>
            Close
          </Button>
          <Button
            type="button"
            onClick={() => {
              onClose();
              onEdit(student);
            }}
          >
            Edit Student
          </Button>
        </div>
      </div>
    </Dialog>
  );
}
