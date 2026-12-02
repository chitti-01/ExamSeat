import { AllocationWizard } from "@/components/allocations/AllocationWizard";

export function ElectiveSeatingPage() {
  return (
    <AllocationWizard
      defaultAllocationType="elective"
      title="Elective Seating Allocation"
      description="Allocate elective cohorts respecting group room preferences and conflict/overflow rules (V-05, V-06)."
    />
  );
}
