import {
  Building2,
  CalendarDays,
  FileSpreadsheet,
  Grid3X3,
  History,
  Layers,
  LayoutDashboard,
  Settings,
  Shield,
  TableProperties,
  Users,
  type LucideIcon,
} from "lucide-react";

import type { UserRole } from "@/types/auth";

export interface NavItem {
  id: string;
  label: string;
  path: string;
  description: string;
  icon: LucideIcon;
  roles?: readonly UserRole[];
}

export const NAVIGATION_ITEMS: readonly NavItem[] = [
  {
    id: "dashboard",
    label: "Dashboard",
    path: "/",
    description: "Live institutional overview, schedules, utilization, and backend health checks.",
    icon: LayoutDashboard,
  },
  {
    id: "students",
    label: "Students",
    path: "/students",
    description: "Reusable student master registry, branches, and USN onboarding.",
    icon: Users,
    roles: ["SUPER_ADMIN", "EXAM_CONTROLLER", "ADMIN", "VIEWER"],
  },
  {
    id: "blocks-rooms",
    label: "Blocks & Rooms",
    path: "/blocks-rooms",
    description: "Campus examination blocks, halls, benches, and physical seat layouts.",
    icon: Building2,
    roles: ["SUPER_ADMIN", "EXAM_CONTROLLER", "ADMIN", "VIEWER"],
  },
  {
    id: "examinations",
    label: "Examinations",
    path: "/examinations",
    description: "Examination cycles, session schedules, subjects, eligibilities, and electives.",
    icon: CalendarDays,
    roles: ["SUPER_ADMIN", "EXAM_CONTROLLER", "ADMIN", "VIEWER"],
  },
  {
    id: "regular-seating",
    label: "Regular Seating",
    path: "/regular-seating",
    description: "Regular examination allocation workflow (Senior / Junior bench pairing).",
    icon: Grid3X3,
    roles: ["SUPER_ADMIN", "EXAM_CONTROLLER", "ADMIN"],
  },
  {
    id: "elective-seating",
    label: "Elective Seating",
    path: "/elective-seating",
    description: "Dedicated elective examination room-grouping allocation workflow.",
    icon: Layers,
    roles: ["SUPER_ADMIN", "EXAM_CONTROLLER", "ADMIN"],
  },
  {
    id: "arrangements",
    label: "Generated Arrangements",
    path: "/arrangements",
    description: "Review, inspect, and audit generated room-wise seating plans.",
    icon: TableProperties,
    roles: ["SUPER_ADMIN", "EXAM_CONTROLLER", "ADMIN", "INVIGILATOR", "VIEWER"],
  },
  {
    id: "reports",
    label: "Reports",
    path: "/reports",
    description: "Official Excel spreadsheets and ReportLab PDF seating notices.",
    icon: FileSpreadsheet,
    roles: ["SUPER_ADMIN", "EXAM_CONTROLLER", "ADMIN", "INVIGILATOR", "VIEWER"],
  },
  {
    id: "users",
    label: "User Management",
    path: "/users",
    description: "RBAC user accounts, role assignment, and invigilator hall scoping.",
    icon: Shield,
    roles: ["SUPER_ADMIN", "EXAM_CONTROLLER"],
  },
  {
    id: "audit-logs",
    label: "Audit Logs",
    path: "/audit-logs",
    description: "Immutable system audit log across logins, allocations, approvals, and reports.",
    icon: History,
    roles: ["SUPER_ADMIN", "EXAM_CONTROLLER"],
  },
  {
    id: "settings",
    label: "Settings",
    path: "/settings",
    description: "University rule governance (V-01..V-10) and policy change history.",
    icon: Settings,
    roles: ["SUPER_ADMIN", "EXAM_CONTROLLER"],
  },
] as const;
