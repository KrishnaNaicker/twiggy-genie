import type { Metadata } from "next";

import { ChatPage } from "@/components/ChatPage";
import { RequireSession } from "@/components/RequireSession";

export const metadata: Metadata = { title: "Chat" };

export default function Chat() {
  return (
    <RequireSession>
      <ChatPage />
    </RequireSession>
  );
}
