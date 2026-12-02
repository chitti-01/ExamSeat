export interface AppHealthResponse {
  status: "ok";
  service: string;
  version: string;
  environment: string;
  api_version: string | null;
  timestamp: string;
}

export interface DatabaseHealthResponse {
  status: "ok" | "unhealthy";
  database: "connected" | "disconnected";
  latency_ms: number | null;
  server_version: string | null;
  detail: string | null;
  timestamp: string;
}
