import { AdminSection } from "../../../components/admin/admin-section";
import { ScheduleWorkflow } from "../../../components/admin/schedule/schedule-workflow";

export const metadata = { title: "Schedule" };

export default function SchedulePage() {
  return (
    <AdminSection path="/admin/schedule" title="Schedule">
      <ScheduleWorkflow />
    </AdminSection>
  );
}
