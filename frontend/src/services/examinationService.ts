import { apiDownloadBlob, apiRequest } from "@/services/apiClient";
import type { PaginatedResponse } from "@/types/branch";
import type {
  ElectiveGroup,
  ElectiveGroupCreateInput,
  EligibilityColumnMapping,
  EligibilityCommitResponse,
  EligibilityImportPolicy,
  EligibilityPreviewResponse,
  EligibilityQueryParams,
  EligibilityUploadResponse,
  EligibilityWorksheetsResponse,
  Examination,
  ExaminationCreateInput,
  ExaminationImportSummary,
  ExaminationQueryParams,
  ExaminationSession,
  ExaminationSessionCreateInput,
  ExaminationSessionUpdateInput,
  ExaminationStats,
  ExaminationSubjectCreateInput,
  ExaminationSubjectMapping,
  ExaminationUpdateInput,
  StudentEligibility,
  StudentEligibilityCreateInput,
  Subject,
  SubjectCreateInput,
  SubjectQueryParams,
  SubjectUpdateInput,
} from "@/types/examination";

export async function fetchExaminations(params: ExaminationQueryParams = {}): Promise<PaginatedResponse<Examination>> {
  const sp = new URLSearchParams();
  if (params.search) sp.set("search", params.search);
  if (params.exam_type) sp.set("exam_type", params.exam_type);
  if (params.academic_year) sp.set("academic_year", params.academic_year);
  if (params.semester !== undefined) sp.set("semester", String(params.semester));
  if (params.status) sp.set("status", params.status);
  if (params.is_active !== undefined) sp.set("is_active", String(params.is_active));
  if (params.page !== undefined) sp.set("page", String(params.page));
  sp.set("page_size", String(params.page_size ?? 20));
  if (params.sort_by) sp.set("sort_by", params.sort_by);
  if (params.sort_order) sp.set("sort_order", params.sort_order);
  const qs = sp.toString();
  return apiRequest<PaginatedResponse<Examination>>(`/api/v1/examinations${qs ? `?${qs}` : ""}`);
}

export async function fetchExaminationStats(): Promise<ExaminationStats> {
  return apiRequest<ExaminationStats>("/api/v1/examinations/stats");
}

