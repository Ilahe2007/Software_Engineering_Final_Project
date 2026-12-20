import { AdminSection } from "../../../components/admin/admin-section";
import { ImportPanel } from "../../../components/admin/import/import-panel";

export const metadata = { title: "Academic import" };

export default function AcademicImport() {
  return (
    <AdminSection path="/admin/import" title="Academic import">
      <ImportPanel />
    </AdminSection>
  );
}
