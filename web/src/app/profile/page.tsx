import type { Metadata } from "next";

import { ProfilePage } from "@/components/ProfilePage";
import { RequireSession } from "@/components/RequireSession";

export const metadata: Metadata = { title: "Profile" };

export default function Profile() {
  return (
    <RequireSession>
      <ProfilePage />
    </RequireSession>
  );
}
