import { apiDownloadBlob, apiRequest } from "@/services/apiClient";
import type { PaginatedResponse } from "@/types/branch";
import type { GeneratedReport, ReportFormat, ReportGenerateInput, ReportType } from "@/types/report";

export async function generateReport(payload: ReportGenerateInput): Promise<GeneratedReport> {
  return apiRequest<GeneratedReport>("/api/v1/reports/generate", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export async function fetchReports(params: {
  allocation_id?: string;
  examination_id?: string;
  report_type?: ReportType;
  file_format?: ReportFormat;
  page?: number;
  page_size?: number;
} = {}): Promise<PaginatedResponse<GeneratedReport>> {
  const sp = new URLSearchParams();
  if (params.allocation_id) sp.set("allocation_id", params.allocation_id);
  if (params.examination_id) sp.set("examination_id", params.examination_id);
  if (params.report_type) sp.set("report_type", params.report_type);
  if (params.file_format) sp.set("file_format", params.file_format);
  if (params.page !== undefined) sp.set("page", String(params.page));
  sp.set("page_size", String(params.page_size ?? 30));
  const qs = sp.toString();
  return apiRequest<PaginatedResponse<GeneratedReport>>(`/api/v1/reports${qs ? `?${qs}` : ""}`);
}

export async function downloadReportFile(reportId: string): Promise<{ blob: Blob; filename: string }> {
  return apiDownloadBlob(`/api/v1/reports/${reportId}/download`);
}
