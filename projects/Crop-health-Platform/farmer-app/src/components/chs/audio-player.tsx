import { useEffect, useRef, useState } from "react";
import { Pause, Play, Volume2 } from "lucide-react";

/** Presentational advisory audio player (no media backend wired). */
export function AudioPlayer({ title, duration = 48 }: { title: string; duration?: number }) {
  const [playing, setPlaying] = useState(false);
  const [pos, setPos] = useState(0);
  const timer = useRef<ReturnType<typeof setInterval> | null>(null);

  useEffect(() => {
    if (playing) {
      timer.current = setInterval(
        () => setPos((p) => (p + 1 >= duration ? (setPlaying(false), 0) : p + 1)),
        1000,
      );
    }
    return () => {
      if (timer.current) clearInterval(timer.current);
    };
  }, [playing, duration]);

  const mmss = (s: number) =>
    `${String(Math.floor(s / 60)).padStart(2, "0")}:${String(s % 60).padStart(2, "0")}`;

  return (
    <div className="flex items-center gap-3 rounded-lg border border-border bg-surface-2 p-3">
      <button
        onClick={() => setPlaying((p) => !p)}
        aria-label={playing ? "Pause advisory audio" : "Play advisory audio"}
        className="flex size-11 shrink-0 items-center justify-center rounded-full bg-primary text-primary-foreground"
      >
        {playing ? <Pause className="size-5" /> : <Play className="size-5 translate-x-[1px]" />}
      </button>
      <div className="min-w-0 flex-1">
        <div className="flex items-center gap-1.5 text-xs font-semibold">
          <Volume2 className="size-3.5 text-muted-foreground" />
          <span className="truncate">{title}</span>
        </div>
        <div className="mt-2 h-1.5 w-full overflow-hidden rounded-full bg-border">
          <div
            className="h-full rounded-full bg-primary transition-all"
            style={{ width: `${(pos / duration) * 100}%` }}
          />
        </div>
      </div>
      <span className="num shrink-0 text-xs text-muted-foreground">
        {mmss(pos)} / {mmss(duration)}
      </span>
    </div>
  );
}
