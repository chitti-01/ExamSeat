import { apiRequest } from "@/services/apiClient";
import type {
  Student,
  StudentCreateInput,
  StudentListResponse,
  StudentQueryParams,
  StudentStats,
  StudentUpdateInput,
} from "@/types/student";

export async function fetchStudents(params: StudentQueryParams = {}): Promise<StudentListResponse> {
  const sp = new URLSearchParams();
  if (params.search) sp.set("search", params.search);
  if (params.usn) sp.set("usn", params.usn);
  if (params.name) sp.set("name", params.name);
  if (params.branch_id) sp.set("branch_id", params.branch_id);
  if (params.branch_code) sp.set("branch_code", params.branch_code);
  if (params.admission_year !== undefined) sp.set("admission_year", String(params.admission_year));
  if (params.semester !== undefined) sp.set("semester", String(params.semester));
  if (params.is_active !== undefined) sp.set("is_active", String(params.is_active));
  if (params.page !== undefined) sp.set("page", String(params.page));
  if (params.page_size !== undefined) sp.set("page_size", String(params.page_size));
  if (params.sort_by) sp.set("sort_by", params.sort_by);
  if (params.sort_order) sp.set("sort_order", params.sort_order);

  const qs = sp.toString();
  return apiRequest<StudentListResponse>(`/api/v1/students${qs ? `?${qs}` : ""}`);
}

export async function fetchStudentStats(): Promise<StudentStats> {
  return apiRequest<StudentStats>("/api/v1/students/stats");
}

export async function fetchStudentById(studentId: string): Promise<Student> {
  return apiRequest<Student>(`/api/v1/students/${studentId}`);
}

export async function createStudent(payload: StudentCreateInput): Promise<Student> {
  return apiRequest<Student>("/api/v1/students", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export async function updateStudent(studentId: string, payload: StudentUpdateInput): Promise<Student> {
  return apiRequest<Student>(`/api/v1/students/${studentId}`, {
    method: "PUT",
    body: JSON.stringify(payload),
  });
}

export async function deactivateStudent(studentId: string): Promise<Student> {
  return apiRequest<Student>(`/api/v1/students/${studentId}`, {
    method: "DELETE",
  });
}
