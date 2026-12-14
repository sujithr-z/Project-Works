import { createFileRoute, Link } from "@tanstack/react-router";
import { useEffect, useState } from "react";
import { MapPin, Plus, Ruler, Sprout } from "lucide-react";
import type { Field as ApiField } from "@/lib/api";
import { fieldsApi } from "@/lib/api";
import { relTime } from "@/lib/mock-data";
import { EmptyState } from "@/components/chs/status";
import { SurveillanceMap } from "@/components/chs/surveillance-map";
import { cn } from "@/lib/utils";

export const Route = createFileRoute("/app/fields")({
  head: () => ({
    meta: [
      { title: "My fields — CropWatch Farmer App" },
      {
        name: "description",
        content: "Register fields with crop, area and GPS boundary for accurate disease surveillance.",
      },
      { property: "og:title", content: "My fields — CropWatch Farmer App" },
      {
        property: "og:description",
        content: "Manage your registered plots, crops and observation history per field.",
      },
    ],
  }),
  component: FieldsPage,
});

const STATUS = {
  healthy: { label: "Healthy", cls: "bg-verified-soft text-verified border-verified/30" },
  watch: { label: "Under watch", cls: "bg-pending-soft text-pending border-pending/30" },
  affected: { label: "Affected", cls: "bg-critical-soft text-critical border-critical/30" },
} as const;

function FieldsPage() {
  const [fields, setFields] = useState<ApiField[]>([]);
  const [selected, setSelected] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    fieldsApi.list()
      .then((data) => {
        setFields(data);
        setSelected(data[0]?.id ?? null);
      })
      .catch((err) => setError(err instanceof Error ? err.message : "Unable to load fields."));
  }, []);

  const field = fields.find((f) => f.id === selected);
  const rows = fields.map((f) => ({
    ...f,
    crop: f.crop_name || f.crop_id || "Unknown crop",
    areaHa: 0,
    village: "—",
    district: "—",
    lat: f.location.coordinates[1],
    lng: f.location.coordinates[0],
    lastObservation: null,
    openAdvisories: 0,
    status: "healthy" as const,
  }));
  const selectedRow = rows.find((f) => f.id === selected);

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <h1 className="text-2xl font-extrabold">My fields</h1>
        <button className="inline-flex h-10 items-center gap-1.5 rounded-lg border border-primary px-3 text-sm font-bold text-primary">
          <Plus className="size-4" /> Add field
        </button>
      </div>

      {error && <p className="rounded-lg border border-critical/30 bg-critical-soft p-3 text-sm text-critical">{error}</p>}
      {rows.length === 0 ? (
        <EmptyState
          icon={Sprout}
          title="No fields registered"
          body="Add your plot with crop and GPS location so observations can be mapped."
        />
      ) : (
        <>
          <SurveillanceMap
            className="h-56"
            showLegend={false}
            selectedId={selected}
            onSelect={setSelected}
            markers={rows.map((f) => ({
              id: f.id,
              lat: f.lat,
              lng: f.lng,
              kind: "field" as const,
              tone: f.status === "affected" ? ("critical" as const) : f.status === "watch" ? ("pending" as const) : ("verified" as const),
              label: f.name,
            }))}
          />

          <ul className="space-y-3">
            {rows.map((f) => (
              <li key={f.id}>
                <button
                  onClick={() => setSelected(f.id)}
                  className={cn(
                    "field-card w-full p-4 text-left",
                    selected === f.id && "border-primary",
                  )}
                >
                  <div className="flex items-start justify-between gap-2">
                    <div>
                      <h2 className="text-base font-bold">{f.name}</h2>
                      <p className="mt-0.5 text-xs text-muted-foreground">
                        {f.crop} · {f.village}, {f.district}
                      </p>
                    </div>
                    <span className={cn("rounded-full border px-2 py-0.5 text-[11px] font-semibold", STATUS[f.status].cls)}>
                      {STATUS[f.status].label}
                    </span>
                  </div>
                  <div className="mt-3 flex flex-wrap gap-x-4 gap-y-1 text-xs text-muted-foreground">
                    <span className="inline-flex items-center gap-1">
                      <Ruler className="size-3" /> <span className="num">{f.areaHa}</span> ha
                    </span>
                    <span className="num inline-flex items-center gap-1">
                      <MapPin className="size-3" /> {f.lat.toFixed(3)}, {f.lng.toFixed(3)}
                    </span>
                    <span>
                      Last observation:{" "}
                      {f.lastObservation ? relTime(f.lastObservation) : "none yet"}
                    </span>
                  </div>
                </button>
              </li>
            ))}
          </ul>

          {selectedRow && (
            <div className="field-card space-y-3 p-4">
              <h2 className="text-sm font-bold uppercase tracking-wider text-muted-foreground">
                Field details — {selectedRow.name}
              </h2>
              <dl className="grid grid-cols-2 gap-3 text-sm">
                <div>
                  <dt className="text-xs text-muted-foreground">Crop</dt>
                  <dd className="font-semibold">{selectedRow.crop}</dd>
                </div>
                <div>
                  <dt className="text-xs text-muted-foreground">Area</dt>
                  <dd className="num font-semibold">{selectedRow.areaHa} ha</dd>
                </div>
                <div>
                  <dt className="text-xs text-muted-foreground">Open advisories</dt>
                  <dd className="num font-semibold">{selectedRow.openAdvisories}</dd>
                </div>
                <div>
                  <dt className="text-xs text-muted-foreground">Field ID</dt>
                  <dd className="num font-semibold">{selectedRow.id}</dd>
                </div>
              </dl>
              <Link
                to="/app/diagnose"
                className="flex h-12 items-center justify-center rounded-lg bg-primary text-base font-bold text-primary-foreground"
              >
                Diagnose this field
              </Link>
            </div>
          )}
        </>
      )}
    </div>
  );
}
