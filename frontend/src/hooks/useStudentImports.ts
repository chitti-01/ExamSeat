import { useMutation, useQueryClient } from "@tanstack/react-query";

import {
  commitStudentImport,
  fetchImportWorksheets,
  previewStudentImport,
  uploadStudentWorkbook,
} from "@/services/studentImportService";
import type { ColumnMapping, ImportPolicy, RowOverride } from "@/types/studentImport";

export function useUploadStudentWorkbook() {
  return useMutation({
    mutationFn: (file: File) => uploadStudentWorkbook(file),
  });
}

export function useInspectWorksheet() {
  return useMutation({
    mutationFn: ({ importId, worksheet }: { importId: string; worksheet: string }) =>
      fetchImportWorksheets(importId, worksheet),
  });
}

export function usePreviewStudentImport() {
  return useMutation({
    mutationFn: ({
      importId,
      worksheetName,
      columnMapping,
      rowOverrides,
    }: {
      importId: string;
      worksheetName: string;
      columnMapping: ColumnMapping;
      rowOverrides?: RowOverride[];
    }) =>
      previewStudentImport(importId, {
        worksheet_name: worksheetName,
        column_mapping: columnMapping,
        row_overrides: rowOverrides,
      }),
  });
}

export function useCommitStudentImport() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({
      importId,
      policy,
      rowOverrides,
    }: {
      importId: string;
      policy: ImportPolicy;
      rowOverrides?: RowOverride[];
    }) => commitStudentImport(importId, { policy, row_overrides: rowOverrides }),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ["students"] });
    },
  });
}
