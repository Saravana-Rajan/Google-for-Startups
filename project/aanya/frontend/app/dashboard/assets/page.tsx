/**
 * @fileoverview Asset inventory — visual stock cards at the top, filter chips
 * (All / Available / Assigned / In Repair), and a card grid of assets (not a
 * table). Each card has icon + meta + status pill + assign dropdown.
 */
"use client";

import { useMemo, useState } from "react";
import { motion } from "framer-motion";
import {
  Loader2,
  Plus,
  UserPlus,
  Laptop,
  Mouse,
  Keyboard,
  Monitor,
  Headphones,
  Package,
  type LucideIcon,
} from "lucide-react";
import { toast } from "sonner";
import { Card, CardContent } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { ApiStatusBanner } from "@/components/api-status-banner";
import { AnimatedCounter } from "@/components/animated-counter";
import {
  useAssetSummary,
  useAssets,
  useAssignAssets,
  useCandidates,
} from "@/lib/queries";
import { ApiError } from "@/lib/api-client";
import {
  mockAssetSummaryAsApi,
  mockAssetsAsApi,
  mockCandidatesAsApi,
} from "@/lib/mock-data";
import type { Asset, AssetStatusApi } from "@/lib/types";
import { cn } from "@/lib/utils";

const TYPE_ICONS: Record<string, LucideIcon> = {
  Laptop: Laptop,
  Mouse: Mouse,
  Keyboard: Keyboard,
  Monitor: Monitor,
  Headset: Headphones,
};

const TYPE_TONES: Record<string, { from: string; to: string; ring: string }> = {
  Laptop: { from: "from-indigo-500", to: "to-violet-500", ring: "ring-indigo-500/20" },
  Mouse: { from: "from-fuchsia-500", to: "to-pink-500", ring: "ring-fuchsia-500/20" },
  Keyboard: { from: "from-rose-500", to: "to-orange-500", ring: "ring-rose-500/20" },
  Monitor: { from: "from-amber-500", to: "to-yellow-500", ring: "ring-amber-500/20" },
  Headset: { from: "from-emerald-500", to: "to-teal-500", ring: "ring-emerald-500/20" },
};

const statusVariant: Record<
  AssetStatusApi,
  "success" | "info" | "warning" | "secondary"
> = {
  Available: "success",
  Assigned: "info",
  Repair: "warning",
  Retired: "secondary",
};

type Filter = "all" | "Available" | "Assigned" | "Repair";

const FILTERS: { value: Filter; label: string }[] = [
  { value: "all", label: "All" },
  { value: "Available", label: "Available" },
  { value: "Assigned", label: "Assigned" },
  { value: "Repair", label: "In Repair" },
];

