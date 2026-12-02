import { apiDownloadBlob, apiRequest } from "@/services/apiClient";
import type {
  ColumnMapping,
  ImportCommitResponse,
  ImportPolicy,
  ImportPreviewResponse,
  ImportUploadResponse,
  RowOverride,
  WorksheetsResponse,
} from "@/types/studentImport";

export async function uploadStudentWorkbook(file: File): Promise<ImportUploadResponse> {
  const formData = new FormData();
  formData.append("file", file);
  return apiRequest<ImportUploadResponse>("/api/v1/student-imports/upload", {
    method: "POST",
    body: formData,
  });
}

export async function fetchImportWorksheets(importId: string, worksheet?: string): Promise<WorksheetsResponse> {
  const qs = worksheet ? `?worksheet=${encodeURIComponent(worksheet)}` : "";
  return apiRequest<WorksheetsResponse>(`/api/v1/student-imports/${importId}/worksheets${qs}`);
}

export async function previewStudentImport(
  importId: string,
  payload: { worksheet_name: string; column_mapping: ColumnMapping; row_overrides?: RowOverride[] },
): Promise<ImportPreviewResponse> {
  return apiRequest<ImportPreviewResponse>(`/api/v1/student-imports/${importId}/preview`, {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export async function commitStudentImport(
  importId: string,
  payload: { policy: ImportPolicy; row_overrides?: RowOverride[] },
): Promise<ImportCommitResponse> {
  return apiRequest<ImportCommitResponse>(`/api/v1/student-imports/${importId}/commit`, {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export async function downloadImportErrorsExcel(importId: string): Promise<{ blob: Blob; filename: string }> {
  return apiDownloadBlob(`/api/v1/student-imports/${importId}/errors?format=xlsx`);
}
