"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useState } from "react";

import { Failure, request } from "@/lib/api";
import { NO_DETAILS, toRequest } from "@/lib/food";
import { startSession } from "@/lib/session";
import { useSubmit } from "@/lib/useSubmit";
import { TextField } from "./Fields";
import { FoodFields } from "./FoodFields";
import { CHECKED_AGAINST, FormPage } from "./FormPage";
import styles from "./FormPage.module.css";
import { SubmitRow } from "./SubmitRow";

export function SignupForm() {
  const router = useRouter();
  const [account, setAccount] = useState({ name: "", email: "", password: "" });
  const [details, setDetails] = useState(NO_DETAILS);
  const { submit, ...progress } = useSubmit(async () => {
    const { token } = await signUp({
      ...toRequest(details),
      name: account.name.trim(),
      email: account.email.trim(),
      password: account.password,
    });
    startSession({ token, demo: false });
    router.push("/chat");
  });
  const problems = progress.failure?.fields ?? {};

  function accountField(name: keyof typeof account) {
    return {
      id: name,
      required: true,
      value: account[name],
      onChange: (event: { target: { value: string } }) =>
        setAccount({ ...account, [name]: event.target.value }),
      problem: problems[name],
    };
  }

  return (
    <FormPage
      title="Sign up"
      beside={CHECKED_AGAINST}
      intro={
        <p>
          Already have an account? <Link href="/login">Log in</Link>
        </p>
      }
    >
      <form className={styles.form} onSubmit={submit}>
        <TextField label="Name" autoComplete="name" maxLength={200} {...accountField("name")} />
        <TextField label="Email" type="email" autoComplete="email" {...accountField("email")} />
        <TextField
          label="Password"
          type="password"
          autoComplete="new-password"
          minLength={8}
          maxLength={128}
          hint="At least 8 characters."
          {...accountField("password")}
        />
        <h2>Your food</h2>
        <FoodFields
          details={details}
          problems={problems}
          onChange={(changes) => setDetails({ ...details, ...changes })}
        />
        <SubmitRow label="Sign up" busyLabel="Signing you up" {...progress} />
      </form>
    </FormPage>
  );
}

async function signUp(body: unknown): Promise<{ token: string }> {
  try {
    return await request("/api/auth/signup", { method: "POST", body });
  } catch (error) {
    if (error instanceof Failure && error.code === "EMAIL_TAKEN") {
      throw new Failure(error.code, error.message, error.status, {
        email: "This email already has an account. Log in instead.",
      });
    }
    throw error;
  }
}
