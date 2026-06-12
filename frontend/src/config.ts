// Central branding/config — change these to personalize the bank.
// (Values can be overridden at build time via Vite env vars.)
export const BANK = {
  name: (import.meta.env.VITE_BANK_NAME as string) || "SentinelBank",
  shortName: (import.meta.env.VITE_BANK_SHORT as string) || "SentinelBank",
  currency: (import.meta.env.VITE_BANK_CURRENCY as string) || "USD",
  tagline: (import.meta.env.VITE_BANK_TAGLINE as string) || "Fraud Detection Platform",
};
