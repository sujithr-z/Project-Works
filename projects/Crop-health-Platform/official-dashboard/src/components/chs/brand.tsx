import { cn } from "@/lib/utils";

export function BrandMark({ className, inverted }: { className?: string; inverted?: boolean | undefined }) {
  return (
    <span
      className={cn(
        "inline-flex size-8 items-center justify-center rounded-md",
        inverted ? "bg-emerald-500 text-slate-950 font-black" : "bg-emerald-600 text-white",
        className,
      )}
      aria-hidden
    >
      <svg viewBox="0 0 24 24" className="size-5" fill="none" stroke="currentColor" strokeWidth={2}>
        <path d="M12 21c0-6 3-9 8-10-1 6-3.5 9-8 10Z" />
        <path d="M12 21C12 15 9 12 4 11c1 6 3.5 9 8 10Z" />
        <path d="M12 21v-6" />
        <circle cx="12" cy="5" r="2.4" />
      </svg>
    </span>
  );
}

export function BrandLock({
  product = "Surveillance Console",
  inverted,
}: {
  product?: string;
  inverted?: boolean | undefined;
}) {
  return (
    <div className="flex items-center gap-2.5">
      <BrandMark inverted={inverted ?? false} />
      <div className="leading-tight">
        <div className={cn("text-sm font-black tracking-tight", inverted ? "text-white" : "text-slate-100")}>
          CropWatch
        </div>
        <div
          className={cn(
            "text-[10px] font-bold uppercase tracking-[0.14em]",
            inverted ? "text-emerald-400" : "text-slate-400",
          )}
        >
          {product}
        </div>
      </div>
    </div>
  );
}
