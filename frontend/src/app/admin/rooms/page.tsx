import { PageError } from "../../../components/shared/feedback";
import { roomRequest, type Query } from "../../../lib/rooms";
import { AdminSection } from "../../../components/admin/admin-section";
import { isCategory, type Category } from "../../../components/admin/rooms/catalog";
import { CatalogView } from "../../../components/admin/rooms/catalog-view";

export const metadata = { title: "Room catalog" };

async function CatalogData({ category }: { category: Category }) {
  const data = await Promise.all(
    ["rooms", "room-types", "equipment"].map(async (path) => {
      const response = await roomRequest(path);
      if (!response.ok) throw new Error("Could not load " + path);
      return response.json();
    }),
  ).catch(() => null);
  if (!data) {
    return (
      <PageError message="Could not load the room catalog. Reload to try again." />
    );
  }
  const [result, types, equipment] = data;
  return (
    <CatalogView
      category={category}
      catalog={{ rooms: result.rooms, "room-types": types, equipment }}
    />
  );
}

export default async function RoomCatalog({
  searchParams,
}: {
  searchParams: Promise<Query>;
}) {
  const { tab } = await searchParams;
  return (
    <AdminSection path="/admin/rooms" title="Room catalog">
      <CatalogData category={isCategory(tab) ? tab : "rooms"} />
    </AdminSection>
  );
}
