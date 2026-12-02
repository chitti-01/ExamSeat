import { CheckCircle2, Download, FileSpreadsheet, UploadCloud } from "lucide-react";
import { useEffect, useState } from "react";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Dialog } from "@/components/ui/dialog";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Select } from "@/components/ui/select";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";
import {
  useCommitEligibilityImport,
  useInspectEligibilityWorksheet,
  usePreviewEligibilityImport,
  useUploadEligibilityWorkbook,
} from "@/hooks/useExaminations";
import { downloadEligibilityErrorsExcel } from "@/services/examinationService";
import type {
  ElectiveGroup,
  EligibilityColumnMapping,
  EligibilityCommitResponse,
  EligibilityImportPolicy,
  EligibilityPreviewResponse,
  EligibilityUploadResponse,
  EligibilityWorksheetsResponse,
  Examination,
  ExaminationSubjectMapping,
} from "@/types/examination";

interface EligibilityImportWizardProps {
  open: boolean;
  examination: Examination;
  mappings: ExaminationSubjectMapping[];
  electiveGroups: ElectiveGroup[];
  onClose: () => void;
}

type WizardStep = 1 | 2 | 3 | 4 | 5 | 6 | 7;

const STEP_LABELS: Record<WizardStep, string> = {
  1: "1. Upload",
  2: "2. Worksheet",
  3: "3. Mapping",
  4: "4. Preview",
  5: "5. Validation",
  6: "6. Policy",
  7: "7. Report",
};

const MAPPING_FIELDS: Array<{ key: keyof EligibilityColumnMapping; label: string }> = [
  { key: "usn", label: "USN *" },
  { key: "student_name", label: "Student Name" },
  { key: "branch", label: "Branch" },
  { key: "subject_code", label: "Subject Code" },
  { key: "eligibility_status", label: "Eligibility Status" },
  { key: "remarks", label: "Remarks" },
];

