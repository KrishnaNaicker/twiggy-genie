import type { Metadata } from "next";
import Link from "next/link";

import { FormPage } from "@/components/FormPage";

export const metadata: Metadata = { title: "Not found" };

export default function NotFound() {
  return (
    <FormPage title="This page isn’t here" intro={<Link href="/">Back to the start</Link>}>
      {null}
    </FormPage>
  );
}
