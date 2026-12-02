import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import {
  createStudent,
  deactivateStudent,
  fetchStudentStats,
  fetchStudents,
  updateStudent,
} from "@/services/studentService";
import type { StudentCreateInput, StudentQueryParams, StudentUpdateInput } from "@/types/student";

export function useStudents(params: StudentQueryParams) {
  return useQuery({
    queryKey: ["students", "list", params],
    queryFn: () => fetchStudents(params),
  });
}

export function useStudentStats() {
  return useQuery({
    queryKey: ["students", "stats"],
    queryFn: fetchStudentStats,
  });
}

export function useCreateStudent() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (payload: StudentCreateInput) => createStudent(payload),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ["students"] });
    },
  });
}

export function useUpdateStudent() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({ studentId, payload }: { studentId: string; payload: StudentUpdateInput }) =>
      updateStudent(studentId, payload),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ["students"] });
    },
  });
}

export function useDeactivateStudent() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (studentId: string) => deactivateStudent(studentId),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ["students"] });
    },
  });
}
