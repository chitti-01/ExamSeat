import { AlertTriangle, CheckCircle2, Download, FileSpreadsheet, UploadCloud } from "lucide-react";
import { useState } from "react";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Dialog } from "@/components/ui/dialog";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Select } from "@/components/ui/select";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";
import {
  useCommitStudentImport,
  useInspectWorksheet,
  usePreviewStudentImport,
  useUploadStudentWorkbook,
} from "@/hooks/useStudentImports";
import { downloadImportErrorsExcel } from "@/services/studentImportService";
import type { Branch } from "@/types/branch";
import type {
  ColumnMapping,
  ImportCommitResponse,
  ImportPolicy,
  ImportPreviewResponse,
  ImportUploadResponse,
  RowOverride,
  WorksheetsResponse,
} from "@/types/studentImport";

interface StudentImportWizardProps {
  open: boolean;
  branches: Branch[];
  onClose: () => void;
}

type WizardStep = 1 | 2 | 3 | 4 | 5 | 6 | 7;

const STEP_LABELS: Record<WizardStep, string> = {
  1: "1. Upload",
  2: "2. Worksheet",
  3: "3. Column Mapping",
  4: "4. Preview",
  5: "5. Validation",
  6: "6. Confirmation",
  7: "7. Results",
};

const MAPPING_FIELDS: Array<{ key: keyof ColumnMapping; label: string }> = [
  { key: "usn", label: "USN *" },
  { key: "full_name", label: "Full Name" },
  { key: "first_name", label: "First Name" },
  { key: "middle_name", label: "Middle Name" },
  { key: "last_name", label: "Last Name" },
  { key: "branch", label: "Branch Code / Name" },
  { key: "admission_year", label: "Admission Year" },
  { key: "current_academic_year", label: "Current Academic Year" },
  { key: "semester", label: "Semester" },
  { key: "section", label: "Section" },
  { key: "email", label: "Email" },
  { key: "phone", label: "Phone" },
];

