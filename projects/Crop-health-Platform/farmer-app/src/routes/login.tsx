import { createFileRoute, Link, useNavigate } from "@tanstack/react-router";
import { useState } from "react";
import { Loader2, Phone, ShieldCheck } from "lucide-react";
import { BrandLock } from "@/components/chs/brand";
import { LanguageSwitcher } from "@/components/chs/language-switcher";
import { ErrorState } from "@/components/chs/status";
import { authApi } from "@/lib/api";

export const Route = createFileRoute("/login")({
  head: () => ({
    meta: [
      { title: "Sign in — CropWatch Farmer App" },
      {
        name: "description",
        content: "Sign in with your registered mobile number to submit crop observations.",
      },
      { property: "og:title", content: "Sign in — CropWatch Farmer App" },
      {
        property: "og:description",
        content: "Farmer sign-in for the Kerala crop health surveillance pilot.",
      },
    ],
  }),
  component: Login,
});

function Login() {
  const navigate = useNavigate();
  const [step, setStep] = useState<"phone" | "otp">("phone");
  const [phone, setPhone] = useState("");
  const [otp, setOtp] = useState("");
  const [developmentOtp, setDevelopmentOtp] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const submit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    const digits = phone.replace(/\D/g, "");
    if (step === "phone" && digits.length < 10) {
      setError("Enter the 10-digit mobile number registered with your Krishi Bhavan.");
      return;
    }
    if (step === "otp" && otp.trim().length < 4) {
      setError("That code doesn't look right. Check the SMS and try again.");
      return;
    }

    setBusy(true);
    try {
      const phoneNumber = phone.startsWith("+")
        ? phone.replace(/[\s-]/g, "")
        : digits.startsWith("91") && digits.length === 12
          ? `+${digits}`
          : `+91${digits}`;
      if (step === "phone") {
        const response = await authApi.sendOtp(phoneNumber);
        setDevelopmentOtp(response.development_otp ?? null);
        setStep("otp");
      } else {
        const result = await authApi.verifyOtp(phoneNumber, otp.trim());
        localStorage.setItem("cropguard_token", result.access_token);
        localStorage.setItem("cropguard_user", JSON.stringify(result.user));
        navigate({ to: "/app" });
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Unable to reach the authentication service.");
    } finally {
      setBusy(false);
    }
  };

  return (
    <main className="flex min-h-screen flex-col bg-background">
      <header className="flex items-center justify-between px-5 py-4">
        <BrandLock product="Farmer" />
        <LanguageSwitcher />
      </header>

      <div className="mx-auto flex w-full max-w-md flex-1 flex-col justify-center px-5 pb-16">
        <h1 className="text-3xl font-extrabold leading-tight">
          {step === "phone" ? "Sign in to CropWatch" : "Enter the code we sent"}
        </h1>
        <p className="mt-2 text-base text-muted-foreground">
          {step === "phone"
            ? "Use the mobile number registered with your Krishi Bhavan."
            : `A 6-digit code was sent to +91 ${phone}.`}
        </p>

        <form onSubmit={submit} className="mt-8 space-y-5">
          {step === "phone" ? (
            <label className="block">
              <span className="text-sm font-semibold">Mobile number</span>
              <div className="mt-2 flex items-center gap-2 rounded-lg border border-input bg-surface px-4 focus-within:border-primary">
                <Phone className="size-5 text-muted-foreground" />
                <span className="num text-lg text-muted-foreground">+91</span>
                <input
                  value={phone}
                  onChange={(e) => {
                    const value = e.target.value.replace(/\D/g, "");
                    setPhone(value.startsWith("91") && value.length === 12 ? value.slice(2) : value);
                  }}
                  inputMode="numeric"
                  autoComplete="tel"
                  placeholder="98470 00000"
                  className="num h-14 w-full bg-transparent text-lg outline-none"
                />
              </div>
            </label>
          ) : (
            <label className="block">
              <span className="text-sm font-semibold">Verification code</span>
              <input
                value={otp}
                onChange={(e) => setOtp(e.target.value)}
                inputMode="numeric"
                autoComplete="one-time-code"
                placeholder="••••••"
                className="num mt-2 h-16 w-full rounded-lg border border-input bg-surface px-4 text-center text-2xl tracking-[0.5em] outline-none focus:border-primary"
              />
            </label>
          )}

          {error && <ErrorState title="Check your details" body={error} />}

          {step === "otp" && developmentOtp && (
            <p className="rounded-lg border border-input bg-surface px-4 py-3 text-sm">
              Development code: <span className="num font-bold">{developmentOtp}</span>
            </p>
          )}

          <button
            type="submit"
            disabled={busy}
            className="flex h-14 w-full items-center justify-center gap-2 rounded-lg bg-primary text-lg font-bold text-primary-foreground disabled:opacity-70"
          >
            {busy && <Loader2 className="size-5 animate-spin" />}
            {step === "phone" ? "Send code" : "Verify and continue"}
          </button>
        </form>

        <div className="mt-8 space-y-4">
          <p className="text-sm font-semibold text-muted-foreground">Choose your language</p>
          <LanguageSwitcher variant="inline" />
        </div>

        <p className="mt-8 flex items-start gap-2 text-xs text-muted-foreground">
          <ShieldCheck className="mt-px size-4 shrink-0 text-verified" />
          Your observations are shared with district agricultural officers for disease
          surveillance.
        </p>
      </div>
    </main>
  );
}
