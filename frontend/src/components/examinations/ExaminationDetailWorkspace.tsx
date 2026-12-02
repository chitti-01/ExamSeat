import { ArrowLeft, Download, FileSpreadsheet, Layers, Plus, Trash2 } from "lucide-react";
import { useState } from "react";

import { EligibilityImportWizard } from "@/components/examinations/EligibilityImportWizard";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Select } from "@/components/ui/select";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";
import {
  useCreateElectiveGroup,
  useCreateEligibility,
  useCreateExamSession,
  useDeactivateExamSession,
  useElectiveGroups,
  useEligibilities,
  useExamSessions,
  useExamSubjectMappings,
  useExaminationImports,
  useMapSubjectToExamination,
  useRemoveEligibility,
  useRemoveExamSubjectMapping,
  useSubjects,
} from "@/hooks/useExaminations";
import { useStudents } from "@/hooks/useStudents";
import { downloadEligibilityErrorsExcel } from "@/services/examinationService";
import type { Examination } from "@/types/examination";

interface ExaminationDetailWorkspaceProps {
  examination: Examination;
  onBack: () => void;
}

type DetailTab = "sessions" | "subjects" | "eligibility" | "electives" | "imports";

export function ExaminationDetailWorkspace({ examination, onBack }: ExaminationDetailWorkspaceProps) {
  const [tab, setTab] = useState<DetailTab>("sessions");
  const [importWizardOpen, setImportWizardOpen] = useState(false);
  const [actionError, setActionError] = useState<string | null>(null);

  // Sessions form
  const [sessDate, setSessDate] = useState(examination.start_date);
  const [sessName, setSessName] = useState("");
  const [sessType, setSessType] = useState("FN");
  const [sessStart, setSessStart] = useState("09:30");
  const [sessEnd, setSessEnd] = useState("12:30");

  // Map subject form
  const [mapSubjectId, setMapSubjectId] = useState("");
  const [mapSessionId, setMapSessionId] = useState("");
  const [qpCode, setQpCode] = useState("");

  // Manual eligibility form
  const [eligStudentId, setEligStudentId] = useState("");
  const [eligSubjectId, setEligSubjectId] = useState("");
  const [eligSearch, setEligSearch] = useState("");

  // Elective group form
  const [grpMappingId, setGrpMappingId] = useState("");
  const [grpCode, setGrpCode] = useState("");
  const [grpName, setGrpName] = useState("");
  const [grpPolicy, setGrpPolicy] = useState("same_room_preferred");
  const [grpOverflow, setGrpOverflow] = useState("report_conflict");

  const sessionsQuery = useExamSessions(examination.id);
  const mappingsQuery = useExamSubjectMappings(examination.id);
  const subjectsQuery = useSubjects({ is_active: true, page_size: 200 });
  const eligibilitiesQuery = useEligibilities({
    examination_id: examination.id,
    is_active: true,
    search: eligSearch || undefined,
    page_size: 50,
  });
  const studentsQuery = useStudents({ is_active: true, page_size: 100 });
  const electiveGroupsQuery = useElectiveGroups(examination.id);
  const importsQuery = useExaminationImports(examination.id);

  const createSessionMutation = useCreateExamSession();
  const deactivateSessionMutation = useDeactivateExamSession();
  const mapSubjectMutation = useMapSubjectToExamination();
  const removeMappingMutation = useRemoveExamSubjectMapping();
  const createEligibilityMutation = useCreateEligibility();
  const removeEligibilityMutation = useRemoveEligibility();
  const createElectiveGroupMutation = useCreateElectiveGroup();

  const sessions = sessionsQuery.data ?? [];
  const mappings = mappingsQuery.data ?? [];
  const allSubjects = subjectsQuery.data?.items ?? [];
  const eligibilities = eligibilitiesQuery.data?.items ?? [];
  const students = studentsQuery.data?.items ?? [];
  const electiveGroups = electiveGroupsQuery.data?.items ?? [];
  const importHistory = importsQuery.data?.items ?? [];

  const electiveMappings = mappings.filter((m) => m.subject.category.toLowerCase().includes("elective"));

  const handleCreateSession = async (e: React.FormEvent) => {
    e.preventDefault();
    setActionError(null);
    try {
      await createSessionMutation.mutateAsync({
        examId: examination.id,
        payload: {
          exam_date: sessDate,
          session_name: sessName.trim(),
          session_type: sessType.trim(),
          start_time: sessStart.length === 5 ? `${sessStart}:00` : sessStart,
          end_time: sessEnd.length === 5 ? `${sessEnd}:00` : sessEnd,
        },
      });
      setSessName("");
    } catch (err) {
      setActionError(err instanceof Error ? err.message : "Failed to create session.");
    }
  };

  const handleMapSubject = async (e: React.FormEvent) => {
    e.preventDefault();
    setActionError(null);
    if (!mapSubjectId || !mapSessionId) return;
    try {
      await mapSubjectMutation.mutateAsync({
        examId: examination.id,
        payload: {
          subject_id: mapSubjectId,
          session_id: mapSessionId,
          question_paper_code: qpCode.trim() || null,
        },
      });
      setMapSubjectId("");
      setQpCode("");
    } catch (err) {
      setActionError(err instanceof Error ? err.message : "Failed to map subject.");
    }
  };

  const handleAddEligibility = async (e: React.FormEvent) => {
    e.preventDefault();
    setActionError(null);
    if (!eligStudentId || !eligSubjectId) return;
    try {
      await createEligibilityMutation.mutateAsync({
        student_id: eligStudentId,
        examination_id: examination.id,
        subject_id: eligSubjectId,
      });
      setEligStudentId("");
    } catch (err) {
      setActionError(err instanceof Error ? err.message : "Failed to add student eligibility.");
    }
  };

  const handleCreateElectiveGroup = async (e: React.FormEvent) => {
    e.preventDefault();
    setActionError(null);
    if (!grpMappingId) return;
    try {
      await createElectiveGroupMutation.mutateAsync({
        examination_id: examination.id,
        examination_subject_id: grpMappingId,
        group_code: grpCode.trim(),
        group_name: grpName.trim(),
        grouping_policy: grpPolicy,
        overflow_policy: grpOverflow,
      });
      setGrpCode("");
      setGrpName("");
    } catch (err) {
      setActionError(err instanceof Error ? err.message : "Failed to create elective group.");
    }
  };

  const handleDownloadErrors = async (importId: string) => {
    try {
      const { blob, filename } = await downloadEligibilityErrorsExcel(importId);
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = filename;
      a.click();
      URL.revokeObjectURL(url);
    } catch (err) {
      setActionError(err instanceof Error ? err.message : "Failed to download error report.");
    }
  };

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-slate-200 bg-white p-4 shadow-xs">
        <div className="flex items-center gap-3">
          <Button type="button" variant="outline" size="sm" onClick={onBack}>
            <ArrowLeft className="h-4 w-4" />
            <span>Back to List</span>
          </Button>
          <div>
            <div className="flex items-center gap-2">
              <span className="font-mono text-xs font-bold text-[#1e3a5f]">{examination.code}</span>
              <Badge variant="outline">{examination.exam_type.toUpperCase()}</Badge>
              <Badge variant={examination.is_active ? "success" : "secondary"}>{examination.status}</Badge>
            </div>
            <h3 className="text-base font-semibold text-slate-900">{examination.name}</h3>
            <p className="text-xs text-slate-500">
              {examination.academic_year} · {examination.start_date} to {examination.end_date}
            </p>
          </div>
        </div>

        <Button
          type="button"
          size="sm"
          onClick={() => setImportWizardOpen(true)}
          disabled={mappings.length === 0}
        >
          <FileSpreadsheet className="h-4 w-4" />
          <span>Import Eligibility Excel</span>
        </Button>
      </div>

      {actionError ? (
        <div className="rounded-lg border border-rose-200 bg-rose-50 px-4 py-2.5 text-xs text-rose-700">
          {actionError}
        </div>
      ) : null}

      <div className="flex flex-wrap gap-2 border-b border-slate-200 pb-2">
        {[
          { id: "sessions" as const, label: `Sessions (${sessions.length})` },
          { id: "subjects" as const, label: `Mapped Subjects (${mappings.length})` },
          { id: "eligibility" as const, label: `Student Eligibility (${eligibilitiesQuery.data?.total ?? 0})` },
          { id: "electives" as const, label: `Elective Groups (${electiveGroups.length})` },
          { id: "imports" as const, label: `Import History (${importHistory.length})` },
        ].map((item) => (
          <Button
            key={item.id}
            type="button"
            variant={tab === item.id ? "default" : "ghost"}
            size="sm"
            onClick={() => setTab(item.id)}
          >
            {item.label}
          </Button>
        ))}
      </div>

      {tab === "sessions" ? (
        <div className="space-y-4">
          <Card>
            <CardHeader>
              <CardTitle className="text-sm">Add Examination Session</CardTitle>
            </CardHeader>
            <CardContent>
              <form onSubmit={(e) => void handleCreateSession(e)} className="grid gap-3 sm:grid-cols-6">
                <div className="space-y-1">
                  <Label htmlFor="sess-date">Date *</Label>
                  <Input id="sess-date" type="date" required value={sessDate} onChange={(e) => setSessDate(e.target.value)} />
                </div>
                <div className="space-y-1 sm:col-span-2">
                  <Label htmlFor="sess-name">Session Name *</Label>
                  <Input
                    id="sess-name"
                    required
                    placeholder="e.g. Forenoon Session"
                    value={sessName}
                    onChange={(e) => setSessName(e.target.value)}
                  />
                </div>
                <div className="space-y-1">
                  <Label htmlFor="sess-type">Type *</Label>
                  <Input
                    id="sess-type"
                    required
                    placeholder="FN / AN"
                    value={sessType}
                    onChange={(e) => setSessType(e.target.value)}
                  />
                </div>
                <div className="space-y-1">
                  <Label htmlFor="sess-start">Start *</Label>
                  <Input id="sess-start" type="time" required value={sessStart} onChange={(e) => setSessStart(e.target.value)} />
                </div>
                <div className="flex items-end gap-2">
                  <div className="flex-1 space-y-1">
                    <Label htmlFor="sess-end">End *</Label>
                    <Input id="sess-end" type="time" required value={sessEnd} onChange={(e) => setSessEnd(e.target.value)} />
                  </div>
                  <Button type="submit" size="sm" disabled={createSessionMutation.isPending}>
                    <Plus className="h-4 w-4" />
                    <span>Add</span>
                  </Button>
                </div>
              </form>
            </CardContent>
          </Card>

          <Card>
            <CardContent className="p-0">
              {sessions.length === 0 ? (
                <div className="p-8 text-center text-sm text-slate-500">No sessions scheduled yet.</div>
              ) : (
                <Table>
                  <TableHeader>
                    <TableRow className="bg-slate-50">
                      <TableHead>Date</TableHead>
                      <TableHead>Session Name</TableHead>
                      <TableHead>Type</TableHead>
                      <TableHead>Window</TableHead>
                      <TableHead>Subjects</TableHead>
                      <TableHead>Status</TableHead>
                      <TableHead className="text-right">Action</TableHead>
                    </TableRow>
                  </TableHeader>
                  <TableBody>
                    {sessions.map((s) => (
                      <TableRow key={s.id}>
                        <TableCell className="font-mono text-xs">{s.exam_date}</TableCell>
                        <TableCell className="font-medium">{s.session_name}</TableCell>
                        <TableCell>
                          <Badge variant="outline">{s.session_type}</Badge>
                        </TableCell>
                        <TableCell className="text-xs">
                          {s.start_time.slice(0, 5)} – {s.end_time.slice(0, 5)}
                        </TableCell>
                        <TableCell>{s.subject_count}</TableCell>
                        <TableCell>
                          <Badge variant={s.is_active ? "success" : "secondary"}>{s.status}</Badge>
                        </TableCell>
                        <TableCell className="text-right">
                          {s.is_active ? (
                            <Button
                              type="button"
                              variant="ghost"
                              size="sm"
                              onClick={() => void deactivateSessionMutation.mutateAsync(s.id)}
                            >
                              Deactivate
                            </Button>
                          ) : null}
                        </TableCell>
                      </TableRow>
                    ))}
                  </TableBody>
                </Table>
              )}
            </CardContent>
          </Card>
        </div>
      ) : null}

      {tab === "subjects" ? (
        <div className="space-y-4">
          <Card>
            <CardHeader>
              <CardTitle className="text-sm">Map Subject to Examination Session</CardTitle>
            </CardHeader>
            <CardContent>
              <form onSubmit={(e) => void handleMapSubject(e)} className="grid gap-3 sm:grid-cols-4">
                <div className="space-y-1">
                  <Label htmlFor="map-subject">Reusable Subject *</Label>
                  <Select id="map-subject" required value={mapSubjectId} onChange={(e) => setMapSubjectId(e.target.value)}>
                    <option value="">Select subject...</option>
                    {allSubjects.map((s) => (
                      <option key={s.id} value={s.id}>
                        {s.code} — {s.name} ({s.category})
                      </option>
                    ))}
                  </Select>
                </div>
                <div className="space-y-1">
                  <Label htmlFor="map-session">Examination Session *</Label>
                  <Select id="map-session" required value={mapSessionId} onChange={(e) => setMapSessionId(e.target.value)}>
                    <option value="">Select session...</option>
                    {sessions
                      .filter((s) => s.is_active)
                      .map((s) => (
                        <option key={s.id} value={s.id}>
                          {s.exam_date} · {s.session_name} ({s.session_type})
                        </option>
                      ))}
                  </Select>
                </div>
                <div className="space-y-1">
                  <Label htmlFor="map-qp">Question Paper Code</Label>
                  <Input id="map-qp" placeholder="Optional QP code" value={qpCode} onChange={(e) => setQpCode(e.target.value)} />
                </div>
                <div className="flex items-end">
                  <Button type="submit" size="sm" disabled={mapSubjectMutation.isPending}>
                    <Plus className="h-4 w-4" />
                    <span>Map Subject</span>
                  </Button>
                </div>
              </form>
            </CardContent>
          </Card>

          <Card>
            <CardContent className="p-0">
              {mappings.length === 0 ? (
                <div className="p-8 text-center text-sm text-slate-500">No subjects mapped to this examination yet.</div>
              ) : (
                <Table>
                  <TableHeader>
                    <TableRow className="bg-slate-50">
                      <TableHead>Subject</TableHead>
                      <TableHead>Branch / Sem</TableHead>
                      <TableHead>Category</TableHead>
                      <TableHead>Session</TableHead>
                      <TableHead>Eligible Students</TableHead>
                      <TableHead className="text-right">Action</TableHead>
                    </TableRow>
                  </TableHeader>
                  <TableBody>
                    {mappings.map((m) => (
                      <TableRow key={m.id}>
                        <TableCell>
                          <p className="font-mono text-xs font-semibold">{m.subject.code}</p>
                          <p className="text-xs text-slate-600">{m.subject.name}</p>
                        </TableCell>
                        <TableCell className="text-xs">
                          {m.subject.branch ? m.subject.branch.code : "Multi-Branch"}
                          {m.subject.semester ? ` · Sem ${m.subject.semester}` : ""}
                        </TableCell>
                        <TableCell>
                          <Badge variant={m.subject.category === "elective" ? "default" : "outline"}>
                            {m.subject.category}
                          </Badge>
                        </TableCell>
                        <TableCell className="text-xs">
                          {m.session.exam_date} · {m.session.session_name}
                        </TableCell>
                        <TableCell className="font-semibold">{m.eligible_student_count}</TableCell>
                        <TableCell className="text-right">
                          <Button
                            type="button"
                            variant="ghost"
                            size="icon"
                            onClick={() =>
                              void removeMappingMutation.mutateAsync(m.id).catch((err) => {
                                setActionError(err instanceof Error ? err.message : "Cannot remove mapping.");
                              })
                            }
                            aria-label={`Remove ${m.subject.code}`}
                          >
                            <Trash2 className="h-4 w-4 text-rose-600" />
                          </Button>
                        </TableCell>
                      </TableRow>
                    ))}
                  </TableBody>
                </Table>
              )}
            </CardContent>
          </Card>
        </div>
      ) : null}

      {tab === "eligibility" ? (
        <div className="space-y-4">
          <Card>
            <CardHeader>
              <CardTitle className="text-sm">Add Individual Student Eligibility</CardTitle>
            </CardHeader>
            <CardContent>
              <form onSubmit={(e) => void handleAddEligibility(e)} className="grid gap-3 sm:grid-cols-3">
                <div className="space-y-1">
                  <Label htmlFor="elig-student">Master Student *</Label>
                  <Select id="elig-student" required value={eligStudentId} onChange={(e) => setEligStudentId(e.target.value)}>
                    <option value="">Select student...</option>
                    {students.map((st) => (
                      <option key={st.id} value={st.id}>
                        {st.usn} — {st.full_name} ({st.branch.code})
                      </option>
                    ))}
                  </Select>
                </div>
                <div className="space-y-1">
                  <Label htmlFor="elig-subject">Mapped Subject *</Label>
                  <Select id="elig-subject" required value={eligSubjectId} onChange={(e) => setEligSubjectId(e.target.value)}>
                    <option value="">Select mapped subject...</option>
                    {mappings.map((m) => (
                      <option key={m.subject_id} value={m.subject_id}>
                        {m.subject.code} — {m.subject.name}
                      </option>
                    ))}
                  </Select>
                </div>
                <div className="flex items-end">
                  <Button type="submit" size="sm" disabled={createEligibilityMutation.isPending}>
                    <Plus className="h-4 w-4" />
                    <span>Add Eligibility</span>
                  </Button>
                </div>
              </form>
            </CardContent>
          </Card>

          <div className="flex items-center justify-between gap-3">
            <Input
              aria-label="Search eligible students"
              placeholder="Search eligible students by USN or name"
              className="max-w-sm bg-white"
              value={eligSearch}
              onChange={(e) => setEligSearch(e.target.value)}
            />
          </div>

          <Card>
            <CardContent className="p-0">
              {eligibilities.length === 0 ? (
                <div className="p-8 text-center text-sm text-slate-500">
                  No eligible students registered yet. Add students manually or import an Excel list.
                </div>
              ) : (
                <Table>
                  <TableHeader>
                    <TableRow className="bg-slate-50">
                      <TableHead>USN / Student</TableHead>
                      <TableHead>Branch</TableHead>
                      <TableHead>Subject</TableHead>
                      <TableHead>Session</TableHead>
                      <TableHead>Source / Status</TableHead>
                      <TableHead className="text-right">Action</TableHead>
                    </TableRow>
                  </TableHeader>
                  <TableBody>
                    {eligibilities.map((row) => (
                      <TableRow key={row.id}>
                        <TableCell>
                          <p className="font-mono text-xs font-semibold">{row.student_usn}</p>
                          <p className="text-xs text-slate-700">{row.student_name}</p>
                        </TableCell>
                        <TableCell className="text-xs">
                          {row.student_branch_code} ({row.student_branch_name})
                        </TableCell>
                        <TableCell className="text-xs">
                          <span className="font-mono font-semibold">{row.subject_code}</span> · {row.subject_name}
                        </TableCell>
                        <TableCell className="text-xs">
                          {row.exam_date} · {row.session_name}
                        </TableCell>
                        <TableCell>
                          <Badge variant="success">{row.eligibility_status}</Badge>
                          <span className="ml-2 text-[11px] text-slate-500">{row.import_source}</span>
                        </TableCell>
                        <TableCell className="text-right">
                          <Button
                            type="button"
                            variant="ghost"
                            size="icon"
                            onClick={() => void removeEligibilityMutation.mutateAsync(row.id)}
                            aria-label={`Remove eligibility ${row.student_usn}`}
                          >
                            <Trash2 className="h-4 w-4 text-rose-600" />
                          </Button>
                        </TableCell>
                      </TableRow>
                    ))}
                  </TableBody>
                </Table>
              )}
            </CardContent>
          </Card>
        </div>
      ) : null}

      {tab === "electives" ? (
        <div className="space-y-4">
          <Card>
            <CardHeader>
              <CardTitle className="text-sm">Create Multi-Branch Elective Group</CardTitle>
            </CardHeader>
            <CardContent>
              <form onSubmit={(e) => void handleCreateElectiveGroup(e)} className="grid gap-3 sm:grid-cols-6">
                <div className="space-y-1">
                  <Label htmlFor="grp-mapping">Elective Subject *</Label>
                  <Select id="grp-mapping" required value={grpMappingId} onChange={(e) => setGrpMappingId(e.target.value)}>
                    <option value="">Select elective...</option>
                    {electiveMappings.map((m) => (
                      <option key={m.id} value={m.id}>
                        {m.subject.code} — {m.subject.name}
                      </option>
                    ))}
                  </Select>
                </div>
                <div className="space-y-1">
                  <Label htmlFor="grp-code">Group Code *</Label>
                  <Input id="grp-code" required placeholder="ELEC-OE1" value={grpCode} onChange={(e) => setGrpCode(e.target.value)} />
                </div>
                <div className="space-y-1">
                  <Label htmlFor="grp-name">Group Name *</Label>
                  <Input id="grp-name" required placeholder="Open Elective Cohort" value={grpName} onChange={(e) => setGrpName(e.target.value)} />
                </div>
                <div className="space-y-1">
                  <Label htmlFor="grp-policy">Grouping Policy</Label>
                  <Select id="grp-policy" value={grpPolicy} onChange={(e) => setGrpPolicy(e.target.value)}>
                    <option value="same_room_preferred">Same Room Preferred</option>
                    <option value="same_block_preferred">Same Block Preferred</option>
                  </Select>
                </div>
                <div className="space-y-1">
                  <Label htmlFor="grp-overflow">Overflow Policy</Label>
                  <Select id="grp-overflow" value={grpOverflow} onChange={(e) => setGrpOverflow(e.target.value)}>
                    <option value="report_conflict">Report Conflict</option>
                    <option value="configurable_split">Configurable Split (Pending Univ.)</option>
                  </Select>
                </div>
                <div className="flex items-end">
                  <Button type="submit" size="sm" disabled={createElectiveGroupMutation.isPending}>
                    <Layers className="h-4 w-4" />
                    <span>Add Group</span>
                  </Button>
                </div>
              </form>
            </CardContent>
          </Card>

          <div className="grid gap-4 md:grid-cols-2">
            {electiveGroups.length === 0 ? (
              <Card className="md:col-span-2">
                <CardContent className="p-8 text-center text-sm text-slate-500">
                  No elective groups configured for this examination yet.
                </CardContent>
              </Card>
            ) : (
              electiveGroups.map((g) => (
                <Card key={g.id}>
                  <CardHeader>
                    <div className="flex items-center justify-between">
                      <Badge variant="outline">{g.group_code}</Badge>
                      <Badge variant="default">{g.student_count} students</Badge>
                    </div>
                    <CardTitle className="mt-1 text-base">{g.group_name}</CardTitle>
                    <p className="text-xs text-slate-500">
                      {g.subject_code} — {g.subject_name} · Policy: {g.grouping_policy} / {g.overflow_policy}
                    </p>
                  </CardHeader>
                  <CardContent>
                    <p className="mb-2 text-xs font-semibold uppercase tracking-wider text-slate-400">
                      Branch Breakdown
                    </p>
                    {g.branch_breakdown.length === 0 ? (
                      <p className="text-xs text-slate-500">No eligible students linked yet.</p>
                    ) : (
                      <div className="flex flex-wrap gap-2">
                        {g.branch_breakdown.map((b) => (
                          <Badge key={b.branch_code} variant="secondary">
                            {b.branch_code} ({b.branch_name}): {b.student_count}
                          </Badge>
                        ))}
                      </div>
                    )}
                  </CardContent>
                </Card>
              ))
            )}
          </div>
        </div>
      ) : null}

      {tab === "imports" ? (
        <Card>
          <CardContent className="p-0">
            {importHistory.length === 0 ? (
              <div className="p-8 text-center text-sm text-slate-500">No Excel eligibility imports recorded yet.</div>
            ) : (
              <Table>
                <TableHeader>
                  <TableRow className="bg-slate-50">
                    <TableHead>File / Subject</TableHead>
                    <TableHead>Status / Policy</TableHead>
                    <TableHead>Counts</TableHead>
                    <TableHead>Created</TableHead>
                    <TableHead className="text-right">Report</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {importHistory.map((imp) => (
                    <TableRow key={imp.import_id}>
                      <TableCell>
                        <p className="font-medium text-slate-900">{imp.original_filename}</p>
                        <p className="text-xs text-slate-500">
                          {imp.subject_code} · {imp.session_name}
                        </p>
                      </TableCell>
                      <TableCell>
                        <Badge variant={imp.status === "committed" ? "success" : "outline"}>{imp.status}</Badge>
                        {imp.policy ? <span className="ml-2 text-xs text-slate-500">{imp.policy}</span> : null}
                      </TableCell>
                      <TableCell className="text-xs">
                        {imp.inserted_count} ins · {imp.skipped_count} skip · {imp.failed_count} fail
                      </TableCell>
                      <TableCell className="text-xs text-slate-500">
                        {new Date(imp.created_at).toLocaleString()}
                      </TableCell>
                      <TableCell className="text-right">
                        {imp.failed_count > 0 ? (
                          <Button
                            type="button"
                            variant="outline"
                            size="sm"
                            onClick={() => void handleDownloadErrors(imp.import_id)}
                          >
                            <Download className="h-3.5 w-3.5" />
                            <span>Errors (.xlsx)</span>
                          </Button>
                        ) : (
                          <span className="text-xs text-slate-400">—</span>
                        )}
                      </TableCell>
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
            )}
          </CardContent>
        </Card>
      ) : null}

      <EligibilityImportWizard
        open={importWizardOpen}
        examination={examination}
        mappings={mappings}
        electiveGroups={electiveGroups}
        onClose={() => setImportWizardOpen(false)}
      />
    </div>
  );
}
