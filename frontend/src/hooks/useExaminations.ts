import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import {
  archiveExamination,
  commitEligibilityImport,
  createElectiveGroup,
  createEligibility,
  createExamSession,
  createExamination,
  createSubject,
  deactivateExamSession,
  deactivateSubject,
  fetchElectiveGroups,
  fetchEligibilities,
  fetchEligibilityWorksheets,
  fetchExamSessions,
  fetchExamSubjectMappings,
  fetchExaminationImports,
  fetchExaminationStats,
  fetchExaminations,
  fetchSubjects,
  mapSubjectToExamination,
  previewEligibilityImport,
  removeEligibility,
  removeExamSubjectMapping,
  updateExamSession,
  updateExamination,
  updateSubject,
  uploadEligibilityWorkbook,
} from "@/services/examinationService";
import type {
  ElectiveGroupCreateInput,
  EligibilityColumnMapping,
  EligibilityImportPolicy,
  EligibilityQueryParams,
  ExaminationCreateInput,
  ExaminationQueryParams,
  ExaminationSessionCreateInput,
  ExaminationSessionUpdateInput,
  ExaminationSubjectCreateInput,
  ExaminationUpdateInput,
  StudentEligibilityCreateInput,
  SubjectCreateInput,
  SubjectQueryParams,
  SubjectUpdateInput,
} from "@/types/examination";

export function useExaminations(params: ExaminationQueryParams = {}) {
  return useQuery({
    queryKey: ["examinations", "list", params],
    queryFn: () => fetchExaminations(params),
  });
}

export function useExaminationStats() {
  return useQuery({
    queryKey: ["examinations", "stats"],
    queryFn: fetchExaminationStats,
  });
}

export function useCreateExamination() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (payload: ExaminationCreateInput) => createExamination(payload),
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: ["examinations"] });
    },
  });
}

export function useUpdateExamination() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ examId, payload }: { examId: string; payload: ExaminationUpdateInput }) =>
      updateExamination(examId, payload),
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: ["examinations"] });
    },
  });
}

export function useArchiveExamination() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (examId: string) => archiveExamination(examId),
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: ["examinations"] });
    },
  });
}

export function useExamSessions(examId: string | null) {
  return useQuery({
    queryKey: ["examinations", "sessions", examId],
    queryFn: () => fetchExamSessions(examId!),
    enabled: examId !== null,
  });
}

export function useCreateExamSession() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ examId, payload }: { examId: string; payload: ExaminationSessionCreateInput }) =>
      createExamSession(examId, payload),
    onSuccess: (_data, vars) => {
      void qc.invalidateQueries({ queryKey: ["examinations", "sessions", vars.examId] });
      void qc.invalidateQueries({ queryKey: ["examinations"] });
    },
  });
}

export function useUpdateExamSession() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ sessionId, payload }: { sessionId: string; payload: ExaminationSessionUpdateInput }) =>
      updateExamSession(sessionId, payload),
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: ["examinations"] });
    },
  });
}

export function useDeactivateExamSession() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (sessionId: string) => deactivateExamSession(sessionId),
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: ["examinations"] });
    },
  });
}

export function useSubjects(params: SubjectQueryParams = {}) {
  return useQuery({
    queryKey: ["subjects", "list", params],
    queryFn: () => fetchSubjects(params),
  });
}

export function useCreateSubject() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (payload: SubjectCreateInput) => createSubject(payload),
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: ["subjects"] });
      void qc.invalidateQueries({ queryKey: ["examinations", "stats"] });
    },
  });
}

export function useUpdateSubject() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ subjectId, payload }: { subjectId: string; payload: SubjectUpdateInput }) =>
      updateSubject(subjectId, payload),
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: ["subjects"] });
      void qc.invalidateQueries({ queryKey: ["examinations"] });
    },
  });
}

export function useDeactivateSubject() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (subjectId: string) => deactivateSubject(subjectId),
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: ["subjects"] });
    },
  });
}

export function useExamSubjectMappings(examId: string | null) {
  return useQuery({
    queryKey: ["examinations", "mappings", examId],
    queryFn: () => fetchExamSubjectMappings(examId!),
    enabled: examId !== null,
  });
}

export function useMapSubjectToExamination() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ examId, payload }: { examId: string; payload: ExaminationSubjectCreateInput }) =>
      mapSubjectToExamination(examId, payload),
    onSuccess: (_d, vars) => {
      void qc.invalidateQueries({ queryKey: ["examinations", "mappings", vars.examId] });
      void qc.invalidateQueries({ queryKey: ["examinations"] });
    },
  });
}

export function useRemoveExamSubjectMapping() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (mappingId: string) => removeExamSubjectMapping(mappingId),
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: ["examinations"] });
    },
  });
}

export function useEligibilities(params: EligibilityQueryParams = {}, enabled = true) {
  return useQuery({
    queryKey: ["eligibilities", params],
    queryFn: () => fetchEligibilities(params),
    enabled,
  });
}

export function useCreateEligibility() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (payload: StudentEligibilityCreateInput) => createEligibility(payload),
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: ["eligibilities"] });
      void qc.invalidateQueries({ queryKey: ["examinations"] });
      void qc.invalidateQueries({ queryKey: ["elective-groups"] });
    },
  });
}

export function useRemoveEligibility() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (eligibilityId: string) => removeEligibility(eligibilityId),
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: ["eligibilities"] });
      void qc.invalidateQueries({ queryKey: ["examinations"] });
      void qc.invalidateQueries({ queryKey: ["elective-groups"] });
    },
  });
}

export function useElectiveGroups(examinationId?: string) {
  return useQuery({
    queryKey: ["elective-groups", examinationId ?? "all"],
    queryFn: () => fetchElectiveGroups(examinationId),
  });
}

export function useCreateElectiveGroup() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (payload: ElectiveGroupCreateInput) => createElectiveGroup(payload),
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: ["elective-groups"] });
    },
  });
}

export function useExaminationImports(examinationId?: string) {
  return useQuery({
    queryKey: ["examination-imports", examinationId ?? "all"],
    queryFn: () => fetchExaminationImports(examinationId),
  });
}

export function useUploadEligibilityWorkbook() {
  return useMutation({
    mutationFn: uploadEligibilityWorkbook,
  });
}

export function useInspectEligibilityWorksheet() {
  return useMutation({
    mutationFn: ({ importId, worksheet }: { importId: string; worksheet: string }) =>
      fetchEligibilityWorksheets(importId, worksheet),
  });
}

export function usePreviewEligibilityImport() {
  return useMutation({
    mutationFn: ({
      importId,
      worksheetName,
      columnMapping,
    }: {
      importId: string;
      worksheetName: string;
      columnMapping: EligibilityColumnMapping;
    }) =>
      previewEligibilityImport(importId, {
        worksheet_name: worksheetName,
        column_mapping: columnMapping,
      }),
  });
}

export function useCommitEligibilityImport() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ importId, policy }: { importId: string; policy: EligibilityImportPolicy }) =>
      commitEligibilityImport(importId, policy),
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: ["eligibilities"] });
      void qc.invalidateQueries({ queryKey: ["examination-imports"] });
      void qc.invalidateQueries({ queryKey: ["examinations"] });
      void qc.invalidateQueries({ queryKey: ["elective-groups"] });
    },
  });
}
