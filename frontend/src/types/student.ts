import type { Branch, PaginatedResponse } from "@/types/branch";

export interface Student {
  id: string;
  usn: string;
  first_name: string;
  middle_name: string | null;
  last_name: string;
  full_name: string;
  branch_id: string;
  branch: Pick<Branch, "id" | "code" | "name" | "display_name" | "is_active">;
  admission_year: number;
  current_academic_year: number | null;
  semester: number | null;
  section: string | null;
  email: string | null;
  phone: string | null;
  is_active: boolean;
  deactivated_at: string | null;
  created_at: string;
  updated_at: string;
  usn_warnings: string[];
}

export interface StudentStats {
  total_students: number;
  active_students: number;
  inactive_students: number;
  active_branches: number;
  admission_years: number[];
}

export type StudentListResponse = PaginatedResponse<Student>;

export interface StudentQueryParams {
  search?: string;
  usn?: string;
  name?: string;
  branch_id?: string;
  branch_code?: string;
  admission_year?: number;
  semester?: number;
  is_active?: boolean;
  page?: number;
  page_size?: number;
  sort_by?: "usn" | "full_name" | "admission_year" | "semester" | "created_at" | "updated_at";
  sort_order?: "asc" | "desc";
}

export interface StudentCreateInput {
  usn: string;
  first_name: string;
  middle_name?: string | null;
  last_name: string;
  full_name?: string | null;
  branch_id: string;
  admission_year: number;
  current_academic_year?: number | null;
  semester?: number | null;
  section?: string | null;
  email?: string | null;
  phone?: string | null;
  is_active?: boolean;
}

export interface StudentUpdateInput {
  usn?: string;
  first_name?: string;
  middle_name?: string | null;
  last_name?: string;
  full_name?: string | null;
  branch_id?: string;
  admission_year?: number;
  current_academic_year?: number | null;
  semester?: number | null;
  section?: string | null;
  email?: string | null;
  phone?: string | null;
  is_active?: boolean;
}
