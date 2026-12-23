import type { Metadata } from "next";

import { OrdersPage } from "@/components/OrdersPage";
import { RequireSession } from "@/components/RequireSession";

export const metadata: Metadata = { title: "Orders" };

export default function Orders() {
  return (
    <RequireSession>
      <OrdersPage />
    </RequireSession>
  );
}
