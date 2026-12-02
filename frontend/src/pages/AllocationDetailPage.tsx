import { useParams } from "react-router-dom";

import { AllocationDetailView } from "@/components/allocations/AllocationDetailView";

interface AllocationDetailPageProps {
  initialTab?: "overview" | "rooms" | "conflicts" | "audit";
}

export function AllocationDetailPage({ initialTab = "overview" }: AllocationDetailPageProps) {
  const { id } = useParams<{ id: string }>();

  if (!id) {
    return <p className="py-10 text-center text-sm text-rose-600">Allocation identifier is missing from URL.</p>;
  }

  return <AllocationDetailView allocationId={id} initialTab={initialTab} />;
}
