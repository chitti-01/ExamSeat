import { QueryClientProvider } from "@tanstack/react-query";
import { BrowserRouter, Route, Routes } from "react-router-dom";

import { ProtectedRoute } from "@/components/layout/ProtectedRoute";
import { AuthProvider } from "@/context/AuthContext";
import { DashboardLayout } from "@/layouts/DashboardLayout";
import { queryClient } from "@/lib/queryClient";
import { AllocationDetailPage } from "@/pages/AllocationDetailPage";
import { ArrangementsPage } from "@/pages/ArrangementsPage";
import { BlocksRoomsPage } from "@/pages/BlocksRoomsPage";
import { DashboardPage } from "@/pages/DashboardPage";
import { ElectiveSeatingPage } from "@/pages/ElectiveSeatingPage";
import { ExaminationsPage } from "@/pages/ExaminationsPage";
import { LoginPage } from "@/pages/LoginPage";
import { NewAllocationPage } from "@/pages/NewAllocationPage";
import { NotFoundPage } from "@/pages/NotFoundPage";
import { RegularSeatingPage } from "@/pages/RegularSeatingPage";
import { ReportsPage } from "@/pages/ReportsPage";
import { SettingsPage } from "@/pages/SettingsPage";
import { StudentsPage } from "@/pages/StudentsPage";
import { UsersAuditPage } from "@/pages/UsersAuditPage";

export function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <AuthProvider>
        <BrowserRouter>
          <Routes>
            <Route path="/login" element={<LoginPage />} />
            <Route
              element={
                <ProtectedRoute>
                  <DashboardLayout />
                </ProtectedRoute>
              }
            >
              <Route path="/" element={<DashboardPage />} />
              <Route path="/students" element={<StudentsPage />} />
              <Route path="/blocks-rooms" element={<BlocksRoomsPage />} />
              <Route path="/examinations" element={<ExaminationsPage />} />
              <Route path="/regular-seating" element={<RegularSeatingPage />} />
              <Route path="/elective-seating" element={<ElectiveSeatingPage />} />
              <Route path="/arrangements" element={<ArrangementsPage />} />
              <Route path="/allocations" element={<ArrangementsPage />} />
              <Route path="/allocations/new" element={<NewAllocationPage />} />
              <Route path="/allocations/:id" element={<AllocationDetailPage initialTab="overview" />} />
              <Route path="/allocations/:id/rooms" element={<AllocationDetailPage initialTab="rooms" />} />
              <Route path="/allocations/:id/conflicts" element={<AllocationDetailPage initialTab="conflicts" />} />
              <Route path="/reports" element={<ReportsPage />} />
              <Route
                path="/users"
                element={
                  <ProtectedRoute allowedRoles={["SUPER_ADMIN", "EXAM_CONTROLLER"]}>
                    <UsersAuditPage mode="users" />
                  </ProtectedRoute>
                }
              />
              <Route
                path="/audit-logs"
                element={
                  <ProtectedRoute allowedRoles={["SUPER_ADMIN", "EXAM_CONTROLLER"]}>
                    <UsersAuditPage mode="audit" />
                  </ProtectedRoute>
                }
              />
              <Route
                path="/settings"
                element={
                  <ProtectedRoute allowedRoles={["SUPER_ADMIN", "EXAM_CONTROLLER"]}>
                    <SettingsPage />
                  </ProtectedRoute>
                }
              />
              <Route path="*" element={<NotFoundPage />} />
            </Route>
          </Routes>
        </BrowserRouter>
      </AuthProvider>
    </QueryClientProvider>
  );
}

export default App;