export function StudentImportWizard({ open, branches, onClose }: StudentImportWizardProps) {
  const uploadMutation = useUploadStudentWorkbook();
  const inspectMutation = useInspectWorksheet();
  const previewMutation = usePreviewStudentImport();
  const commitMutation = useCommitStudentImport();

  const [step, setStep] = useState<WizardStep>(1);
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [uploadResult, setUploadResult] = useState<ImportUploadResponse | null>(null);
  const [selectedWorksheet, setSelectedWorksheet] = useState<string>("");
  const [worksheetMeta, setWorksheetMeta] = useState<WorksheetsResponse | null>(null);
  const [mapping, setMapping] = useState<ColumnMapping>({});
  const [overrides, setOverrides] = useState<Record<number, RowOverride>>({});
  const [previewResult, setPreviewResult] = useState<ImportPreviewResponse | null>(null);
  const [policy, setPolicy] = useState<ImportPolicy>("insert_only");
  const [commitResult, setCommitResult] = useState<ImportCommitResponse | null>(null);
  const [wizardError, setWizardError] = useState<string | null>(null);

  const handleResetAndClose = () => {
    setStep(1);
    setSelectedFile(null);
    setUploadResult(null);
    setSelectedWorksheet("");
    setWorksheetMeta(null);
    setMapping({});
    setOverrides({});
    setPreviewResult(null);
    setPolicy("insert_only");
    setCommitResult(null);
    setWizardError(null);
    onClose();
  };

  const handleUpload = async () => {
    if (!selectedFile) {
      setWizardError("Please choose an .xlsx or .xls workbook first.");
      return;
    }
    setWizardError(null);
    try {
      const uploaded = await uploadMutation.mutateAsync(selectedFile);
      setUploadResult(uploaded);
      const firstSheet = uploaded.worksheets[0]?.name ?? "";
      setSelectedWorksheet(firstSheet);
      setStep(2);
    } catch (error) {
      setWizardError(error instanceof Error ? error.message : "Failed to upload workbook.");
    }
  };

  const handleInspectWorksheet = async () => {
    if (!uploadResult || !selectedWorksheet) {
      setWizardError("Please select a worksheet.");
      return;
    }
    setWizardError(null);
    try {
      const meta = await inspectMutation.mutateAsync({
        importId: uploadResult.import_id,
        worksheet: selectedWorksheet,
      });
      setWorksheetMeta(meta);
      setMapping(meta.suggested_mapping ?? {});
      setStep(3);
    } catch (error) {
      setWizardError(error instanceof Error ? error.message : "Failed to inspect worksheet columns.");
    }
  };

  const handleRunPreview = async (nextStep: WizardStep = 4) => {
    if (!uploadResult || !selectedWorksheet) return;
    setWizardError(null);
    try {
      const preview = await previewMutation.mutateAsync({
        importId: uploadResult.import_id,
        worksheetName: selectedWorksheet,
        columnMapping: mapping,
        rowOverrides: Object.values(overrides),
      });
      setPreviewResult(preview);
      setStep(nextStep);
    } catch (error) {
      setWizardError(error instanceof Error ? error.message : "Preview validation failed.");
    }
  };

  const handleOverrideChange = (rowNumber: number, field: keyof RowOverride, value: string) => {
    setOverrides((prev) => {
      const existing = prev[rowNumber] ?? { row_number: rowNumber };
      const updated: RowOverride = { ...existing };
      if (field === "admission_year" || field === "semester" || field === "current_academic_year") {
        updated[field] = value.trim() ? Number(value) : null;
      } else if (field !== "row_number") {
        updated[field] = value.trim() ? value : null;
      }
      return { ...prev, [rowNumber]: updated };
    });
  };

  const handleCommit = async () => {
    if (!uploadResult) return;
    setWizardError(null);
    try {
      const result = await commitMutation.mutateAsync({
        importId: uploadResult.import_id,
        policy,
        rowOverrides: Object.values(overrides),
      });
      setCommitResult(result);
      setStep(7);
    } catch (error) {
      setWizardError(error instanceof Error ? error.message : "Import commit failed.");
    }
  };

  const handleDownloadErrors = async () => {
    if (!commitResult) return;
    try {
      const { blob, filename } = await downloadImportErrorsExcel(commitResult.import_id);
      const url = URL.createObjectURL(blob);
      const anchor = document.createElement("a");
      anchor.href = url;
      anchor.download = filename;
      anchor.click();
      URL.revokeObjectURL(url);
    } catch (error) {
      setWizardError(error instanceof Error ? error.message : "Failed to download error report.");
    }
  };

  return (
    <Dialog
      open={open}
      onClose={handleResetAndClose}
      title="Guided Student Excel Import"
      description="Upload an Excel roster, map columns, validate USNs and branches, and commit safely."
      maxWidthClass="max-w-4xl"
    >
      <div className="space-y-5">
        <div className="flex flex-wrap gap-1.5 border-b border-slate-200 pb-3">
          {([1, 2, 3, 4, 5, 6, 7] as WizardStep[]).map((s) => (
            <Badge key={s} variant={step === s ? "default" : step > s ? "success" : "outline"}>
              {STEP_LABELS[s]}
            </Badge>
          ))}
        </div>

        {wizardError ? (
          <div className="rounded-lg border border-rose-200 bg-rose-50 px-3 py-2 text-xs text-rose-700">
            {wizardError}
          </div>
        ) : null}

        {step === 1 ? (
          <div className="space-y-4">
            <div className="rounded-xl border border-dashed border-slate-300 bg-slate-50 p-6 text-center">
              <UploadCloud className="mx-auto h-8 w-8 text-[#1e3a5f]" />
              <p className="mt-2 text-sm font-medium text-slate-800">Select an Excel Workbook (.xlsx or .xls)</p>
              <p className="mt-1 text-xs text-slate-500">
                Files are validated for format and size before reading worksheets.
              </p>
              <div className="mt-4 flex justify-center">
                <Input
                  aria-label="Excel workbook file"
                  type="file"
                  accept=".xlsx,.xls"
                  className="max-w-sm cursor-pointer bg-white"
                  onChange={(e) => setSelectedFile(e.target.files?.[0] ?? null)}
                />
              </div>
              {selectedFile ? (
                <p className="mt-2 text-xs font-medium text-slate-700">
                  Selected: {selectedFile.name} ({Math.max(1, Math.round(selectedFile.size / 1024))} KB)
                </p>
              ) : null}
            </div>
            <div className="flex justify-end gap-2">
              <Button type="button" variant="outline" onClick={handleResetAndClose}>
                Cancel
              </Button>
              <Button type="button" onClick={() => void handleUpload()} disabled={uploadMutation.isPending}>
                {uploadMutation.isPending ? "Uploading..." : "Upload Workbook"}
              </Button>
            </div>
          </div>
        ) : null}

        {step === 2 && uploadResult ? (
          <div className="space-y-4">
            <div className="rounded-lg border border-slate-200 bg-slate-50 p-3 text-xs text-slate-600">
              Uploaded <span className="font-semibold text-slate-900">{uploadResult.original_filename}</span> ·{" "}
              {uploadResult.worksheets.length} worksheet(s) detected.
            </div>
            <div className="space-y-1.5">
              <Label htmlFor="import-worksheet">Select Worksheet *</Label>
              <Select
                id="import-worksheet"
                value={selectedWorksheet}
                onChange={(e) => setSelectedWorksheet(e.target.value)}
              >
                {uploadResult.worksheets.map((ws) => (
                  <option key={ws.name} value={ws.name}>
                    {ws.name} ({ws.row_count} rows, {ws.column_count} columns)
                  </option>
                ))}
              </Select>
            </div>
            <div className="flex justify-between">
              <Button type="button" variant="outline" onClick={() => setStep(1)}>
                Back
              </Button>
              <Button type="button" onClick={() => void handleInspectWorksheet()} disabled={inspectMutation.isPending}>
                {inspectMutation.isPending ? "Reading Worksheet..." : "Inspect Columns"}
              </Button>
            </div>
          </div>
        ) : null}

        {step === 3 && worksheetMeta ? (
          <div className="space-y-4">
            <p className="text-xs text-slate-600">
              Map columns from worksheet <span className="font-semibold">{worksheetMeta.selected_worksheet}</span> to
              ExamSeat student fields. Leave Branch or Admission Year unmapped only if unambiguous in USN.
            </p>
            <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
              {MAPPING_FIELDS.map(({ key, label }) => (
                <div key={key} className="space-y-1">
                  <Label htmlFor={`map-${key}`}>{label}</Label>
                  <Select
                    id={`map-${key}`}
                    value={mapping[key] ?? ""}
                    onChange={(e) =>
                      setMapping((prev) => ({
                        ...prev,
                        [key]: e.target.value || null,
                      }))
                    }
                  >
                    <option value="">-- Not Mapped --</option>
                    {worksheetMeta.columns.map((col) => (
                      <option key={col} value={col}>
                        {col}
                      </option>
                    ))}
                  </Select>
                </div>
              ))}
            </div>
            <div className="flex justify-between">
              <Button type="button" variant="outline" onClick={() => setStep(2)}>
                Back
              </Button>
              <Button type="button" onClick={() => void handleRunPreview(4)} disabled={previewMutation.isPending}>
                {previewMutation.isPending ? "Validating..." : "Run Preview"}
              </Button>
            </div>
          </div>
        ) : null}

        {step === 4 && previewResult ? (
          <div className="space-y-4">
            <div className="grid gap-3 sm:grid-cols-4">
              <div className="rounded-lg border border-slate-200 bg-slate-50 p-3">
                <p className="text-xs text-slate-500">Total Rows</p>
                <p className="text-lg font-bold text-slate-900">{previewResult.summary.total_rows}</p>
              </div>
              <div className="rounded-lg border border-emerald-200 bg-emerald-50 p-3">
                <p className="text-xs text-emerald-700">Valid Records</p>
                <p className="text-lg font-bold text-emerald-800">{previewResult.summary.valid_records}</p>
              </div>
              <div className="rounded-lg border border-rose-200 bg-rose-50 p-3">
                <p className="text-xs text-rose-700">Invalid / Duplicates</p>
                <p className="text-lg font-bold text-rose-800">{previewResult.summary.invalid_records}</p>
              </div>
              <div className="rounded-lg border border-amber-200 bg-amber-50 p-3">
                <p className="text-xs text-amber-800">Existing DB / Warnings</p>
                <p className="text-lg font-bold text-amber-900">
                  {previewResult.summary.existing_database_records} / {previewResult.summary.usn_parsing_warnings}
                </p>
              </div>
            </div>

            <div className="flex flex-wrap gap-2 text-xs text-slate-600">
              <span>Duplicate USNs: {previewResult.summary.duplicate_usns}</span>
              <span>·</span>
              <span>Missing Mandatory: {previewResult.summary.missing_mandatory_fields}</span>
              <span>·</span>
              <span>Unknown Branch Codes: {previewResult.summary.unknown_branch_codes}</span>
            </div>

            <div className="max-h-72 overflow-y-auto rounded-lg border border-slate-200">
              <Table>
                <TableHeader>
                  <TableRow className="bg-slate-50">
                    <TableHead>Row</TableHead>
                    <TableHead>USN</TableHead>
                    <TableHead>Parsed Name / Branch</TableHead>
                    <TableHead>Status</TableHead>
                    <TableHead>Diagnostics</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {previewResult.rows.map((row) => (
                    <TableRow key={row.row_number}>
                      <TableCell className="font-mono text-xs">{row.row_number}</TableCell>
                      <TableCell className="font-mono text-xs font-semibold">{row.normalized_usn ?? "—"}</TableCell>
                      <TableCell className="text-xs">
                        {row.normalized_data
                          ? `${String(row.normalized_data.full_name ?? "")} (${String(row.normalized_data.branch_code ?? "")}, ${String(row.normalized_data.admission_year ?? "")})`
                          : "Incomplete / Invalid"}
                      </TableCell>
                      <TableCell>
                        <Badge
                          variant={
                            row.status === "valid_new"
                              ? "success"
                              : row.status === "valid_existing"
                                ? "warning"
                                : "destructive"
                          }
                        >
                          {row.status}
                        </Badge>
                      </TableCell>
                      <TableCell className="text-xs">
                        {row.validation_errors.map((err) => (
                          <p key={err} className="text-rose-700">
                            {err}
                          </p>
                        ))}
                        {row.warnings.map((warn) => (
                          <p key={warn} className="text-amber-700">
                            {warn}
                          </p>
                        ))}
                      </TableCell>
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
            </div>

            <div className="flex justify-between">
              <Button type="button" variant="outline" onClick={() => setStep(3)}>
                Back to Mapping
              </Button>
              <div className="flex gap-2">
                <Button type="button" variant="outline" onClick={() => setStep(5)}>
                  Review &amp; Correct Rows
                </Button>
                <Button type="button" onClick={() => setStep(6)}>
                  Continue to Confirmation
                </Button>
              </div>
            </div>
          </div>
        ) : null}

        {step === 5 && previewResult ? (
          <div className="space-y-4">
            <p className="text-xs text-slate-600">
              Manually correct rows that have unknown branch codes, parsing warnings, or missing fields, then re-validate.
            </p>
            <div className="max-h-80 space-y-3 overflow-y-auto pr-1">
              {previewResult.rows
                .filter((r) => r.validation_errors.length > 0 || r.warnings.length > 0)
                .map((row) => {
                  const ov = overrides[row.row_number];
                  return (
                    <div key={row.row_number} className="rounded-lg border border-slate-200 bg-slate-50 p-3">
                      <div className="mb-2 flex items-center justify-between">
                        <span className="text-xs font-semibold text-slate-800">
                          Row {row.row_number} · {row.normalized_usn ?? "Missing USN"}
                        </span>
                        <Badge variant="outline">{row.status}</Badge>
                      </div>
                      {row.validation_errors.length > 0 ? (
                        <p className="mb-2 text-xs text-rose-700">{row.validation_errors.join(" ")}</p>
                      ) : null}
                      {row.warnings.length > 0 ? (
                        <p className="mb-2 flex items-center gap-1 text-xs text-amber-800">
                          <AlertTriangle className="h-3.5 w-3.5 shrink-0" />
                          <span>{row.warnings.join(" ")}</span>
                        </p>
                      ) : null}
                      <div className="grid gap-2 sm:grid-cols-4">
                        <Input
                          placeholder="Override USN"
                          value={ov?.usn ?? ""}
                          onChange={(e) => handleOverrideChange(row.row_number, "usn", e.target.value)}
                        />
                        <Input
                          placeholder="Override Full Name"
                          value={ov?.full_name ?? ""}
                          onChange={(e) => handleOverrideChange(row.row_number, "full_name", e.target.value)}
                        />
                        <Select
                          value={ov?.branch_code ?? ""}
                          onChange={(e) => handleOverrideChange(row.row_number, "branch_code", e.target.value)}
                        >
                          <option value="">Override Branch...</option>
                          {branches.map((b) => (
                            <option key={b.id} value={b.code}>
                              {b.code} — {b.display_name}
                            </option>
                          ))}
                        </Select>
                        <Input
                          type="number"
                          placeholder="Override Adm. Year"
                          value={ov?.admission_year ? String(ov.admission_year) : ""}
                          onChange={(e) => handleOverrideChange(row.row_number, "admission_year", e.target.value)}
                        />
                      </div>
                    </div>
                  );
                })}
              {previewResult.rows.every((r) => r.validation_errors.length === 0 && r.warnings.length === 0) ? (
                <div className="rounded-lg border border-emerald-200 bg-emerald-50 p-4 text-xs text-emerald-800">
                  All rows passed validation cleanly with zero errors or warnings.
                </div>
              ) : null}
            </div>
            <div className="flex justify-between">
              <Button type="button" variant="outline" onClick={() => setStep(4)}>
                Back to Preview
              </Button>
              <div className="flex gap-2">
                <Button type="button" variant="outline" onClick={() => void handleRunPreview(5)}>
                  Re-Validate Corrections
                </Button>
                <Button type="button" onClick={() => setStep(6)}>
                  Proceed to Confirmation
                </Button>
              </div>
            </div>
          </div>
        ) : null}

        {step === 6 && previewResult ? (
          <div className="space-y-4">
            <div className="rounded-lg border border-slate-200 bg-slate-50 p-4 text-xs text-slate-700">
              Ready to commit worksheet <span className="font-semibold">{previewResult.selected_worksheet}</span>:{" "}
              {previewResult.summary.valid_records} valid row(s) ({previewResult.summary.existing_database_records}{" "}
              already in database), {previewResult.summary.invalid_records} invalid/duplicate row(s).
            </div>

            <div className="space-y-2">
              <Label>Duplicate / Existing Student Conflict Policy *</Label>
              <div className="grid gap-3 sm:grid-cols-3">
                {[
                  {
                    value: "insert_only" as const,
                    title: "Insert New Students Only",
                    desc: "Inserts new USNs; marks any existing database USN as failed without overwriting.",
                  },
                  {
                    value: "update_existing" as const,
                    title: "Update Existing Students",
                    desc: "Inserts new USNs and explicitly updates matching existing student records.",
                  },
                  {
                    value: "skip_existing" as const,
                    title: "Skip Existing Students",
                    desc: "Inserts new USNs and safely skips existing database records.",
                  },
                ].map((opt) => (
                  <button
                    key={opt.value}
                    type="button"
                    onClick={() => setPolicy(opt.value)}
                    className={`rounded-xl border p-3.5 text-left transition-colors ${
                      policy === opt.value
                        ? "border-[#1e3a5f] bg-[#1e3a5f]/5 ring-1 ring-[#1e3a5f]"
                        : "border-slate-200 bg-white hover:bg-slate-50"
                    }`}
                  >
                    <p className="text-sm font-semibold text-slate-900">{opt.title}</p>
                    <p className="mt-1 text-xs text-slate-500">{opt.desc}</p>
                  </button>
                ))}
              </div>
            </div>

            <div className="flex justify-between">
              <Button type="button" variant="outline" onClick={() => setStep(5)}>
                Back
              </Button>
              <Button type="button" onClick={() => void handleCommit()} disabled={commitMutation.isPending}>
                {commitMutation.isPending ? "Committing Import..." : "Confirm & Commit Import"}
              </Button>
            </div>
          </div>
        ) : null}

        {step === 7 && commitResult ? (
          <div className="space-y-4">
            <div className="flex items-center gap-2.5 rounded-lg border border-emerald-200 bg-emerald-50 p-4 text-sm text-emerald-900">
              <CheckCircle2 className="h-5 w-5 text-emerald-600" />
              <span>
                Import completed under policy <span className="font-semibold">{commitResult.policy}</span>.
              </span>
            </div>

            <div className="grid gap-3 sm:grid-cols-5">
              <div className="rounded-lg border border-emerald-200 bg-white p-3">
                <p className="text-xs text-slate-500">Inserted</p>
                <p className="text-lg font-bold text-emerald-700">{commitResult.report.inserted_records}</p>
              </div>
              <div className="rounded-lg border border-sky-200 bg-white p-3">
                <p className="text-xs text-slate-500">Updated</p>
                <p className="text-lg font-bold text-sky-700">{commitResult.report.updated_records}</p>
              </div>
              <div className="rounded-lg border border-slate-200 bg-white p-3">
                <p className="text-xs text-slate-500">Skipped</p>
                <p className="text-lg font-bold text-slate-700">{commitResult.report.skipped_records}</p>
              </div>
              <div className="rounded-lg border border-rose-200 bg-white p-3">
                <p className="text-xs text-slate-500">Failed</p>
                <p className="text-lg font-bold text-rose-700">{commitResult.report.failed_records}</p>
              </div>
              <div className="rounded-lg border border-amber-200 bg-white p-3">
                <p className="text-xs text-slate-500">Warnings</p>
                <p className="text-lg font-bold text-amber-700">{commitResult.report.warnings}</p>
              </div>
            </div>

            <div className="flex flex-wrap items-center justify-between gap-2 border-t border-slate-200 pt-4">
              {commitResult.report.failed_records > 0 ? (
                <Button type="button" variant="outline" onClick={() => void handleDownloadErrors()}>
                  <Download className="h-4 w-4" />
                  <span>Download Failed Rows (.xlsx)</span>
                </Button>
              ) : (
                <span className="flex items-center gap-1.5 text-xs text-slate-500">
                  <FileSpreadsheet className="h-4 w-4" />
                  <span>Zero failed rows to export.</span>
                </span>
              )}
              <Button type="button" onClick={handleResetAndClose}>
                Done
              </Button>
            </div>
          </div>
        ) : null}
      </div>
    </Dialog>
  );
}
