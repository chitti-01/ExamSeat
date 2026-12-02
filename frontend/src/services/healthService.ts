import { ApiError, apiRequest, getApiBaseUrl } from "@/services/apiClient";
import type { AppHealthResponse, DatabaseHealthResponse } from "@/types/health";

export async function fetchApiHealth(): Promise<AppHealthResponse> {
  return apiRequest<AppHealthResponse>("/api/v1/health");
}

export async function fetchDatabaseHealth(): Promise<DatabaseHealthResponse> {
  try {
    return await apiRequest<DatabaseHealthResponse>("/api/v1/health/database");
  } catch (error) {
    if (error instanceof ApiError && error.status === 503 && error.payload && typeof error.payload === "object") {
      return error.payload as DatabaseHealthResponse;
    }
    throw error;
  }
}

export { getApiBaseUrl };
