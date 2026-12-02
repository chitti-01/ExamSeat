import { Link } from "react-router-dom";

import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";

export function NotFoundPage() {
  return (
    <Card className="mx-auto max-w-lg">
      <CardHeader>
        <CardTitle>Page Not Found</CardTitle>
        <CardDescription>The requested administration view does not exist in ExamSeat.</CardDescription>
      </CardHeader>
      <CardContent>
        <Button asChild>
          <Link to="/">Return to Dashboard</Link>
        </Button>
      </CardContent>
    </Card>
  );
}
