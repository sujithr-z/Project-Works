import { createFileRoute, Link, notFound } from "@tanstack/react-router";
import {
  AlertTriangle,
  CalendarClock,
  CameraIcon,
  Info,
  MapPin,
  ShieldCheck,
  Sprout,
} from "lucide-react";
import { observationsApi, type Observation as ApiObservation } from "@/lib/api";
import { fmtTime } from "@/lib/mock-data";
import { specimenFor } from "@/lib/specimen";
import { SpecimenViewer } from "@/components/chs/specimen-viewer";
import { AudioPlayer } from "@/components/chs/audio-player";
import {
  ConfidenceMeter,
  DiseaseTag,
  EmptyState,
  SeverityIndicator,
  StatusBadge,
  SyncIndicator,
} from "@/components/chs/status";
import { useLang } from "@/lib/i18n";

export const Route = createFileRoute("/app/result/$id")({
  loader: async ({ params }) => {
    try {
      return { obs: toResultObservation(await observationsApi.get(params.id)) };
    } catch {
      throw notFound();
    }
  },
  head: ({ loaderData }) => {
    if (!loaderData) {
      return { meta: [{ title: "Observation unavailable — CropWatch" }, { name: "robots", content: "noindex" }] };
    }
    const { obs } = loaderData;
    const title = `${obs.disease} — ${obs.crop} · CropWatch`;
    return {
      meta: [
        { title },
        {
          name: "description",
          content: `AI screening result and expert validation status for observation ${obs.id} in ${obs.fieldName}.`,
        },
        { property: "og:title", content: title },
        {
          property: "og:description",
          content: `Severity, confidence and advisory status for ${obs.crop} observation ${obs.id}.`,
        },
      ],
    };
  },
  component: ResultPage,
});

function ResultPage() {
  const { obs } = Route.useLoaderData();
  const { t } = useLang();
  const healthy = obs.diseaseCode === "NONE";
  const verified = obs.status === "verified";

  return (
    <div className="space-y-5">
      <div>
        <span className="num text-xs font-semibold text-muted-foreground">{obs.id}</span>
        <h1 className="mt-1 text-2xl font-extrabold leading-tight">
          {healthy ? "No disease detected" : obs.disease}
        </h1>
        <p className="mt-1 text-sm text-muted-foreground">
          {obs.crop} · {obs.fieldName}
        </p>
      </div>

      {/* Provenance strip — AI vs expert, never conflated */}
      <div className="field-card divide-y divide-border">
        <div className="flex items-center justify-between gap-2 p-3">
          <span className="inline-flex items-center gap-2 text-sm font-semibold">
            <Sprout className="size-4 text-primary" /> {t("aiDetected")}
          </span>
          <DiseaseTag name={obs.disease} code={obs.diseaseCode} />
        </div>
        <div className="flex items-center justify-between gap-2 p-3">
          <span className="inline-flex items-center gap-2 text-sm font-semibold">
            <ShieldCheck className="size-4 text-verified" /> Validation
          </span>
          <StatusBadge status={obs.status} size="sm" />
        </div>
      </div>

      {!verified && obs.status === "pending" && (
        <p className="flex items-start gap-2 rounded-lg border border-pending/30 bg-pending-soft p-3 text-sm">
          <AlertTriangle className="mt-px size-4 shrink-0 text-pending" />
          This is an AI screening indication, not a confirmed diagnosis. An agricultural officer is
          reviewing it. Avoid spraying until you receive verified guidance.
        </p>
      )}

      {obs.status === "rejected" && (
        <p className="flex items-start gap-2 rounded-lg border border-border bg-surface-2 p-3 text-sm">
          <Info className="mt-px size-4 shrink-0 text-muted-foreground" />
          An expert reviewed this image and did not confirm the AI detection.
        </p>
      )}

      <SpecimenViewer
        src={obs.imageUrl || specimenFor(obs.crop)}
        alt={`Submitted specimen for ${obs.id}`}
        boxes={obs.boxes}
      />

      <div className="field-card space-y-4 p-4">
        <div className="flex items-center justify-between gap-3">
          <SeverityIndicator severity={obs.severity} />
          <SyncIndicator state={obs.sync} />
        </div>
        <ConfidenceMeter value={obs.confidence} />
        <dl className="grid grid-cols-2 gap-3 text-sm">
          <div>
            <dt className="text-xs text-muted-foreground">Submitted</dt>
            <dd className="num flex items-center gap-1 font-semibold">
              <CalendarClock className="size-3.5" /> {fmtTime(obs.submittedAt)}
            </dd>
          </div>
          <div>
            <dt className="text-xs text-muted-foreground">Location</dt>
            <dd className="num flex items-center gap-1 font-semibold">
              <MapPin className="size-3.5" /> {obs.lat.toFixed(3)}, {obs.lng.toFixed(3)}
            </dd>
          </div>
        </dl>
      </div>

      {/* Advisory */}
      <section>
        <h2 className="text-lg font-bold">{verified ? t("advisory") : "Advisory"}</h2>
        {verified && obs.advisory ? (
          <div className="mt-3 space-y-3 rounded-lg border border-verified/30 bg-verified-soft p-4">
            <StatusBadge status="verified" size="sm" />
            <p className="text-sm leading-relaxed">{obs.advisory}</p>
            {obs.expertNote && (
              <p className="border-t border-verified/25 pt-3 text-xs text-foreground/75">
                <span className="font-bold">Expert note:</span> {obs.expertNote}
              </p>
            )}
            {obs.expert && (
              <p className="text-xs font-semibold text-verified">Verified by {obs.expert}</p>
            )}
            <AudioPlayer title="Listen to advisory in your language" />
          </div>
        ) : verified && !obs.advisory ? (
          <div className="mt-3">
            <EmptyState
              icon={ShieldCheck}
              title="No treatment required"
              body={obs.expertNote ?? "The expert found no disease in this specimen. Continue routine monitoring."}
            />
          </div>
        ) : (
          <div className="mt-3">
            <EmptyState
              icon={Info}
              title="No verified advisory available"
              body="Guidance appears here only after an agricultural officer validates this observation."
            />
          </div>
        )}
      </section>

      {obs.followUpOf && (
        <p className="text-xs text-muted-foreground">
          Follow-up to observation <span className="num font-semibold">{obs.followUpOf}</span>
        </p>
      )}

      <Link
        to="/app/diagnose"
        className="flex h-14 w-full items-center justify-center gap-2 rounded-lg bg-primary text-lg font-extrabold text-primary-foreground"
      >
        <CameraIcon className="size-5" /> Submit follow-up observation
      </Link>
    </div>
  );
}

function toResultObservation(o: ApiObservation) {
  return {
    id: o.id,
    disease: o.diagnosis || "No disease detected",
    diseaseCode: o.diagnosis || "N/A",
    crop: o.crop,
    fieldName: o.field_id,
    severity: (o.severity || "Low").toLowerCase() as "low" | "moderate" | "high" | "severe",
    confidence: o.confidence ?? 0,
    submittedAt: o.submitted_at,
    status: o.expert_status === "confirmed" || o.expert_status === "corrected" ? "verified" as const : o.expert_status === "rejected" ? "rejected" as const : "pending" as const,
    sync: "uploaded" as const,
    imageUrl: o.image_url || o.thumbnail_url,
    lat: o.location.coordinates[1],
    lng: o.location.coordinates[0],
    advisory: undefined,
    expertNote: undefined,
    expert: undefined,
    followUpOf: undefined,
    boxes: [],
  };
}

