import { AdminSection } from "../admin-section";
import { ImportPanel } from "./import-panel";

export const metadata = { title: "Academic import" };

export default function AcademicImport() {
  return (
    <AdminSection path="/admin/import" title="Academic import">
      <ImportPanel />
    </AdminSection>
  );
}
