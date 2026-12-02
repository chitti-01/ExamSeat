import {
  Building2,
  CalendarDays,
  FileSpreadsheet,
  Grid3X3,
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
    description: "System overview, placeholder KPIs, and backend health checks.",
    icon: LayoutDashboard,
  },
  {
    id: "students",
    label: "Students",
    path: "/students",
    description: "Reusable student master registry and USN branch/admission mapping.",
    icon: Users,
  },
  {
    id: "blocks-rooms",
    label: "Blocks & Rooms",
    path: "/blocks-rooms",
    description: "Campus examination blocks, halls, and physical bench capacity profiles.",
    icon: Building2,
  },
  {
    id: "examinations",
    label: "Examinations",
    path: "/examinations",
    description: "Examination cycles, session schedules, and candidate registrations.",
    icon: CalendarDays,
  },
  {
    id: "regular-seating",
    label: "Regular Seating",
    path: "/regular-seating",
    description: "Regular examination allocation workflow (Senior / Junior bench pairing).",
    icon: Grid3X3,
  },
  {
    id: "elective-seating",
    label: "Elective Seating",
    path: "/elective-seating",
    description: "Dedicated elective examination room-grouping allocation workflow.",
    icon: Layers,
  },
  {
    id: "arrangements",
    label: "Generated Arrangements",
    path: "/arrangements",
    description: "Review, inspect, and audit generated room-wise seating plans.",
    icon: TableProperties,
  },
  {
    id: "reports",
    label: "Reports",
    path: "/reports",
    description: "Official Excel spreadsheets and ReportLab PDF seating notices.",
    icon: FileSpreadsheet,
  },
  {
    id: "users",
    label: "Users & Audit",
    path: "/users",
    description: "RBAC user accounts, room assignments, and system audit trail.",
    icon: Shield,
    roles: ["SUPER_ADMIN", "EXAM_CONTROLLER"],
  },
  {
    id: "settings",
    label: "Settings",
    path: "/settings",
    description: "University rules configuration, USN mappings, and environment preferences.",
    icon: Settings,
    roles: ["SUPER_ADMIN", "EXAM_CONTROLLER"],
  },
] as const;
