import { AccountNavigation } from "../../components/navigation/account-navigation";
import { loadNotifications } from "./load";
import { NotificationList } from "../../components/notifications/notification-list";

export const metadata = { title: "Notifications" };

export default async function Notifications() {
  const first = await loadNotifications(0);
  return (
    <>
      <AccountNavigation current="/notifications" />
      <main className="mx-auto flex max-w-6xl flex-col gap-6 px-5 py-8 sm:py-12">
        <h1 className="text-4xl font-semibold tracking-tight">
          Notifications
        </h1>
        <div className="max-w-3xl">
          <NotificationList initial={first} />
        </div>
      </main>
    </>
  );
}
