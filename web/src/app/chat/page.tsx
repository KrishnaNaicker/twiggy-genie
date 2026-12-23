import type { Metadata } from "next";

import { Header } from "@/components/Header";
import { RequireSession } from "@/components/RequireSession";

export const metadata: Metadata = { title: "Chat" };

export default function ChatPage() {
  return (
    <RequireSession>
      <Header />
    </RequireSession>
  );
}
