import { createFileRoute, useNavigate } from "@tanstack/react-router";
import { useEffect, useState } from "react";
import {
  AlertTriangle,
  Camera,
  Check,
  ChevronLeft,
  Crosshair,
  Loader2,
  Mic,
  Square,
  Upload,
} from "lucide-react";
import { fieldsApi, observationsApi, type Field } from "@/lib/api";
import { specimenFor } from "@/lib/specimen";
import { ErrorState, OfflineBanner, SyncIndicator } from "@/components/chs/status";
import { useNetwork } from "./app";
import { useLang } from "@/lib/i18n";
import { cn } from "@/lib/utils";

export const Route = createFileRoute("/app/diagnose")({
  head: () => ({
    meta: [
      { title: "Diagnose crop — CropWatch Farmer App" },
      {
        name: "description",
        content: "Capture a leaf photo, confirm field, crop and GPS, and submit for AI screening.",
      },
      { property: "og:title", content: "Diagnose crop — CropWatch Farmer App" },
      {
        property: "og:description",
        content: "A four-step field workflow to submit a crop disease observation.",
      },
    ],
  }),
  component: Diagnose,
});

const CROPS = ["Rice", "Banana", "Black Pepper", "Coconut", "Cardamom"];
const STEPS = ["Field", "Crop", "Photo", "Location", "Submit"];

