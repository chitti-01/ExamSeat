import { AllocationWizard } from "@/components/allocations/AllocationWizard";

export function RegularSeatingPage() {
  return (
    <AllocationWizard
      defaultAllocationType="regular"
      title="Regular Seating Allocation"
      description="Generate and preview deterministic regular-subject seating across physical active seats with explicit unresolved rule governance."
    />
  );
}