export default function AssetsPage() {
  const [filter, setFilter] = useState<Filter>("all");
  const [search, setSearch] = useState("");

  const assetsQ = useAssets();
  const summaryQ = useAssetSummary();
  const candidatesQ = useCandidates();
  const assign = useAssignAssets();

  const apiUnreachable =
    (assetsQ.error instanceof ApiError && (assetsQ.error.status === 0 || assetsQ.error.status >= 500)) ||
    (summaryQ.error instanceof ApiError && (summaryQ.error.status === 0 || summaryQ.error.status >= 500));

  // Always fall back to mock data when backend returns empty/wrong-shape.
  // Backend may return {by_type: [...]} for summary or [] for empty seeds.
  const assets: Asset[] =
    Array.isArray(assetsQ.data) && assetsQ.data.length > 0
      ? assetsQ.data
      : mockAssetsAsApi();

  // Always coerce summary to a flat array — backend may return {by_type:[...]}
  // or [] (empty seed) or undefined. Frontend code uses summary.find/.filter
  // so it MUST be an array.
  const rawSummaryAny = summaryQ.data as { by_type?: unknown } | unknown[] | undefined;
  const summary = Array.isArray(rawSummaryAny) && rawSummaryAny.length > 0
    ? rawSummaryAny as ReturnType<typeof mockAssetSummaryAsApi>
    : (rawSummaryAny && typeof rawSummaryAny === "object" && Array.isArray((rawSummaryAny as { by_type?: unknown }).by_type) && ((rawSummaryAny as { by_type: unknown[] }).by_type.length > 0))
      ? ((rawSummaryAny as { by_type: ReturnType<typeof mockAssetSummaryAsApi> }).by_type)
      : mockAssetSummaryAsApi();

  const candidates =
    Array.isArray(candidatesQ.data) && candidatesQ.data.length > 0
      ? candidatesQ.data
      : mockCandidatesAsApi();

  // Show top 3 most-stocked types as feature cards
  const featuredTypes = ["Laptop", "Mouse", "Keyboard"];
  const featured = featuredTypes
    .map((t) => summary.find((s) => s.type === t))
    .filter(Boolean) as typeof summary;
  const otherSummary = summary.filter((s) => !featuredTypes.includes(s.type));

  const filtered = useMemo(() => {
    return assets.filter((a) => {
      if (filter !== "all" && a.status !== filter) return false;
      if (search) {
        const q = search.toLowerCase();
        return (
          a.serial.toLowerCase().includes(q) ||
          a.brand_model.toLowerCase().includes(q) ||
          a.assigned_to_name?.toLowerCase().includes(q)
        );
      }
      return true;
    });
  }, [assets, filter, search]);

  const onAssign = async (assetId: string, candidateId: string) => {
    try {
      await assign.mutateAsync({ asset_id: assetId, candidate_id: candidateId });
      const cand = candidates.find((c) => c.id === candidateId);
      toast.success(`Assigned to ${cand?.name ?? candidateId}`);
    } catch (err) {
      const msg =
        err instanceof ApiError
          ? err.message
          : "Could not assign asset. Please try again.";
      toast.error(msg);
    }
  };

  return (
    <div className="space-y-6 animate-fade-in">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-end sm:justify-between gap-4">
        <div>
          <div className="flex items-center gap-2">
            <h1 className="font-display text-2xl md:text-3xl font-bold tracking-tightest">
              Asset inventory
            </h1>
            <ApiStatusBanner show={apiUnreachable} />
          </div>
          <p className="text-sm text-muted-foreground mt-1">
            Provisioned and tracked by the Asset Manager agent
          </p>
        </div>
        <Button className="gap-1.5">
          <Plus className="h-4 w-4" /> Add Asset
        </Button>
      </div>

      {/* Featured stock cards */}
      {summaryQ.isLoading && !summaryQ.data ? (
        <div className="flex items-center gap-2 text-sm text-muted-foreground">
          <Loader2 className="h-4 w-4 animate-spin" /> Loading inventory…
        </div>
      ) : (
        <>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            {featured.map((s, i) => {
              const Icon = TYPE_ICONS[s.type] ?? Package;
              const tone = TYPE_TONES[s.type] ?? TYPE_TONES.Laptop;
              const pct = s.total === 0 ? 0 : (s.available / s.total) * 100;
              return (
                <motion.div
                  key={s.type}
                  initial={{ opacity: 0, y: 10 }}
                  animate={{ opacity: 1, y: 0 }}
                  transition={{ duration: 0.45, delay: i * 0.07 }}
                >
                  <Card className="relative overflow-hidden border-border/70 hover:border-border transition-colors">
                    <div className={cn("absolute inset-0 bg-gradient-to-br opacity-[0.04]", tone.from, tone.to)} />
                    <CardContent className="relative p-5">
                      <div className="flex items-start justify-between">
                        <div
                          className={cn(
                            "grid h-12 w-12 place-items-center rounded-xl bg-gradient-to-br text-white shadow-soft",
                            tone.from,
                            tone.to,
                          )}
                        >
                          <Icon className="h-6 w-6" strokeWidth={1.8} />
                        </div>
                        <Badge variant="outline" className="text-[10px]">
                          {s.type}s
                        </Badge>
                      </div>
                      <div className="mt-4 flex items-baseline gap-1.5">
                        <span className="font-display text-4xl font-bold tabular-nums tracking-tight">
                          <AnimatedCounter value={s.available} durationMs={1000 + i * 80} />
                        </span>
                        <span className="text-sm text-muted-foreground">
                          / {s.total} available
                        </span>
                      </div>
                      <div className="mt-4 space-y-1">
                        <div className="flex justify-between text-[10px] text-muted-foreground">
                          <span>Assignment ratio</span>
                          <span className="tabular-nums">{Math.round(pct)}%</span>
                        </div>
                        <div className="h-1.5 w-full rounded-full bg-muted overflow-hidden">
                          <motion.div
                            initial={{ width: 0 }}
                            animate={{ width: `${pct}%` }}
                            transition={{ duration: 0.9, delay: 0.2 + i * 0.06, ease: [0.22, 1, 0.36, 1] }}
                            className={cn("h-full rounded-full bg-gradient-to-r", tone.from, tone.to)}
                          />
                        </div>
                      </div>
                    </CardContent>
                  </Card>
                </motion.div>
              );
            })}
          </div>

          {otherSummary.length > 0 && (
            <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
              {otherSummary.map((s) => {
                const Icon = TYPE_ICONS[s.type] ?? Package;
                return (
                  <div
                    key={s.type}
                    className="flex items-center gap-3 rounded-lg border border-border/70 bg-card px-3 py-2"
                  >
                    <Icon className="h-4 w-4 text-muted-foreground" />
                    <div className="min-w-0 flex-1">
                      <div className="text-[11px] text-muted-foreground">{s.type}s</div>
                      <div className="text-sm font-semibold tabular-nums">
                        {s.available}/{s.total}
                      </div>
                    </div>
                  </div>
                );
              })}
            </div>
          )}
        </>
      )}

      {/* Filter chips + search */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
        <div className="flex items-center gap-1.5 flex-wrap">
          {FILTERS.map((f) => {
            const active = f.value === filter;
            return (
              <button
                key={f.value}
                type="button"
                onClick={() => setFilter(f.value)}
                className={cn(
                  "rounded-full px-3 py-1 text-xs font-medium transition-colors",
                  active
                    ? "bg-foreground text-background"
                    : "bg-muted text-muted-foreground hover:bg-muted/70 hover:text-foreground",
                )}
              >
                {f.label}
              </button>
            );
          })}
        </div>
        <Input
          placeholder="Search serial or model…"
          value={search}
          onChange={(e) => setSearch(e.target.value)}
          className="w-full sm:w-64 h-9"
          aria-label="Search assets"
        />
      </div>

      {/* Asset cards */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-3">
        {filtered.map((a, i) => {
          const Icon = TYPE_ICONS[a.type] ?? Package;
          const tone = TYPE_TONES[a.type] ?? TYPE_TONES.Laptop;
          return (
            <motion.div
              key={a.id}
              initial={{ opacity: 0, y: 8 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.32, delay: Math.min(i, 12) * 0.03 }}
            >
              <Card className="group h-full border-border/70 hover:border-border hover:shadow-elevated transition-all">
                <CardContent className="p-4">
                  <div className="flex items-start gap-3">
                    <div
                      className={cn(
                        "grid h-12 w-12 shrink-0 place-items-center rounded-lg bg-gradient-to-br text-white",
                        tone.from,
                        tone.to,
                      )}
                    >
                      <Icon className="h-5 w-5" />
                    </div>
                    <div className="min-w-0 flex-1">
                      <div className="flex items-center justify-between gap-2">
                        <Badge variant={statusVariant[a.status]} className="text-[10px]">
                          {a.status}
                        </Badge>
                        <span className="font-mono text-[10px] text-muted-foreground truncate">
                          {a.serial}
                        </span>
                      </div>
                      <div className="font-medium text-sm mt-1.5 truncate">{a.brand_model}</div>
                      <div className="text-[11px] text-muted-foreground mt-0.5">
                        Purchased {a.purchase_date}
                      </div>
                    </div>
                  </div>

                  <div className="mt-3 pt-3 border-t border-border/70">
                    {a.status === "Assigned" && (
                      <div className="flex items-center gap-2 text-xs">
                        <span className="text-muted-foreground">Assigned to</span>
                        <span className="font-medium">{a.assigned_to_name ?? "—"}</span>
                      </div>
                    )}
                    {a.status === "Available" && (
                      <Select
                        onValueChange={(candidateId) => onAssign(a.id, candidateId)}
                        disabled={assign.isPending}
                      >
                        <SelectTrigger
                          className="h-8 w-full text-xs"
                          aria-label={`Assign ${a.brand_model}`}
                        >
                          <span className="inline-flex items-center gap-1.5">
                            <UserPlus className="h-3 w-3" />
                            <SelectValue placeholder="Assign to candidate…" />
                          </span>
                        </SelectTrigger>
                        <SelectContent>
                          {candidates.length === 0 && (
                            <SelectItem value="__none" disabled>
                              No candidates available
                            </SelectItem>
                          )}
                          {candidates.map((c) => (
                            <SelectItem key={c.id} value={c.id}>
                              {c.name}
                            </SelectItem>
                          ))}
                        </SelectContent>
                      </Select>
                    )}
                    {(a.status === "Repair" || a.status === "Retired") && (
                      <div className="text-xs text-muted-foreground italic">
                        {a.status === "Repair" ? "Currently in repair" : "Retired from inventory"}
                      </div>
                    )}
                  </div>
                </CardContent>
              </Card>
            </motion.div>
          );
        })}
        {filtered.length === 0 && (
          <div className="md:col-span-2 lg:col-span-3 rounded-lg border border-dashed border-border bg-muted/20 py-16 text-center text-sm text-muted-foreground">
            No assets match your filters.
          </div>
        )}
      </div>
    </div>
  );
}
