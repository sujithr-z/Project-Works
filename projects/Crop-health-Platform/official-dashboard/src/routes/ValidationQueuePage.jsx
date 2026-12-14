import React, { useEffect, useState } from "react";
import { toast } from "sonner";
import { Ban, Check, MapPin, Mic, PencilLine, Clock } from "lucide-react";
import { dashboardApi } from "@/services/dashboardApi";
import { SpecimenViewer } from "@/components/chs/specimen-viewer";
import {
  ConfidenceMeter,
  DiseaseTag,
  EmptyState,
  SeverityIndicator,
  StatusBadge,
} from "@/components/chs/status";
import { cn, formatDiseaseName } from "@/lib/utils";

const CORRECTIONS = [
  "Bacterial Leaf Blight",
  "Rice Blast",
  "Sheath Blight",
  "Brown Spot",
  "Sigatoka Leaf Spot",
  "Cercospora Leaf Spot",
  "Late Blight",
  "Early Blight",
  "No disease detected",
];


export default function ValidationQueuePage() {
  const [queue, setQueue] = useState([]);
  const [activeId, setActiveId] = useState(null);
  const [error, setError] = useState("");
  const [mode, setMode] = useState("none");
  const [correction, setCorrection] = useState(CORRECTIONS[0]);
  const [note, setNote] = useState("");
  const [isRefreshing, setIsRefreshing] = useState(false);

  const fetchQueue = async () => {
    try {
      setIsRefreshing(true);
      const items = await dashboardApi.getExpertQueue();
      const mapped = items.map(normalizeQueueItem);
      setQueue(mapped);
      setActiveId((prev) => (mapped.some((m) => m.id === prev) ? prev : (mapped[0]?.id ?? null)));
      setError("");
    } catch (e) {
      setError(e.message);
    } finally {
      setIsRefreshing(false);
    }
  };

  useEffect(() => {
    fetchQueue();
    const timer = setInterval(fetchQueue, 20000);
    return () => clearInterval(timer);
  }, []);

  const obs = queue.find((o) => o.id === activeId);

  const decide = async (kind) => {
    if (!obs) return;
    const decision = kind === "confirm" ? "validated" : kind === "reject" ? "rejected" : "corrected";
    try {
      await dashboardApi.submitExpertValidation({
        observation_id: obs.id,
        decision,
        corrected_diagnosis: kind === "correct" ? correction : undefined,
        notes: note || undefined,
      });
    } catch (e) {
      setError(e.message);
      return;
    }
    const rest = queue.filter((o) => o.id !== obs.id);
    setQueue(rest);
    setActiveId(rest[0]?.id ?? null);
    setMode("none");
    setNote("");
    toast.success(
      kind === "confirm"
        ? `${obs.id} confirmed — advisory released to farmer`
        : kind === "reject"
          ? `${obs.id} rejected — farmer notified`
          : `${obs.id} corrected to ${correction}`,
    );
  };

  return (
    <div className="space-y-4 pb-12">
      {/* Header */}
      <header className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-stone-900">
            Expert validation queue
          </h1>
          <p className="text-sm text-stone-500 mt-0.5">
            <span className="num font-semibold">{queue.length}</span> specimens awaiting decision · oldest{" "}
            {queue.length ? relTime(queue[queue.length - 1].submittedAt) : "—"}
          </p>
        </div>
        <button
          type="button"
          onClick={fetchQueue}
          disabled={isRefreshing}
          className="inline-flex items-center gap-1.5 rounded-lg border border-purple-200 bg-white px-3 py-1.5 text-xs font-bold text-purple-900 shadow-sm hover:bg-purple-50 transition"
        >
          <Clock className={cn("size-3.5", isRefreshing && "animate-spin text-purple-600")} />
          {isRefreshing ? "Refreshing…" : "Refresh Queue"}
        </button>
      </header>

      {error ? <EmptyState title="Validation queue unavailable" body={error} /> : queue.length === 0 ? (
        <EmptyState
          icon={Check}
          title="No observations pending validation."
          body="Every submitted specimen in your district has been reviewed. New incoming cases will appear here automatically."
        />
      ) : (
        <div className="grid gap-4 xl:grid-cols-[300px_1fr]">
          {/* Left: Queue List */}
          <ul className="space-y-2">
            {queue.map((o) => (
              <li key={o.id}>
                <button
                  type="button"
                  onClick={() => setActiveId(o.id)}
                  className={cn(
                    "field-card flex w-full gap-3 p-2.5 text-left bg-white transition",
                    activeId === o.id
                      ? "border-[#7c3aed] ring-1 ring-[#7c3aed]/30 bg-purple-50/20"
                      : "hover:border-purple-200",
                  )}
                >

                  <img
                    src={o.imageUrl || undefined}
                    alt=""
                    loading="lazy"
                    className="size-14 rounded-md object-cover border border-stone-200"
                  />
                  <div className="min-w-0 flex-1">
                    <span className="num text-[11px] text-stone-400 font-semibold">{o.id}</span>
                    <p className="truncate text-sm font-bold text-stone-900 leading-tight mt-0.5">
                      {o.disease}
                    </p>
                    <div className="mt-1.5 flex items-center gap-2">
                      <SeverityIndicator severity={o.severity} showLabel={false} />
                      <span className="num text-[11px] font-semibold text-stone-500">
                        {Math.round(o.confidence * 100)}%
                      </span>
                    </div>
                  </div>
                </button>
              </li>
            ))}
          </ul>

          {/* Right: Specimen Image + AI Prediction + Decision */}
          {obs && (
            <div className="grid gap-4 lg:grid-cols-[1.1fr_1fr]">
              <SpecimenViewer
                src={obs.imageUrl || undefined}
                alt={`Specimen under review: ${obs.id}`}
                boxes={obs.boxes}
              />

              <div className="space-y-4">
                {/* AI Prediction Card */}
                <div className="field-card p-4 bg-white">
                  <div className="flex items-start justify-between gap-2">
                    <div>
                      <span className="num text-xs text-stone-400 font-semibold">{obs.id}</span>
                      <h2 className="text-lg font-bold text-stone-900 leading-tight">AI prediction</h2>
                    </div>
                    <StatusBadge status="pending" size="sm" />
                  </div>

                  <div className="mt-3 space-y-3">
                    <DiseaseTag name={obs.disease} code={obs.diseaseCode} />
                    <ConfidenceMeter value={obs.confidence} />
                    <SeverityIndicator severity={obs.severity} />
                  </div>

                  <dl className="mt-4 grid grid-cols-2 gap-3 text-sm border-t border-stone-100 pt-3">
                    <div>
                      <dt className="text-[10px] uppercase font-bold text-stone-400 tracking-wider">CROP</dt>
                      <dd className="font-bold text-stone-800 text-sm mt-0.5">{obs.crop}</dd>
                    </div>
                    <div>
                      <dt className="text-[10px] uppercase font-bold text-stone-400 tracking-wider">FIELD</dt>
                      <dd className="font-bold text-stone-800 text-sm mt-0.5">{obs.fieldName}</dd>
                    </div>
                    <div>
                      <dt className="text-[10px] uppercase font-bold text-stone-400 tracking-wider">LOCATION</dt>
                      <dd className="num flex items-center gap-1 font-semibold text-stone-700 text-xs mt-0.5">
                        <MapPin className="size-3.5 text-stone-400" /> {obs.lat?.toFixed(3)}, {obs.lng?.toFixed(3)}
                      </dd>
                    </div>
                    <div>
                      <dt className="text-[10px] uppercase font-bold text-stone-400 tracking-wider">SUBMITTED</dt>
                      <dd className="num flex items-center gap-1 font-semibold text-stone-700 text-xs mt-0.5">
                        <Clock className="size-3.5 text-stone-400" /> {fmtTime(obs.submittedAt)}
                      </dd>
                    </div>
                  </dl>

                  {obs.hasVoiceNote && (
                    <p className="mt-3 inline-flex items-center gap-1.5 text-xs font-semibold text-sky-700 bg-sky-50 px-2.5 py-1 rounded-md border border-sky-100">
                      <Mic className="size-3.5 text-sky-600" /> Farmer voice description attached
                    </p>
                  )}

                  {obs.eventId && (
                    <p className="mt-3 rounded-md bg-red-50 border border-red-100 px-3 py-2 text-xs text-red-700 leading-relaxed font-medium">
                      Risk context: part of priority event{" "}
                      <span className="num font-bold text-red-800">{obs.eventId}</span> — cluster active within 8 km.
                    </p>
                  )}
                </div>

                {/* Expert Decision Card */}
                <div className="field-card p-4 bg-white">
                  <h3 className="text-xs font-bold uppercase tracking-wider text-stone-400">
                    EXPERT DECISION
                  </h3>

                  {mode === "correct" && (
                    <label className="mt-3 block">
                      <span className="text-xs font-semibold text-stone-700">Corrected diagnosis</span>
                      <select
                        value={correction}
                        onChange={(e) => setCorrection(e.target.value)}
                        className="mt-1 h-9 w-full rounded-md border border-stone-300 bg-white px-2 text-xs text-stone-800 outline-none focus:border-[#1b4d36]"
                      >
                        {CORRECTIONS.map((c) => (
                          <option key={c} value={c}>{c}</option>
                        ))}
                      </select>
                    </label>
                  )}

                  <label className="mt-3 block">
                    <span className="text-xs font-semibold text-stone-700">Expert commentary</span>
                    <textarea
                      value={note}
                      onChange={(e) => setNote(e.target.value)}
                      rows={3}
                      placeholder="Observed lesion morphology, field conditions, recommended action…"
                      className="mt-1 w-full rounded-md border border-stone-200 bg-white px-3 py-2 text-xs text-stone-800 placeholder:text-stone-400 outline-none focus:border-[#1b4d36]"
                    />
                  </label>

                  <div className="mt-3 grid grid-cols-3 gap-2">
                    <button
                      type="button"
                      onClick={() => decide(mode === "correct" ? "correct" : "confirm")}
                      className="inline-flex h-9 items-center justify-center gap-1.5 rounded-md bg-[#1b4d36] hover:bg-[#153e2b] text-xs font-bold text-white transition shadow-sm"
                    >
                      <Check className="size-4" /> {mode === "correct" ? "Save correction" : "Confirm"}
                    </button>
                    <button
                      type="button"
                      onClick={() => setMode(mode === "correct" ? "none" : "correct")}
                      className="inline-flex h-9 items-center justify-center gap-1.5 rounded-md border border-stone-300 bg-white hover:bg-stone-50 text-xs font-bold text-stone-700 transition"
                    >
                      <PencilLine className="size-4" /> Correct
                    </button>
                    <button
                      type="button"
                      onClick={() => decide("reject")}
                      className="inline-flex h-9 items-center justify-center gap-1.5 rounded-md border border-red-300 hover:bg-red-50 text-xs font-bold text-red-700 transition"
                    >
                      <Ban className="size-4" /> Reject
                    </button>
                  </div>
                  <p className="mt-2 text-[11px] text-stone-400">
                    Confirming releases a verified advisory to the farmer in their chosen language.
                  </p>
                </div>
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  );
}

function normalizeQueueItem(item) {
  return {
    ...item,
    id: item.observation_id,
    disease: formatDiseaseName(item.diagnosis || item.disease || "No disease detected"),
    diseaseCode: item.diagnosis || "N/A",
    crop: item.crop || item.crop_type || "Unknown crop",
    severity: (item.severity || "low").toLowerCase(),
    confidence: item.confidence ?? 0,
    status: item.validation_status || "pending",
    submittedAt: item.submitted_at,
    imageUrl: item.image_url || item.image_path,
    lat: item.location?.coordinates?.[1],
    lng: item.location?.coordinates?.[0],
    fieldName: item.field_id || "Unknown field",
    boxes: [],
  };
}

