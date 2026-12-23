"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useState } from "react";

import { request } from "@/lib/api";
import { loginExpired, startSession } from "@/lib/session";
import { useSubmit } from "@/lib/useSubmit";
import { TextField } from "./Fields";
import { FormPage } from "./FormPage";
import styles from "./FormPage.module.css";
import { SubmitRow } from "./SubmitRow";

export function LoginForm() {
  const router = useRouter();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const { submit, ...progress } = useSubmit(async () => {
    const body = { email: email.trim(), password };
    const { token } = await request<{ token: string }>("/api/auth/login", { method: "POST", body });
    startSession({ token, demo: false });
    router.push("/chat");
  });
  const problems = progress.failure?.fields ?? {};

  return (
    <FormPage
      title="Log in"
      intro={
        <p>
          {loginExpired() && "Your login ran out, so please log in again. "}
          New here? <Link href="/signup">Sign up</Link>
        </p>
      }
    >
      <form className={styles.form} onSubmit={submit}>
        <TextField
          id="email"
          label="Email"
          type="email"
          autoComplete="email"
          required
          value={email}
          onChange={(event) => setEmail(event.target.value)}
          problem={problems.email}
        />
        <TextField
          id="password"
          label="Password"
          type="password"
          autoComplete="current-password"
          required
          maxLength={128}
          value={password}
          onChange={(event) => setPassword(event.target.value)}
          problem={problems.password}
        />
        <SubmitRow label="Log in" busyLabel="Logging in" {...progress} />
      </form>
    </FormPage>
  );
}