export async function createExamination(payload: ExaminationCreateInput): Promise<Examination> {
  return apiRequest<Examination>("/api/v1/examinations", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export async function updateExamination(examId: string, payload: ExaminationUpdateInput): Promise<Examination> {
  return apiRequest<Examination>(`/api/v1/examinations/${examId}`, {
    method: "PUT",
    body: JSON.stringify(payload),
  });
}

export async function archiveExamination(examId: string): Promise<Examination> {
  return apiRequest<Examination>(`/api/v1/examinations/${examId}/archive`, {
    method: "POST",
  });
}

export async function fetchExamSessions(examId: string): Promise<ExaminationSession[]> {
  return apiRequest<ExaminationSession[]>(`/api/v1/examinations/${examId}/sessions`);
}

export async function createExamSession(
  examId: string,
  payload: ExaminationSessionCreateInput,
): Promise<ExaminationSession> {
  return apiRequest<ExaminationSession>(`/api/v1/examinations/${examId}/sessions`, {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export async function updateExamSession(
  sessionId: string,
  payload: ExaminationSessionUpdateInput,
): Promise<ExaminationSession> {
  return apiRequest<ExaminationSession>(`/api/v1/examination-sessions/${sessionId}`, {
    method: "PUT",
    body: JSON.stringify(payload),
  });
}

export async function deactivateExamSession(sessionId: string): Promise<ExaminationSession> {
  return apiRequest<ExaminationSession>(`/api/v1/examination-sessions/${sessionId}`, {
    method: "DELETE",
  });
}

export async function fetchSubjects(params: SubjectQueryParams = {}): Promise<PaginatedResponse<Subject>> {
  const sp = new URLSearchParams();
  if (params.search) sp.set("search", params.search);
  if (params.branch_id) sp.set("branch_id", params.branch_id);
  if (params.semester !== undefined) sp.set("semester", String(params.semester));
  if (params.category) sp.set("category", params.category);
  if (params.is_active !== undefined) sp.set("is_active", String(params.is_active));
  if (params.page !== undefined) sp.set("page", String(params.page));
  sp.set("page_size", String(params.page_size ?? 50));
  const qs = sp.toString();
  return apiRequest<PaginatedResponse<Subject>>(`/api/v1/subjects${qs ? `?${qs}` : ""}`);
}

export async function createSubject(payload: SubjectCreateInput): Promise<Subject> {
  return apiRequest<Subject>("/api/v1/subjects", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export async function updateSubject(subjectId: string, payload: SubjectUpdateInput): Promise<Subject> {
  return apiRequest<Subject>(`/api/v1/subjects/${subjectId}`, {
    method: "PUT",
    body: JSON.stringify(payload),
  });
}

export async function deactivateSubject(subjectId: string): Promise<Subject> {
  return apiRequest<Subject>(`/api/v1/subjects/${subjectId}`, {
    method: "DELETE",
  });
}

export async function fetchExamSubjectMappings(examId: string): Promise<ExaminationSubjectMapping[]> {
  return apiRequest<ExaminationSubjectMapping[]>(`/api/v1/examinations/${examId}/subjects`);
}

export async function mapSubjectToExamination(
  examId: string,
  payload: ExaminationSubjectCreateInput,
): Promise<ExaminationSubjectMapping> {
  return apiRequest<ExaminationSubjectMapping>(`/api/v1/examinations/${examId}/subjects`, {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export async function removeExamSubjectMapping(mappingId: string): Promise<{ deleted_mapping_id: string; message: string }> {
  return apiRequest<{ deleted_mapping_id: string; message: string }>(`/api/v1/examination-subjects/${mappingId}`, {
    method: "DELETE",
  });
}

export async function fetchEligibilities(
  params: EligibilityQueryParams = {},
): Promise<PaginatedResponse<StudentEligibility>> {
  const sp = new URLSearchParams();
  if (params.examination_id) sp.set("examination_id", params.examination_id);
  if (params.subject_id) sp.set("subject_id", params.subject_id);
  if (params.session_id) sp.set("session_id", params.session_id);
  if (params.elective_group_id) sp.set("elective_group_id", params.elective_group_id);
  if (params.branch_id) sp.set("branch_id", params.branch_id);
  if (params.eligibility_status) sp.set("eligibility_status", params.eligibility_status);
  if (params.is_active !== undefined) sp.set("is_active", String(params.is_active));
  if (params.search) sp.set("search", params.search);
  if (params.page !== undefined) sp.set("page", String(params.page));
  sp.set("page_size", String(params.page_size ?? 20));
  const qs = sp.toString();
  return apiRequest<PaginatedResponse<StudentEligibility>>(`/api/v1/eligibilities${qs ? `?${qs}` : ""}`);
}

export async function createEligibility(payload: StudentEligibilityCreateInput): Promise<StudentEligibility> {
  return apiRequest<StudentEligibility>("/api/v1/eligibilities", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export async function removeEligibility(eligibilityId: string): Promise<StudentEligibility> {
  return apiRequest<StudentEligibility>(`/api/v1/eligibilities/${eligibilityId}`, {
    method: "DELETE",
  });
}

export async function fetchElectiveGroups(examinationId?: string): Promise<PaginatedResponse<ElectiveGroup>> {
  const qs = examinationId ? `?examination_id=${encodeURIComponent(examinationId)}` : "";
  return apiRequest<PaginatedResponse<ElectiveGroup>>(`/api/v1/elective-groups${qs}`);
}

export async function createElectiveGroup(payload: ElectiveGroupCreateInput): Promise<ElectiveGroup> {
  return apiRequest<ElectiveGroup>("/api/v1/elective-groups", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export async function fetchExaminationImports(examinationId?: string): Promise<PaginatedResponse<ExaminationImportSummary>> {
  const qs = examinationId ? `?examination_id=${encodeURIComponent(examinationId)}` : "";
  return apiRequest<PaginatedResponse<ExaminationImportSummary>>(`/api/v1/examination-imports${qs}`);
}

export async function uploadEligibilityWorkbook(params: {
  examinationId: string;
  subjectId: string;
  sessionId?: string;
  electiveGroupId?: string;
  file: File;
}): Promise<EligibilityUploadResponse> {
  const fd = new FormData();
  fd.append("examination_id", params.examinationId);
  fd.append("subject_id", params.subjectId);
  if (params.sessionId) fd.append("session_id", params.sessionId);
  if (params.electiveGroupId) fd.append("elective_group_id", params.electiveGroupId);
  fd.append("file", params.file);
  return apiRequest<EligibilityUploadResponse>("/api/v1/examination-imports/upload", {
    method: "POST",
    body: fd,
  });
}

export async function fetchEligibilityWorksheets(
  importId: string,
  worksheet?: string,
): Promise<EligibilityWorksheetsResponse> {
  const qs = worksheet ? `?worksheet=${encodeURIComponent(worksheet)}` : "";
  return apiRequest<EligibilityWorksheetsResponse>(`/api/v1/examination-imports/${importId}/worksheets${qs}`);
}

export async function previewEligibilityImport(
  importId: string,
  payload: { worksheet_name: string; column_mapping: EligibilityColumnMapping },
): Promise<EligibilityPreviewResponse> {
  return apiRequest<EligibilityPreviewResponse>(`/api/v1/examination-imports/${importId}/preview`, {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export async function commitEligibilityImport(
  importId: string,
  policy: EligibilityImportPolicy,
): Promise<EligibilityCommitResponse> {
  return apiRequest<EligibilityCommitResponse>(`/api/v1/examination-imports/${importId}/commit`, {
    method: "POST",
    body: JSON.stringify({ policy }),
  });
}

export async function downloadEligibilityErrorsExcel(importId: string): Promise<{ blob: Blob; filename: string }> {
  return apiDownloadBlob(`/api/v1/examination-imports/${importId}/errors?format=xlsx`);
}
