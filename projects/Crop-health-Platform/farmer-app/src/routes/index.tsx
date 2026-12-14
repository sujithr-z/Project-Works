import { createFileRoute, Link } from "@tanstack/react-router";
import { ArrowRight, Camera, ShieldCheck, Sparkles, MapPin, BellRing, History, Leaf } from "lucide-react";
import { BrandLock } from "@/components/chs/brand";
import { LanguageSwitcher } from "@/components/chs/language-switcher";

export const Route = createFileRoute("/")({
  head: () => ({
    meta: [
      { title: "CropWatch — Farmer Crop Health & Disease Diagnostic App" },
      {
        name: "description",
        content:
          "AI crop disease diagnosis and expert-verified advisories for farmers in Kerala.",
      },
      { property: "og:title", content: "CropWatch — Farmer Disease Diagnostic App" },
      {
        property: "og:description",
        content:
          "Farmer PWA for instant crop disease detection, localized early alerts and expert agricultural advisories.",
      },
    ],
  }),
  component: FarmerEntry,
});

function FarmerEntry() {
  const token = typeof window !== "undefined" ? localStorage.getItem("cropguard_token") : null;
  const primaryAction = token ? "/app" : "/login";

  return (
    <main className="min-h-screen bg-stone-900 text-stone-100 flex flex-col justify-between">
      {/* Top Header */}
      <header className="border-b border-stone-800 bg-stone-950/80 backdrop-blur sticky top-0 z-30">
        <div className="mx-auto flex max-w-md items-center justify-between px-5 py-4">
          <BrandLock product="Farmer App" />
          <LanguageSwitcher />
        </div>
      </header>

      {/* Main Content Area */}
      <section className="mx-auto max-w-md px-5 py-8 flex-1 flex flex-col justify-between">
        <div>
          {/* Badge */}
          <div className="inline-flex items-center gap-2 rounded-full bg-emerald-950 border border-emerald-500/30 px-3.5 py-1 text-xs font-bold uppercase tracking-wider text-emerald-400">
            <Sparkles className="size-3.5" /> Kerala Pilot Edition
          </div>

          <h1 className="mt-4 text-3xl font-black leading-tight tracking-tight text-white">
            Instant Crop Disease Diagnosis &amp; Expert Guidance
          </h1>
          <p className="mt-3 text-sm leading-relaxed text-stone-400">
            Snap a leaf photo in your field to detect diseases instantly with AI, access offline support, and receive agricultural officer-verified advisories.
          </p>

          {/* Quick Feature Grid */}
          <div className="mt-6 space-y-3">
            <div className="flex items-start gap-3.5 p-3.5 rounded-xl bg-stone-950 border border-stone-800">
              <div className="p-2.5 rounded-lg bg-emerald-900/40 text-emerald-400 border border-emerald-500/20 shrink-0">
                <Camera className="size-5" />
              </div>
              <div>
                <h3 className="text-sm font-bold text-stone-200">AI Leaf Scanner</h3>
                <p className="text-xs text-stone-400 mt-0.5">Instant disease screening with precision confidence score.</p>
              </div>
            </div>

            <div className="flex items-start gap-3.5 p-3.5 rounded-xl bg-stone-950 border border-stone-800">
              <div className="p-2.5 rounded-lg bg-emerald-900/40 text-emerald-400 border border-emerald-500/20 shrink-0">
                <MapPin className="size-5" />
              </div>
              <div>
                <h3 className="text-sm font-bold text-stone-200">GPS &amp; Plot Tagging</h3>
                <p className="text-xs text-stone-400 mt-0.5">Automated geo-tagging with local weather index.</p>
              </div>
            </div>

            <div className="flex items-start gap-3.5 p-3.5 rounded-xl bg-stone-950 border border-stone-800">
              <div className="p-2.5 rounded-lg bg-emerald-900/40 text-emerald-400 border border-emerald-500/20 shrink-0">
                <BellRing className="size-5" />
              </div>
              <div>
                <h3 className="text-sm font-bold text-stone-200">Outbreak Early Alerts</h3>
                <p className="text-xs text-stone-400 mt-0.5">Instant notices for nearby high-risk infection clusters.</p>
              </div>
            </div>
          </div>
        </div>

        {/* CTA Actions */}
        <div className="mt-8 pt-4 border-t border-stone-800 space-y-3">
          <Link
            to={primaryAction}
            className="flex w-full items-center justify-center gap-3 rounded-xl bg-emerald-600 hover:bg-emerald-500 text-white font-bold py-4 px-6 text-base shadow-lg shadow-emerald-950 transition active:scale-[0.98]"
          >
            <Camera className="size-5" />
            <span>Open Diagnostic Camera</span>
            <ArrowRight className="size-5 ml-auto" />
          </Link>

          {!token && (
            <Link
              to="/login"
              className="flex w-full items-center justify-center gap-2 rounded-xl bg-stone-800 hover:bg-stone-700 text-stone-200 font-semibold py-3 px-4 text-xs transition"
            >
              <span>Sign in with Mobile Number</span>
            </Link>
          )}

          <p className="flex items-center justify-center gap-2 text-[11px] text-stone-500 pt-2">
            <ShieldCheck className="size-3.5 text-emerald-500" />
            Verified guidance supported by Kerala Agricultural Officers
          </p>
        </div>
      </section>
    </main>
  );
}
