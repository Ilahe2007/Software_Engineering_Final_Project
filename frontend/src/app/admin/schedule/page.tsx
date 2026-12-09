import { AdminSection } from "../admin-section";
import { ScheduleWorkflow } from "./schedule-workflow";

export const metadata = { title: "Schedule" };

export default function SchedulePage() {
  return (
    <AdminSection path="/admin/schedule" title="Schedule">
      <ScheduleWorkflow />
    </AdminSection>
  );
}
