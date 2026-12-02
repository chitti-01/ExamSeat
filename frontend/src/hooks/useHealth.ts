import { useQuery, type UseQueryResult } from "@tanstack/react-query";

import { fetchApiHealth, fetchDatabaseHealth } from "@/services/healthService";
import type { AppHealthResponse, DatabaseHealthResponse } from "@/types/health";

export function useApiHealth(): UseQueryResult<AppHealthResponse, Error> {
  return useQuery({
    queryKey: ["health", "api"],
    queryFn: fetchApiHealth,
  });
}

export function useDatabaseHealth(): UseQueryResult<DatabaseHealthResponse, Error> {
  return useQuery({
    queryKey: ["health", "database"],
    queryFn: fetchDatabaseHealth,
  });
}