function Diagnose() {
  const navigate = useNavigate();
  const { online } = useNetwork();
  const { t } = useLang();

  const [step, setStep] = useState(0);
  const [fieldId, setFieldId] = useState<string | null>(null);
  const [crop, setCrop] = useState<string | null>(null);
  const [photo, setPhoto] = useState<string | null>(null);
  const [photoFile, setPhotoFile] = useState<File | null>(null);
  const [quality, setQuality] = useState<"ok" | "blurry" | null>(null);
  const [coords, setCoords] = useState<{ latitude: number; longitude: number } | null>(null);
  const [observationId, setObservationId] = useState<string | null>(null);
  const [submitError, setSubmitError] = useState<string | null>(null);
  const [gpsState, setGpsState] = useState<"idle" | "locating" | "ready">("idle");
  const [recording, setRecording] = useState(false);
  const [voiceSecs, setVoiceSecs] = useState(0);
  const [phase, setPhase] = useState<"form" | "uploading" | "analysing" | "done">("form");
  const [fields, setFields] = useState<Field[]>([]);
  const [fieldsError, setFieldsError] = useState<string | null>(null);

  const field = fields.find((f) => f.id === fieldId);

  useEffect(() => {
    fieldsApi.list()
      .then((data) => {
        setFields(data);
        setFieldId((current) => current ?? data[0]?.id ?? null);
      })
      .catch((err) => setFieldsError(err instanceof Error ? err.message : "Unable to load fields."));
  }, []);

  useEffect(() => {
    if (!recording) return;
    const i = setInterval(() => setVoiceSecs((s) => s + 1), 1000);
    return () => clearInterval(i);
  }, [recording]);

  useEffect(() => {
    if (step === 3 && gpsState === "idle") {
      setGpsState("locating");
      if (navigator.geolocation) {
        navigator.geolocation.getCurrentPosition(
          (position) => {
            setCoords({ latitude: position.coords.latitude, longitude: position.coords.longitude });
            setGpsState("ready");
          },
          () => setGpsState("idle"),
          { enableHighAccuracy: true, timeout: 10000 },
        );
      } else {
        setGpsState("idle");
      }
    }
    return;
  }, [step, gpsState]);

  const submit = async () => {
    setSubmitError(null);
    if (!online) return;
    if (!photoFile || !fieldId || !crop || !coords) {
      setSubmitError("Add a photo and allow location access before submitting.");
      return;
    }
    setPhase("uploading");
    try {
      const result = await observationsApi.submit({
        image: photoFile,
        fieldId,
        crop,
        latitude: coords.latitude,
        longitude: coords.longitude,
      });
      setObservationId(result.id);
      setPhase("done");
    } catch (err) {
      setPhase("form");
      setSubmitError(err instanceof Error ? err.message : "Observation upload failed.");
    }
  };

  if (phase !== "form") {
    return (
      <StatusScreen
        phase={phase}
        online={online}
        onOpen={() => observationId && navigate({ to: "/app/result/$id", params: { id: observationId } })}
      />
    );
  }

  const canNext =
    (step === 0 && fieldId) ||
    (step === 1 && crop) ||
    (step === 2 && photo && quality === "ok") ||
    (step === 3 && gpsState === "ready") ||
    step === 4;

  return (
    <div className="space-y-5">
      <div className="flex items-center gap-2">
        {step > 0 && (
          <button
            onClick={() => setStep((s) => s - 1)}
            aria-label="Previous step"
            className="flex size-9 items-center justify-center rounded-full border border-border"
          >
            <ChevronLeft className="size-5" />
          </button>
        )}
        <h1 className="text-2xl font-extrabold">{t("diagnoseCrop")}</h1>
      </div>

      {/* Stepper */}
      <ol className="flex items-center gap-1.5" aria-label="Progress">
        {STEPS.map((s, i) => (
          <li key={s} className="flex-1">
            <div className={cn("h-1.5 rounded-full", i <= step ? "bg-primary" : "bg-border")} />
            <span
              className={cn(
                "mt-1.5 block text-[10px] font-semibold",
                i === step ? "text-primary" : "text-muted-foreground",
              )}
            >
              {s}
            </span>
          </li>
        ))}
      </ol>

      {!online && <OfflineBanner message={t("offline")} />}

      {step === 0 && (
        <section className="space-y-3">
          <h2 className="text-lg font-bold">Which field?</h2>
          {fieldsError && <ErrorState title="Fields unavailable" body={fieldsError} />}
          {!fieldsError && fields.length === 0 && <p className="text-sm text-muted-foreground">Loading fields…</p>}
          {fields.map((f) => (
            <button
              key={f.id}
              onClick={() => setFieldId(f.id)}
              className={cn(
                "field-card flex w-full items-center justify-between p-4 text-left",
                fieldId === f.id && "border-primary bg-primary-soft",
              )}
            >
              <span>
                <span className="block text-base font-bold">{f.name}</span>
                <span className="block text-xs text-muted-foreground">
                  {f.crop_name || f.crop_id || "Unknown crop"} · {f.location.coordinates[1].toFixed(3)}, {f.location.coordinates[0].toFixed(3)}
                </span>
              </span>
              {fieldId === f.id && <Check className="size-5 text-primary" />}
            </button>
          ))}
        </section>
      )}

      {step === 1 && (
        <section className="space-y-3">
          <h2 className="text-lg font-bold">Which crop?</h2>
          <div className="grid grid-cols-2 gap-3">
            {CROPS.map((c) => (
              <button
                key={c}
                onClick={() => setCrop(c)}
                className={cn(
                  "field-card min-h-[68px] px-4 text-base font-bold",
                  crop === c && "border-primary bg-primary-soft text-primary",
                )}
              >
                {c}
              </button>
            ))}
          </div>
          {field && (
            <p className="text-xs text-muted-foreground">
              {field.name} is registered as {field.crop_name || field.crop_id || "an unknown crop"}. Choose another crop only if it changed.
            </p>
          )}
        </section>
      )}

      {step === 2 && (
        <section className="space-y-3">
          <h2 className="text-lg font-bold">Photograph the affected leaf</h2>
          {photo ? (
            <>
              <img
                src={photo}
                alt="Captured crop leaf specimen"
                loading="lazy"
                width={1024}
                height={768}
                className="aspect-[4/3] w-full rounded-lg border border-border object-cover"
              />
              {quality === "blurry" && (
                <ErrorState
                  title="Image quality too low"
                  body="The photo is blurred or too dark for reliable screening. Hold the phone steady, fill the frame with one leaf and retake."
                  onRetry={() => setQuality("ok")}
                />
              )}
              <div className="flex gap-2">
                <button
                  onClick={() => setQuality(quality === "ok" ? "blurry" : "ok")}
                  className="h-12 flex-1 rounded-lg border border-border text-sm font-bold"
                >
                  Retake photo
                </button>
              </div>
            </>
          ) : (
            <div className="space-y-3">
              <label className="flex min-h-[180px] w-full cursor-pointer flex-col items-center justify-center gap-3 rounded-xl border-2 border-dashed border-primary/40 bg-primary-soft">
                <Camera className="size-10 text-primary" />
                <span className="text-lg font-extrabold text-primary">Take photo</span>
                <span className="text-xs text-muted-foreground">One leaf, filling the frame, in daylight</span>
                <input
                  type="file"
                  accept="image/jpeg,image/png,image/webp"
                  capture="environment"
                  className="sr-only"
                  onChange={(e) => {
                    const file = e.target.files?.[0];
                    if (!file) return;
                    setPhotoFile(file);
                    setPhoto(URL.createObjectURL(file));
                    setQuality("ok");
                  }}
                />
              </label>
              <label className="flex h-12 w-full cursor-pointer items-center justify-center gap-2 rounded-lg border border-border text-sm font-bold">
                <Upload className="size-4" /> Upload from gallery
                <input
                  type="file"
                  accept="image/jpeg,image/png,image/webp"
                  className="sr-only"
                  onChange={(e) => {
                    const file = e.target.files?.[0];
                    if (!file) return;
                    setPhotoFile(file);
                    setPhoto(URL.createObjectURL(file));
                    setQuality("ok");
                  }}
                />
              </label>
            </div>
          )}
        </section>
      )}

      {step === 3 && (
        <section className="space-y-3">
          <h2 className="text-lg font-bold">Verify location</h2>
          <div className="field-card flex items-center gap-3 p-4">
            <Crosshair
              className={cn("size-6", gpsState === "ready" ? "text-verified" : "text-muted-foreground animate-pulse")}
            />
            <div className="flex-1">
              {gpsState === "ready" ? (
                <>
                  <p className="text-sm font-bold">GPS captured</p>
                  <p className="num text-xs text-muted-foreground">
                    {coords?.latitude.toFixed(5)}, {coords?.longitude.toFixed(5)} · ±6 m
                  </p>
                </>
              ) : (
                <p className="text-sm font-semibold text-muted-foreground">Getting your location…</p>
              )}
            </div>
            {gpsState === "ready" && (
              <button
                onClick={() => setGpsState("idle")}
                className="text-xs font-bold text-primary"
              >
                Re-capture
              </button>
            )}
          </div>
          <p className="text-xs text-muted-foreground">
            Location is used only to map disease spread in your area.
          </p>
        </section>
      )}

      {step === 4 && (
        <section className="space-y-4">
          <h2 className="text-lg font-bold">Anything you noticed? (optional)</h2>
          <div className="field-card p-4">
            <div className="flex items-center gap-3">
              <button
                onClick={() => setRecording((r) => !r)}
                aria-label={recording ? "Stop voice recording" : "Record voice description"}
                className={cn(
                  "flex size-14 items-center justify-center rounded-full",
                  recording ? "bg-critical text-destructive-foreground" : "bg-primary-soft text-primary",
                )}
              >
                {recording ? <Square className="size-5" /> : <Mic className="size-6" />}
              </button>
              <div>
                <p className="text-sm font-bold">
                  {recording ? "Recording…" : voiceSecs ? "Voice note added" : "Describe in your language"}
                </p>
                <p className="num text-xs text-muted-foreground">
                  {voiceSecs ? `${voiceSecs}s recorded` : "Optional — you can skip this"}
                </p>
              </div>
            </div>
          </div>

          <div className="field-card space-y-2 p-4 text-sm">
            <h3 className="text-xs font-bold uppercase tracking-wider text-muted-foreground">
              Review
            </h3>
            <Row label="Field" value={field?.name ?? "—"} />
            <Row label="Crop" value={crop ?? "—"} />
            <Row label="Photo" value={photo ? "1 image attached" : "—"} />
            <Row
              label="Location"
              value={coords ? `${coords.latitude.toFixed(4)}, ${coords.longitude.toFixed(4)}` : "—"}
            />
            <Row label="Voice note" value={voiceSecs ? `${voiceSecs}s` : "None"} />
          </div>

          <p className="flex items-start gap-2 rounded-lg bg-surface-2 p-3 text-xs text-muted-foreground">
            <AlertTriangle className="mt-px size-4 shrink-0 text-pending" />
            The AI result is a screening indication only. An agricultural officer reviews it before
            any advisory becomes verified guidance.
          </p>
        </section>
      )}

      {submitError && <ErrorState title="Could not submit observation" body={submitError} />}
      <button
        disabled={!canNext}
        onClick={() => (step === 4 ? submit() : setStep((s) => s + 1))}
        className="h-14 w-full rounded-lg bg-primary text-lg font-extrabold text-primary-foreground disabled:opacity-40"
      >
        {step === 4 ? "Submit observation" : "Continue"}
      </button>
    </div>
  );
}

