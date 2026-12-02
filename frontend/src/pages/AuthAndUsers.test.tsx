import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { AuthProvider } from "@/context/AuthContext";
import { LoginPage } from "@/pages/LoginPage";
import { UsersAuditPage } from "@/pages/UsersAuditPage";
import * as authService from "@/services/authService";
import { ApiError } from "@/services/apiClient";
import * as roomService from "@/services/roomService";
import type { AuthUser, SystemAuditLogEntry } from "@/types/auth";

const MOCK_USER: AuthUser = {
  id: "user-1",
  username: "coe_admin",
  email: "coe@examseat.test",
  full_name: "Controller Admin",
  role: "SUPER_ADMIN",
  is_active: true,
  assigned_room_ids: [],
  last_login_at: null,
  deactivated_at: null,
  created_at: "2026-12-02T00:00:00Z",
  updated_at: "2026-12-02T00:00:00Z",
};

const MOCK_AUDIT: SystemAuditLogEntry = {
  id: "aud-1",
  actor_user_id: "user-1",
  actor_username: "coe_admin",
  actor_role: "SUPER_ADMIN",
  action: "ALLOCATION_PUBLISHED",
  entity_type: "seating_allocation",
  entity_id: "alloc-1",
  old_value: { status: "APPROVED" },
  new_value: { status: "PUBLISHED" },
  reason: "Released for notice boards",
  ip_address: "127.0.0.1",
  created_at: "2026-12-02T10:00:00Z",
};

describe("LoginPage & UsersAuditPage", () => {
  beforeEach(() => {
    vi.restoreAllMocks();
    localStorage.clear();
  });

  it("supports initial SUPER_ADMIN bootstrap when no users exist", async () => {
    vi.spyOn(authService, "fetchBootstrapStatus").mockResolvedValue({
      needs_bootstrap: true,
      user_count: 0,
    });
    const bootSpy = vi.spyOn(authService, "bootstrapSuperAdmin").mockResolvedValue({
      access_token: "jwt-token",
      token_type: "bearer",
      expires_in_seconds: 28800,
      user: MOCK_USER,
    });

    const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
    render(
      <QueryClientProvider client={qc}>
        <AuthProvider>
          <MemoryRouter>
            <LoginPage />
          </MemoryRouter>
        </AuthProvider>
      </QueryClientProvider>,
    );

    await waitFor(() => {
      expect(screen.getByText("Initial Super Admin Setup")).toBeInTheDocument();
    });

    fireEvent.change(screen.getByLabelText("Username"), { target: { value: "coe_admin" } });
    fireEvent.change(screen.getByLabelText("Full Name"), { target: { value: "Controller Admin" } });
    fireEvent.change(screen.getByLabelText("Official Email"), { target: { value: "coe@examseat.test" } });
    fireEvent.change(screen.getByLabelText("Password"), { target: { value: "StrongPassword123!" } });

    fireEvent.click(screen.getByRole("button", { name: /Create Super Admin & Enter/i }));

    await waitFor(() => {
      expect(bootSpy).toHaveBeenCalledWith(
        expect.objectContaining({
          username: "coe_admin",
          email: "coe@examseat.test",
        }),
      );
    });
  });

  it("displays field-specific backend 422 validation errors in LoginPage", async () => {
    vi.spyOn(authService, "fetchBootstrapStatus").mockResolvedValue({
      needs_bootstrap: true,
      user_count: 0,
    });
    vi.spyOn(authService, "bootstrapSuperAdmin").mockRejectedValue(
      new ApiError(
        "Password must be at least 8 characters and include at least one letter and one number.",
        422,
        null,
        {
          password: "Password must be at least 8 characters and include at least one letter and one number.",
        },
      ),
    );

    const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
    render(
      <QueryClientProvider client={qc}>
        <AuthProvider>
          <MemoryRouter>
            <LoginPage />
          </MemoryRouter>
        </AuthProvider>
      </QueryClientProvider>,
    );

    await waitFor(() => {
      expect(screen.getByText("Initial Super Admin Setup")).toBeInTheDocument();
    });

    fireEvent.change(screen.getByLabelText("Username"), { target: { value: "coe_admin" } });
    fireEvent.change(screen.getByLabelText("Full Name"), { target: { value: "Controller Admin" } });
    fireEvent.change(screen.getByLabelText("Official Email"), { target: { value: "coe@examseat.test" } });
    fireEvent.change(screen.getByLabelText("Password"), { target: { value: "onlyletters" } });
    fireEvent.click(screen.getByRole("button", { name: /Create Super Admin & Enter/i }));

    await waitFor(() => {
      expect(
        screen.getAllByText(/Password must be at least 8 characters and include at least one letter and one number\./i)
          .length,
      ).toBeGreaterThanOrEqual(2);
    });
  });

  it("renders Users & System Audit Trail and supports creating users", async () => {
    vi.spyOn(authService, "fetchUsers").mockResolvedValue([MOCK_USER]);
    vi.spyOn(authService, "fetchSystemAuditLogs").mockResolvedValue({
      items: [MOCK_AUDIT],
      total: 1,
      page: 1,
      page_size: 40,
      total_pages: 1,
    });
    vi.spyOn(roomService, "fetchRooms").mockResolvedValue({
      items: [],
      total: 0,
      page: 1,
      page_size: 100,
      total_pages: 1,
    });
    const createSpy = vi.spyOn(authService, "createUser").mockResolvedValue({
      ...MOCK_USER,
      id: "user-2",
      username: "invig_1",
      role: "INVIGILATOR",
    });

    const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
    render(
      <QueryClientProvider client={qc}>
        <MemoryRouter>
          <UsersAuditPage />
        </MemoryRouter>
      </QueryClientProvider>,
    );

    await waitFor(() => {
      expect(screen.getByText("ALLOCATION_PUBLISHED")).toBeInTheDocument();
    });
    expect(screen.getAllByText(/coe_admin/i).length).toBeGreaterThan(0);

    fireEvent.change(screen.getByLabelText("Username"), { target: { value: "invig_1" } });
    fireEvent.change(screen.getByLabelText("Full Name"), { target: { value: "Invigilator One" } });
    fireEvent.change(screen.getByLabelText("Email"), { target: { value: "invig@examseat.test" } });
    fireEvent.change(screen.getByLabelText("Initial Password"), { target: { value: "PassWord1234" } });
    fireEvent.click(screen.getByRole("button", { name: /Create User/i }));

    await waitFor(() => {
      expect(createSpy).toHaveBeenCalledWith(
        expect.objectContaining({
          username: "invig_1",
          email: "invig@examseat.test",
        }),
      );
    });
  });
});
