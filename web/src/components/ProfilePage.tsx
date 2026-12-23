"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useState } from "react";

import { request } from "@/lib/api";
import { readDetails, toRequest, type FoodDetails } from "@/lib/food";
import { endSession, useSessionState } from "@/lib/session";
import type { Profile } from "@/lib/types";
import { useLoad } from "@/lib/useLoad";
import { useSubmit } from "@/lib/useSubmit";
import buttons from "./Button.module.css";
import { FoodFields } from "./FoodFields";
import { CHECKED_AGAINST, FormPage } from "./FormPage";
import styles from "./FormPage.module.css";
import { Header } from "./Header";
import { Notice } from "./Notice";
import { SubmitRow } from "./SubmitRow";
import { Waiting } from "./Waiting";

export function ProfilePage() {
  const { data, failure, retry } = useLoad<Profile>("/api/me");
  return (
    <FormPage
      title="Profile"
      beside={CHECKED_AGAINST}
      header={<Header here="profile" />}
      intro={<Account profile={data} />}
    >
      {data ? (
        <ProfileForm profile={data} />
      ) : (
        <div className={styles.form}>
          {failure ? (
            <Notice onAction={retry}>{failure.message}</Notice>
          ) : (
            <Waiting>Getting your profile</Waiting>
          )}
        </div>
      )}
    </FormPage>
  );
}

function Account({ profile }: { profile?: Profile }) {
  const router = useRouter();
  const demo = useSessionState() === "demo";

  function leave() {
    // The demo account stays for the next visit. A real login is ended on the server too.
    if (!demo) request("/api/auth/logout", { method: "POST" }).catch(() => {});
    endSession();
    router.push("/");
  }

  return (
    <p>
      {demo
        ? "This is a demo account, kept in this browser. "
        : profile?.email && `Logged in as ${profile.email}. `}
      <button type="button" className={buttons.plain} onClick={leave}>
        {demo ? "Leave the demo" : "Log out"}
      </button>
    </p>
  );
}

function ProfileForm({ profile }: { profile: Profile }) {
  const [saved, setSaved] = useState(() => readDetails(profile));
  const [details, setDetails] = useState(saved);
  const [justSaved, setJustSaved] = useState(false);
  const { submit, ...progress } = useSubmit(async () => {
    const body = toRequest(details);
    const answer = readDetails(await request<Profile>("/api/me", { method: "PATCH", body }));
    setSaved(answer);
    setDetails(answer);
    setJustSaved(true);
  });
  const moving = details.city !== saved.city;

  function change(changes: Partial<FoodDetails>) {
    setJustSaved(false);
    // An address belongs to its city, so a new city needs a new one.
    if (changes.city && changes.city !== details.city) {
      changes = { ...changes, address: changes.city === saved.city ? saved.address : "" };
    }
    setDetails({ ...details, ...changes });
  }

  return (
    <form className={styles.form} onSubmit={submit}>
      <FoodFields
        details={details}
        problems={progress.failure?.fields ?? {}}
        onChange={change}
        addressHint={moving ? `Add your address in ${details.city}.` : undefined}
      />
      <SubmitRow label="Save changes" busyLabel="Saving" {...progress} />
      <p role="status">
        {justSaved && (
          <>
            Saved. If a ticket is waiting, Genie will check it again.{" "}
            <Link href="/chat">Back to the chat</Link>
          </>
        )}
      </p>
    </form>
  );
}
