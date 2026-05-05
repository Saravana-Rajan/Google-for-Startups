"use client";

import { useState, useMemo } from "react";
import { Boxes, Loader2, Plus, UserPlus } from "lucide-react";
import { toast } from "sonner";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Progress } from "@/components/ui/progress";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import { Tabs, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { ApiStatusBanner } from "@/components/api-status-banner";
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

const statusVariant: Record<
  AssetStatusApi,
  "success" | "info" | "warning" | "secondary"
> = {
  Available: "success",
  Assigned: "info",
  Repair: "warning",
  Retired: "secondary",
};

export default function AssetsPage() {
  const [filter, setFilter] = useState<"all" | "Available" | "Assigned">("all");
  const [search, setSearch] = useState("");

  const assetsQ = useAssets();
  const summaryQ = useAssetSummary();
  const candidatesQ = useCandidates();
  const assign = useAssignAssets();

  const apiUnreachable =
    (assetsQ.error instanceof ApiError && (assetsQ.error.status === 0 || assetsQ.error.status >= 500)) ||
    (summaryQ.error instanceof ApiError && (summaryQ.error.status === 0 || summaryQ.error.status >= 500));

  const assets: Asset[] =
    assetsQ.data ?? (apiUnreachable ? mockAssetsAsApi() : []);
  const summary =
    summaryQ.data ?? (apiUnreachable ? mockAssetSummaryAsApi() : []);
  const candidates =
    candidatesQ.data ?? (apiUnreachable ? mockCandidatesAsApi() : []);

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
      <ApiStatusBanner show={apiUnreachable} />

      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl md:text-3xl font-bold tracking-tight">
            Asset Inventory
          </h1>
          <p className="text-sm text-muted-foreground mt-1">
            Provisioned and tracked by the Asset Manager agent
          </p>
        </div>
        <Button className="gap-1.5">
          <Plus className="h-4 w-4" /> Add Asset
        </Button>
      </div>

      {/* Stock summary cards */}
      {summaryQ.isLoading && !summaryQ.data ? (
        <div className="flex items-center gap-2 text-sm text-muted-foreground">
          <Loader2 className="h-4 w-4 animate-spin" /> Loading inventory…
        </div>
      ) : (
        <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-5 gap-4">
          {summary.map((s) => {
            const pct = s.total === 0 ? 0 : (s.available / s.total) * 100;
            return (
              <Card key={s.type}>
                <CardHeader className="pb-2 flex-row items-center justify-between space-y-0">
                  <CardTitle className="text-sm font-medium text-muted-foreground">
                    {s.type}s
                  </CardTitle>
                  <Boxes className="h-4 w-4 text-muted-foreground" />
                </CardHeader>
                <CardContent>
                  <div className="flex items-baseline gap-1">
                    <span className="text-2xl font-bold tabular-nums">
                      {s.available}
                    </span>
                    <span className="text-sm text-muted-foreground">
                      / {s.total} avail
                    </span>
                  </div>
                  <Progress value={pct} className="mt-3" />
                </CardContent>
              </Card>
            );
          })}
        </div>
      )}

      {/* Asset table */}
      <Card>
        <CardHeader className="flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
          <CardTitle>All Assets</CardTitle>
          <div className="flex flex-wrap items-center gap-2">
            <Tabs value={filter} onValueChange={(v) => setFilter(v as typeof filter)}>
              <TabsList>
                <TabsTrigger value="all">All</TabsTrigger>
                <TabsTrigger value="Available">Available</TabsTrigger>
                <TabsTrigger value="Assigned">Assigned</TabsTrigger>
              </TabsList>
            </Tabs>
            <Input
              placeholder="Search serial or model…"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              className="w-full sm:w-56"
              aria-label="Search assets"
            />
          </div>
        </CardHeader>
        <CardContent className="p-0">
          <Table>
            <TableHeader>
              <TableRow>
                <TableHead>Type</TableHead>
                <TableHead>Serial</TableHead>
                <TableHead>Brand / Model</TableHead>
                <TableHead>Status</TableHead>
                <TableHead>Assigned To</TableHead>
                <TableHead>Purchased</TableHead>
                <TableHead className="w-[200px] text-right">Action</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {filtered.map((a) => (
                <TableRow key={a.id}>
                  <TableCell>
                    <Badge variant="outline">{a.type}</Badge>
                  </TableCell>
                  <TableCell className="font-mono text-xs">{a.serial}</TableCell>
                  <TableCell className="text-sm">{a.brand_model}</TableCell>
                  <TableCell>
                    <Badge variant={statusVariant[a.status]}>{a.status}</Badge>
                  </TableCell>
                  <TableCell className="text-sm">
                    {a.assigned_to_name ?? (
                      <span className="text-muted-foreground">—</span>
                    )}
                  </TableCell>
                  <TableCell className="text-sm tabular-nums">
                    {a.purchase_date}
                  </TableCell>
                  <TableCell className="text-right">
                    {a.status === "Available" ? (
                      <Select
                        onValueChange={(candidateId) =>
                          onAssign(a.id, candidateId)
                        }
                        disabled={assign.isPending}
                      >
                        <SelectTrigger
                          className="h-8 ml-auto w-[180px] text-xs"
                          aria-label={`Assign ${a.brand_model}`}
                        >
                          <span className="inline-flex items-center gap-1.5">
                            <UserPlus className="h-3.5 w-3.5" />
                            <SelectValue placeholder="Assign to…" />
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
                    ) : (
                      <span className="text-xs text-muted-foreground">—</span>
                    )}
                  </TableCell>
                </TableRow>
              ))}
              {filtered.length === 0 && (
                <TableRow>
                  <TableCell
                    colSpan={7}
                    className="text-center py-12 text-sm text-muted-foreground"
                  >
                    No assets match your filters.
                  </TableCell>
                </TableRow>
              )}
            </TableBody>
          </Table>
        </CardContent>
      </Card>
    </div>
  );
}