function Row({ label, value }: { label: string; value: string }) {
  return (
    <div className="flex justify-between gap-3 border-b border-border py-1.5 last:border-0">
      <span className="text-muted-foreground">{label}</span>
      <span className="font-semibold">{value}</span>
    </div>
  );
}

function StatusScreen({
  phase,
  online,
  onOpen,
}: {
  phase: "uploading" | "analysing" | "done";
  online: boolean;
  onOpen: () => void;
}) {
  return (
    <div className="flex min-h-[70vh] flex-col items-center justify-center gap-5 text-center">
      {phase !== "done" ? (
        <>
          <Loader2 className="size-10 animate-spin text-primary" />
          <div>
            <h1 className="text-xl font-extrabold">
              {phase === "uploading" ? "Uploading your observation" : "AI is screening the image"}
            </h1>
            <p className="mt-1 text-sm text-muted-foreground">
              {phase === "uploading"
                ? "Keep the app open — this takes a few seconds."
                : "Detecting symptoms and matching known disease patterns."}
            </p>
          </div>
          <SyncIndicator state="uploading" />
        </>
      ) : online ? (
        <>
          <span className="flex size-16 items-center justify-center rounded-full bg-verified-soft">
            <Check className="size-8 text-verified" />
          </span>
          <div>
            <h1 className="text-xl font-extrabold">Observation submitted</h1>
            <p className="mt-1 text-sm text-muted-foreground">
              AI screening is complete. Expert validation is pending.
            </p>
          </div>
          <SyncIndicator state="uploaded" />
          <button
            onClick={onOpen}
            className="h-14 w-full rounded-lg bg-primary text-lg font-extrabold text-primary-foreground"
          >
            View diagnosis result
          </button>
        </>
      ) : (
        <>
          <span className="flex size-16 items-center justify-center rounded-full bg-info-soft">
            <Check className="size-8 text-info" />
          </span>
          <div>
            <h1 className="text-xl font-extrabold">Saved on your phone</h1>
            <p className="mt-1 text-sm text-muted-foreground">
              You're offline. Your observation will be uploaded automatically when connection
              returns.
            </p>
          </div>
          <SyncIndicator state="saved_local" />
        </>
      )}
    </div>
  );
}