export function EligibilityImportWizard({
  open,
  examination,
  mappings,
  electiveGroups,
  onClose,
}: EligibilityImportWizardProps) {
  const uploadMutation = useUploadEligibilityWorkbook();
  const inspectMutation = useInspectEligibilityWorksheet();
  const previewMutation = usePreviewEligibilityImport();
  const commitMutation = useCommitEligibilityImport();

  const [step, setStep] = useState<WizardStep>(1);
  const [selectedMappingId, setSelectedMappingId] = useState("");
  const [selectedGroupId, setSelectedGroupId] = useState("");
  const [file, setFile] = useState<File | null>(null);
  const [uploadResult, setUploadResult] = useState<EligibilityUploadResponse | null>(null);
  const [selectedWorksheet, setSelectedWorksheet] = useState("");
  const [worksheetMeta, setWorksheetMeta] = useState<EligibilityWorksheetsResponse | null>(null);
  const [colMapping, setColMapping] = useState<EligibilityColumnMapping>({});
  const [previewResult, setPreviewResult] = useState<EligibilityPreviewResponse | null>(null);
  const [policy, setPolicy] = useState<EligibilityImportPolicy>("skip_existing");
  const [commitResult, setCommitResult] = useState<EligibilityCommitResponse | null>(null);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  useEffect(() => {
    if (!open) return;
    setSelectedMappingId(mappings[0]?.id ?? "");
    setSelectedGroupId("");
  }, [open, mappings]);

  const activeMapping = mappings.find((m) => m.id === selectedMappingId) ?? null;
  const matchingGroups = electiveGroups.filter((g) => g.examination_subject_id === selectedMappingId);

  const handleClose = () => {
    setStep(1);
    setFile(null);
    setUploadResult(null);
    setSelectedWorksheet("");
    setWorksheetMeta(null);
    setColMapping({});
    setPreviewResult(null);
    setPolicy("skip_existing");
    setCommitResult(null);
    setErrorMsg(null);
    onClose();
  };

  const handleUpload = async () => {
    if (!activeMapping) {
      setErrorMsg("Select a mapped Subject & Session first.");
      return;
    }
    if (!file) {
      setErrorMsg("Choose an .xlsx or .xls workbook.");
      return;
    }
    setErrorMsg(null);
    try {
      const uploaded = await uploadMutation.mutateAsync({
        examinationId: examination.id,
        subjectId: activeMapping.subject_id,
        sessionId: activeMapping.session_id,
        electiveGroupId: selectedGroupId || undefined,
        file,
      });
      setUploadResult(uploaded);
      setSelectedWorksheet(uploaded.worksheets[0]?.name ?? "");
      setStep(2);
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "Upload failed.");
    }
  };

  const handleInspectWorksheet = async () => {
    if (!uploadResult || !selectedWorksheet) return;
    setErrorMsg(null);
    try {
      const meta = await inspectMutation.mutateAsync({
        importId: uploadResult.import_id,
        worksheet: selectedWorksheet,
      });
      setWorksheetMeta(meta);
      setColMapping(meta.suggested_mapping ?? {});
      setStep(3);
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "Worksheet inspection failed.");
    }
  };

  const handlePreview = async () => {
    if (!uploadResult || !selectedWorksheet) return;
    setErrorMsg(null);
    try {
      const prev = await previewMutation.mutateAsync({
        importId: uploadResult.import_id,
        worksheetName: selectedWorksheet,
        columnMapping: colMapping,
      });
      setPreviewResult(prev);
      setStep(4);
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "Preview validation failed.");
    }
  };

  const handleCommit = async () => {
    if (!uploadResult) return;
    setErrorMsg(null);
    try {
      const res = await commitMutation.mutateAsync({
        importId: uploadResult.import_id,
        policy,
      });
      setCommitResult(res);
      setStep(7);
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "Commit failed.");
    }
  };

  const handleDownloadErrors = async () => {
    if (!commitResult) return;
    try {
      const { blob, filename } = await downloadEligibilityErrorsExcel(commitResult.import_id);
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = filename;
      a.click();
      URL.revokeObjectURL(url);
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "Failed to download error report.");
    }
  };

  return (
    <Dialog
      open={open}
      onClose={handleClose}
      title={`Import Eligible Students — ${examination.code}`}
      description="Validate uploaded Excel student lists strictly against the central Student master registry."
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

        {errorMsg ? (
          <div className="rounded-lg border border-rose-200 bg-rose-50 px-3 py-2 text-xs text-rose-700">
            {errorMsg}
          </div>
        ) : null}

        {step === 1 ? (
          <div className="space-y-4">
            <div className="grid gap-4 sm:grid-cols-2">
              <div className="space-y-1.5">
                <Label htmlFor="elig-import-mapping">Subject &amp; Session *</Label>
                <Select
                  id="elig-import-mapping"
                  value={selectedMappingId}
                  onChange={(e) => {
                    setSelectedMappingId(e.target.value);
                    setSelectedGroupId("");
                  }}
                >
                  <option value="" disabled>
                    Select mapped subject
                  </option>
                  {mappings.map((m) => (
                    <option key={m.id} value={m.id}>
                      {m.subject.code} — {m.subject.name} ({m.session.exam_date} · {m.session.session_type})
                    </option>
                  ))}
                </Select>
              </div>

              <div className="space-y-1.5">
                <Label htmlFor="elig-import-group">Elective Group (optional)</Label>
                <Select
                  id="elig-import-group"
                  value={selectedGroupId}
                  onChange={(e) => setSelectedGroupId(e.target.value)}
                  disabled={matchingGroups.length === 0}
                >
                  <option value="">None / Standard</option>
                  {matchingGroups.map((g) => (
                    <option key={g.id} value={g.id}>
                      {g.group_code} — {g.group_name}
                    </option>
                  ))}
                </Select>
              </div>
            </div>

            <div className="rounded-xl border border-dashed border-slate-300 bg-slate-50 p-6 text-center">
              <UploadCloud className="mx-auto h-8 w-8 text-[#1e3a5f]" />
              <p className="mt-2 text-sm font-medium text-slate-800">Select Examination Eligibility Workbook (.xlsx / .xls)</p>
              <p className="mt-1 text-xs text-slate-500">
                Unknown USNs will be rejected without creating unverified student master records.
              </p>
              <div className="mt-4 flex justify-center">
                <Input
                  aria-label="Eligibility Excel file"
                  type="file"
                  accept=".xlsx,.xls"
                  className="max-w-sm bg-white"
                  onChange={(e) => setFile(e.target.files?.[0] ?? null)}
                />
              </div>
            </div>

            <div className="flex justify-end gap-2">
              <Button type="button" variant="outline" onClick={handleClose}>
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
            <div className="space-y-1.5">
              <Label htmlFor="elig-worksheet">Select Worksheet *</Label>
              <Select
                id="elig-worksheet"
                value={selectedWorksheet}
                onChange={(e) => setSelectedWorksheet(e.target.value)}
              >
                {uploadResult.worksheets.map((ws) => (
                  <option key={ws.name} value={ws.name}>
                    {ws.name} ({ws.row_count} rows, {ws.column_count} cols)
                  </option>
                ))}
              </Select>
            </div>
            <div className="flex justify-between">
              <Button type="button" variant="outline" onClick={() => setStep(1)}>
                Back
              </Button>
              <Button type="button" onClick={() => void handleInspectWorksheet()} disabled={inspectMutation.isPending}>
                {inspectMutation.isPending ? "Reading..." : "Inspect Columns"}
              </Button>
            </div>
          </div>
        ) : null}

        {step === 3 && worksheetMeta ? (
          <div className="space-y-4">
            <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
              {MAPPING_FIELDS.map(({ key, label }) => (
                <div key={key} className="space-y-1">
                  <Label htmlFor={`elig-map-${key}`}>{label}</Label>
                  <Select
                    id={`elig-map-${key}`}
                    value={colMapping[key] ?? ""}
                    onChange={(e) =>
                      setColMapping((prev) => ({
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
              <Button type="button" onClick={() => void handlePreview()} disabled={previewMutation.isPending}>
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
                <p className="text-xs text-emerald-700">Valid / Existing Students</p>
                <p className="text-lg font-bold text-emerald-800">
                  {previewResult.summary.valid_rows} / {previewResult.summary.existing_students}
                </p>
              </div>
              <div className="rounded-lg border border-rose-200 bg-rose-50 p-3">
                <p className="text-xs text-rose-700">Unknown USNs / Invalid</p>
                <p className="text-lg font-bold text-rose-800">
                  {previewResult.summary.unknown_usns} / {previewResult.summary.invalid_rows}
                </p>
              </div>
              <div className="rounded-lg border border-amber-200 bg-amber-50 p-3">
                <p className="text-xs text-amber-800">Dup. Eligibilities / Mismatches</p>
                <p className="text-lg font-bold text-amber-900">
                  {previewResult.summary.duplicate_eligibility_records} /{" "}
                  {previewResult.summary.branch_mismatches + previewResult.summary.subject_mismatches}
                </p>
              </div>
            </div>

            <div className="max-h-64 overflow-y-auto rounded-lg border border-slate-200">
              <Table>
                <TableHeader>
                  <TableRow className="bg-slate-50">
                    <TableHead>Row</TableHead>
                    <TableHead>USN</TableHead>
                    <TableHead>Status</TableHead>
                    <TableHead>Errors / Warnings</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {previewResult.rows.map((r) => (
                    <TableRow key={r.row_number}>
                      <TableCell className="font-mono text-xs">{r.row_number}</TableCell>
                      <TableCell className="font-mono text-xs font-semibold">{r.normalized_usn ?? "—"}</TableCell>
                      <TableCell>
                        <Badge
                          variant={
                            r.status === "valid_new"
                              ? "success"
                              : r.status === "duplicate_eligibility"
                                ? "warning"
                                : "destructive"
                          }
                        >
                          {r.status}
                        </Badge>
                      </TableCell>
                      <TableCell className="text-xs">
                        {r.validation_errors.map((err) => (
                          <p key={err} className="text-rose-700">
                            {err}
                          </p>
                        ))}
                        {r.warnings.map((w) => (
                          <p key={w} className="text-amber-700">
                            {w}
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
                Back
              </Button>
              <div className="flex gap-2">
                <Button type="button" variant="outline" onClick={() => setStep(5)}>
                  Review Validation Summary
                </Button>
                <Button type="button" onClick={() => setStep(6)}>
                  Continue to Policy
                </Button>
              </div>
            </div>
          </div>
        ) : null}

        {step === 5 && previewResult ? (
          <div className="space-y-4">
            <div className="grid gap-3 rounded-xl border border-slate-200 bg-slate-50 p-4 text-xs sm:grid-cols-2">
              <p>Unknown USNs (rejected, never auto-created): <strong>{previewResult.summary.unknown_usns}</strong></p>
              <p>Duplicate USNs in workbook: <strong>{previewResult.summary.duplicate_usns}</strong></p>
              <p>Duplicate existing eligibilities: <strong>{previewResult.summary.duplicate_eligibility_records}</strong></p>
              <p>Subject mismatches: <strong>{previewResult.summary.subject_mismatches}</strong></p>
              <p>Branch mismatches: <strong>{previewResult.summary.branch_mismatches}</strong></p>
              <p>Missing required fields: <strong>{previewResult.summary.missing_required_fields}</strong></p>
            </div>
            <div className="flex justify-between">
              <Button type="button" variant="outline" onClick={() => setStep(4)}>
                Back to Preview
              </Button>
              <Button type="button" onClick={() => setStep(6)}>
                Select Import Policy
              </Button>
            </div>
          </div>
        ) : null}

        {step === 6 && previewResult ? (
          <div className="space-y-4">
            <div className="grid gap-3 sm:grid-cols-3">
              {[
                {
                  value: "insert_only" as const,
                  title: "Insert New Eligibilities Only",
                  desc: "Inserts valid new records; rejects existing eligibility records without modifying them.",
                },
                {
                  value: "skip_existing" as const,
                  title: "Skip Existing Eligibilities",
                  desc: "Inserts valid new records and safely skips already eligible students.",
                },
                {
                  value: "update_existing" as const,
                  title: "Update Existing Eligibility Fields",
                  desc: "Inserts new records and updates status/remarks/elective group on existing ones.",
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
            <div className="flex justify-between">
              <Button type="button" variant="outline" onClick={() => setStep(5)}>
                Back
              </Button>
              <Button type="button" onClick={() => void handleCommit()} disabled={commitMutation.isPending}>
                {commitMutation.isPending ? "Committing..." : "Confirm & Commit Eligibility"}
              </Button>
            </div>
          </div>
        ) : null}

        {step === 7 && commitResult ? (
          <div className="space-y-4">
            <div className="flex items-center gap-2 rounded-lg border border-emerald-200 bg-emerald-50 p-4 text-sm text-emerald-900">
              <CheckCircle2 className="h-5 w-5 text-emerald-600" />
              <span>Eligibility import committed ({commitResult.policy}).</span>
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
            <div className="flex items-center justify-between border-t border-slate-200 pt-4">
              {commitResult.report.failed_records > 0 ? (
                <Button type="button" variant="outline" onClick={() => void handleDownloadErrors()}>
                  <Download className="h-4 w-4" />
                  <span>Download Rejected Rows (.xlsx)</span>
                </Button>
              ) : (
                <span className="flex items-center gap-1.5 text-xs text-slate-500">
                  <FileSpreadsheet className="h-4 w-4" />
                  <span>Zero failed rows.</span>
                </span>
              )}
              <Button type="button" onClick={handleClose}>
                Done
              </Button>
            </div>
          </div>
        ) : null}
      </div>
    </Dialog>
  );
}
