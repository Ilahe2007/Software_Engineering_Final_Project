import { AccountNavigation } from "../../components/account-navigation";
import { loadNotifications } from "./load";
import { NotificationList } from "./notification-list";

export const metadata = { title: "Notifications" };

export default async function Notifications() {
  const first = await loadNotifications(0);
  return (
    <>
      <AccountNavigation current="/notifications" />
      <main className="mx-auto max-w-3xl px-5 py-8 sm:py-12">
        <h1 className="mb-6 text-4xl font-semibold tracking-tight">
          Notifications
        </h1>
        <NotificationList initial={first} />
      </main>
    </>
  );
}
