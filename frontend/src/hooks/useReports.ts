import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import { downloadReportFile, fetchReports, generateReport } from "@/services/reportService";
import type { ReportFormat, ReportGenerateInput, ReportType } from "@/types/report";

export function useReports(
  params: {
    allocation_id?: string;
    examination_id?: string;
    report_type?: ReportType;
    file_format?: ReportFormat;
    page?: number;
    page_size?: number;
  } = {},
) {
  return useQuery({
    queryKey: ["reports", params],
    queryFn: () => fetchReports(params),
  });
}

export function useGenerateReport() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (payload: ReportGenerateInput) => generateReport(payload),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ["reports"] });
    },
  });
}

export async function downloadAndSaveReport(reportId: string): Promise<string> {
  const { blob, filename } = await downloadReportFile(reportId);
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = filename;
  document.body.appendChild(link);
  link.click();
  link.remove();
  URL.revokeObjectURL(url);
  return filename;
}
