import { createFileRoute, Link } from "@tanstack/react-router";
import { useEffect, useState } from "react";
import { History, Search } from "lucide-react";
import type { Field, Observation as ApiObservation } from "@/lib/api";
import { fieldsApi, observationsApi } from "@/lib/api";
import { ObservationCard } from "@/components/chs/observation-card";
import { EmptyState } from "@/components/chs/status";
import { cn } from "@/lib/utils";

export const Route = createFileRoute("/app/history")({
  head: () => ({
    meta: [
      { title: "Observation history — CropWatch Farmer App" },
      {
        name: "description",
        content: "Every crop observation you submitted, with AI result and expert validation status.",
      },
      { property: "og:title", content: "Observation history — CropWatch" },
      {
        property: "og:description",
        content: "Track your submitted observations and follow-ups over time.",
      },
    ],
  }),
  component: HistoryPage,
});

const FILTERS = ["All", "Verified", "Pending", "Rejected"] as const;

function HistoryPage() {
  const [filter, setFilter] = useState<(typeof FILTERS)[number]>("All");
  const [q, setQ] = useState("");
  const [observations, setObservations] = useState<ApiObservation[]>([]);
  const [fields, setFields] = useState<Field[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    Promise.all([observationsApi.list(), fieldsApi.list()])
      .then(([obsData, fieldsData]) => {
        setObservations(obsData);
        setFields(fieldsData);
      })
      .catch((err) => setError(err instanceof Error ? err.message : "Unable to load observations."))
      .finally(() => setLoading(false));
  }, []);


  const rows = observations.map((o) => ({
    id: o.id,
    imageUrl: o.thumbnail_url || o.image_url,
    disease: o.diagnosis || "No disease detected",
    diseaseCode: undefined,
    crop: o.crop,
    fieldName: fields.find((f) => f.id === o.field_id)?.name || o.field_id,
    submittedAt: o.submitted_at,
    status: o.expert_status === "confirmed" || o.expert_status === "corrected" ? "verified" : o.expert_status === "rejected" ? "rejected" : "pending",
    severity: (o.severity || "Low").toLowerCase() as "low" | "moderate" | "high" | "severe",
    confidence: o.confidence ?? 0,
    sync: "uploaded" as const,
    village: "—",
    district: "—",
    lat: o.location.coordinates[1],
    lng: o.location.coordinates[0],
    hasAdvisory: false,
    hasVoiceNote: false,
    boxes: [],
  })).filter(
    (o) => filter === "All" || o.status === filter.toLowerCase(),
  ).filter(
    (o) => !q || `${o.disease} ${o.crop} ${o.fieldName} ${o.id}`.toLowerCase().includes(q.toLowerCase()),
  );


  return (
    <div className="space-y-4">
      <h1 className="text-2xl font-extrabold">Observation history</h1>

      <label className="flex items-center gap-2 rounded-lg border border-input bg-surface px-3">
        <Search className="size-4 text-muted-foreground" />
        <input
          value={q}
          onChange={(e) => setQ(e.target.value)}
          placeholder="Search crop, disease or field"
          aria-label="Search observations"
          className="h-12 w-full bg-transparent text-base outline-none"
        />
      </label>

      <div className="flex gap-2 overflow-x-auto pb-1">
        {FILTERS.map((f) => (
          <button
            key={f}
            onClick={() => setFilter(f)}
            aria-pressed={filter === f}
            className={cn(
              "shrink-0 rounded-full border px-4 py-2 text-sm font-semibold",
              filter === f
                ? "border-primary bg-primary text-primary-foreground"
                : "border-border bg-surface text-muted-foreground",
            )}
          >
            {f}
          </button>
        ))}
      </div>

      {error && <p className="rounded-lg border border-critical/30 bg-critical-soft p-3 text-sm text-critical">{error}</p>}

      {loading ? (
        <div className="space-y-3">
          {[1, 2, 3].map((i) => (
            <div key={i} className="field-card flex h-24 animate-pulse items-center gap-3.5 p-3.5 bg-surface-2" />
          ))}
        </div>
      ) : rows.length ? (
        <div className="space-y-3">
          {rows.map((o) => (
            <ObservationCard key={o.id} obs={o} />
          ))}
        </div>
      ) : (
        <EmptyState
          icon={History}
          title="No observations here"
          body="Nothing matches this filter yet. Submit a new crop observation to start your history."
          action={
            <Link
              to="/app/diagnose"
              className="inline-flex h-11 items-center rounded-lg bg-primary px-5 text-sm font-bold text-primary-foreground"
            >
              Diagnose crop
            </Link>
          }
        />
      )}
    </div>
  );
}

