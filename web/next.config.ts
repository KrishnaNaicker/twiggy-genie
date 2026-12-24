import type { NextConfig } from "next";

const api = (process.env.NEXT_PUBLIC_API_URL ?? "").replace(/\/$/, "");
if (process.env.VERCEL && !api.startsWith("https://")) {
  throw new Error("Set NEXT_PUBLIC_API_URL to the API's https address.");
}

// Next starts each static page with small inline scripts. Inline handlers such as onerror, which
// injected HTML would use, stay blocked. Only the development server needs eval.
const evaluate = process.env.NODE_ENV === "development" ? " 'unsafe-eval'" : "";
const policy = [
  "default-src 'none'",
  `script-src 'self' 'unsafe-inline'${evaluate}`,
  "script-src-attr 'none'",
  "style-src 'self' 'unsafe-inline'",
  "font-src 'self'",
  "img-src 'self' data:",
  `connect-src 'self' ${api || "http://localhost:8000"}`,
  "manifest-src 'self'",
  "form-action 'self'",
  "base-uri 'none'",
  "frame-ancestors 'none'",
].join("; ");

const config: NextConfig = {
  poweredByHeader: false,
  headers: async () => [
    {
      source: "/:path*",
      headers: [
        { key: "Content-Security-Policy", value: policy },
        { key: "X-Content-Type-Options", value: "nosniff" },
        { key: "Referrer-Policy", value: "strict-origin-when-cross-origin" },
        // Only this site itself may ask for the microphone, for speaking an order.
        { key: "Permissions-Policy", value: "camera=(), geolocation=(), microphone=(self)" },
      ],
    },
  ],
};

export default config;
