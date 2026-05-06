/**
 * @fileoverview Hiring funnel analytics — conversion funnel, time-in-stage,
 * source quality, pass-rates per round, cheat-flag rates per role, and an
 * agent decision breakdown. All charts are inline SVG to keep the bundle
 * tiny — no external chart lib needed for this density of data.
 */
"use client";

import { motion } from "framer-motion";
import {
  BarChart3, Clock, Award, ShieldAlert, TrendingDown, Sparkles,
} from "lucide-react";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { AgentAvatar } from "@/components/agent-avatar";
import {
  conversionFunnel, timeInStage, sourceQuality, passRatesPerRound,
  cheatStatsByRole, agentDecisionBreakdown,
} from "@/lib/mock-data";
import { cn } from "@/lib/utils";

export default function InsightsPage() {
  return (
    <div className="space-y-6 animate-fade-in">
      {/* Header */}
      <div>
        <h1 className="font-display text-2xl md:text-3xl font-bold tracking-tightest flex items-center gap-2">
          Hiring insights <BarChart3 className="h-6 w-6 text-primary" />
        </h1>
        <p className="text-sm text-muted-foreground mt-1">
          End-to-end funnel analytics across all open jobs · Last 30 days
        </p>
      </div>

      {/* Top KPIs */}
      <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
        <KpiCard label="Funnel conversion" value="2.0%" delta="+0.4%" trend="up" tone="text-emerald-600" />
        <KpiCard label="Avg days-to-hire" value="18d" delta="−3d" trend="down" tone="text-sky-600" />
        <KpiCard label="Cheat-flag rate" value="6.7%" delta="−1.2%" trend="down" tone="text-amber-600" />
        <KpiCard label="Top source" value="Referral" delta="5.5% hire-rate" trend="up" tone="text-primary" />
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
        {/* Conversion funnel */}
        <Card>
          <CardHeader className="pb-3">
            <CardTitle className="text-base flex items-center gap-2">
              Conversion funnel
            </CardTitle>
            <p className="text-xs text-muted-foreground mt-0.5">
              % of candidates remaining at each stage
            </p>
          </CardHeader>
          <CardContent>
            <ol className="space-y-2">
              {conversionFunnel.map((s, i) => (
                <li key={s.stage} className="grid grid-cols-[100px_1fr_72px] items-center gap-3">
                  <span className="text-xs font-medium truncate">{s.stage}</span>
                  <div className="relative h-7 rounded-md bg-muted/60 overflow-hidden">
                    <motion.div
                      initial={{ width: 0 }}
                      animate={{ width: `${s.pct}%` }}
                      transition={{ duration: 0.7, delay: i * 0.05 }}
                      className="h-full rounded-md bg-gradient-to-r from-primary/90 to-primary text-white text-xs font-semibold flex items-center justify-end pr-2 tabular-nums"
                    >
                      {s.value}
                    </motion.div>
                  </div>
                  <span className="text-xs text-muted-foreground tabular-nums text-right">
                    {s.pct.toFixed(1)}%
                  </span>
                </li>
              ))}
            </ol>
          </CardContent>
        </Card>

        {/* Time in stage */}
        <Card>
          <CardHeader className="pb-3">
            <CardTitle className="text-base flex items-center gap-2">
              Avg time in stage <Clock className="h-3.5 w-3.5 text-muted-foreground" />
            </CardTitle>
            <p className="text-xs text-muted-foreground mt-0.5">
              How long candidates dwell at each step
            </p>
          </CardHeader>
          <CardContent>
            <div className="grid grid-cols-7 gap-2 items-end h-[200px]">
              {timeInStage.map((s, i) => {
                const max = Math.max(...timeInStage.map((x) => x.days));
                const h = (s.days / max) * 100;
                return (
                  <div key={s.stage} className="flex flex-col items-center gap-1.5">
                    <span className="text-[10px] font-semibold tabular-nums">{s.days}d</span>
                    <div className="w-full rounded-t-md overflow-hidden bg-muted/40 flex items-end" style={{ height: 160 }}>
                      <motion.div
                        initial={{ height: 0 }}
                        animate={{ height: `${h}%` }}
                        transition={{ duration: 0.6, delay: i * 0.04 }}
                        className="w-full bg-gradient-to-t from-primary/80 to-primary/40 rounded-t-md"
                      />
                    </div>
                    <span className="text-[10px] text-muted-foreground truncate w-full text-center">
                      {s.stage}
                    </span>
                  </div>
                );
              })}
            </div>
          </CardContent>
        </Card>

        {/* Source quality */}
        <Card>
          <CardHeader className="pb-3">
            <CardTitle className="text-base flex items-center gap-2">
              Source quality <Award className="h-3.5 w-3.5 text-muted-foreground" />
            </CardTitle>
            <p className="text-xs text-muted-foreground mt-0.5">
              Hire-rate per channel — referrals dominate
            </p>
          </CardHeader>
          <CardContent>
            <ol className="space-y-3">
              {sourceQuality.map((s, i) => (
                <li key={s.source} className="space-y-1">
                  <div className="flex items-center justify-between text-xs">
                    <span className="font-medium">{s.source}</span>
                    <div className="flex items-center gap-2">
                      <span className="text-muted-foreground tabular-nums">
                        {s.hired}/{s.sourced}
                      </span>
                      <Badge
                        variant={
                          s.quality === "Top" ? "success" :
                          s.quality === "High" ? "info" :
                          s.quality === "Mid" ? "warning" : "secondary"
                        }
                        className="text-[10px]"
                      >
                        {s.hireRate.toFixed(1)}%
                      </Badge>
                    </div>
                  </div>
                  <div className="h-1.5 rounded-full bg-muted overflow-hidden">
                    <motion.div
                      initial={{ width: 0 }}
                      animate={{ width: `${(s.hireRate / 6) * 100}%` }}
                      transition={{ duration: 0.6, delay: i * 0.05 }}
                      className={cn(
                        "h-full rounded-full",
                        s.quality === "Top" ? "bg-emerald-500" :
                        s.quality === "High" ? "bg-sky-500" :
                        s.quality === "Mid" ? "bg-amber-500" : "bg-muted-foreground/40",
                      )}
                    />
                  </div>
                </li>
              ))}
            </ol>
          </CardContent>
        </Card>

        {/* Pass rates per round */}
        <Card>
          <CardHeader className="pb-3">
            <CardTitle className="text-base flex items-center gap-2">
              Pass rates per round
            </CardTitle>
            <p className="text-xs text-muted-foreground mt-0.5">
              How calibrated each round is
            </p>
          </CardHeader>
          <CardContent>
            <ol className="space-y-2.5">
              {passRatesPerRound.map((r, i) => (
                <li key={r.round} className="grid grid-cols-[80px_1fr_80px] items-center gap-3">
                  <span className="text-xs font-medium">{r.round}</span>
                  <div className="relative h-6 rounded-md bg-muted/60 overflow-hidden">
                    <motion.div
                      initial={{ width: 0 }}
                      animate={{ width: `${r.rate}%` }}
                      transition={{ duration: 0.7, delay: i * 0.06 }}
                      className={cn(
                        "h-full rounded-md text-white text-[10px] font-semibold flex items-center justify-end pr-2 tabular-nums",
                        r.rate >= 60 ? "bg-emerald-500" : r.rate >= 50 ? "bg-amber-500" : "bg-rose-500",
                      )}
                    >
                      {r.passed}/{r.attempts}
                    </motion.div>
                  </div>
                  <span className="text-xs text-muted-foreground tabular-nums text-right">{r.rate}%</span>
                </li>
              ))}
            </ol>
          </CardContent>
        </Card>
      </div>

      {/* Cheat flags + agent decisions */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
        <Card>
          <CardHeader className="pb-3">
            <CardTitle className="text-base flex items-center gap-2">
              Cheat-flag rate by role <ShieldAlert className="h-3.5 w-3.5 text-muted-foreground" />
            </CardTitle>
            <p className="text-xs text-muted-foreground mt-0.5">
              ML Engineer roles see the highest tab-switching rate
            </p>
          </CardHeader>
          <CardContent>
            <ol className="space-y-2.5">
              {cheatStatsByRole.map((r, i) => (
                <li key={r.role} className="grid grid-cols-[1fr_120px_60px] items-center gap-3">
                  <span className="text-xs font-medium truncate">{r.role}</span>
                  <div className="relative h-2 rounded-full bg-muted overflow-hidden">
                    <motion.div
                      initial={{ width: 0 }}
                      animate={{ width: `${(r.rate / 16) * 100}%` }}
                      transition={{ duration: 0.6, delay: i * 0.05 }}
                      className={cn(
                        "h-full rounded-full",
                        r.rate >= 10 ? "bg-rose-500" : r.rate >= 5 ? "bg-amber-500" : "bg-emerald-500",
                      )}
                    />
                  </div>
                  <span className="text-xs text-muted-foreground tabular-nums text-right">
                    {r.flagged}/{r.total}
                  </span>
                </li>
              ))}
            </ol>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="pb-3">
            <CardTitle className="text-base flex items-center gap-2">
              Agent decisions
              <Sparkles className="h-3.5 w-3.5 text-primary" />
            </CardTitle>
            <p className="text-xs text-muted-foreground mt-0.5">
              Advance · Hold · Reject — per agent · last 30 days
            </p>
          </CardHeader>
          <CardContent>
            <ul className="space-y-3">
              {agentDecisionBreakdown.map((row, i) => {
                const total = row.advance + row.hold + row.reject;
                return (
                  <motion.li
                    key={row.agent}
                    initial={{ opacity: 0, y: 4 }}
                    animate={{ opacity: 1, y: 0 }}
                    transition={{ duration: 0.26, delay: i * 0.04 }}
                  >
                    <div className="flex items-center justify-between mb-1">
                      <div className="flex items-center gap-2">
                        <AgentAvatar name={row.agent} size="xs" />
                        <span className="text-xs font-medium">{row.agent}</span>
                      </div>
                      <span className="text-[11px] text-muted-foreground tabular-nums">{total} decisions</span>
                    </div>
                    <div className="flex h-3 rounded-md overflow-hidden ring-1 ring-border/40">
                      <div className="bg-emerald-500" style={{ width: `${(row.advance / total) * 100}%` }} title={`Advance: ${row.advance}`} />
                      <div className="bg-amber-500" style={{ width: `${(row.hold / total) * 100}%` }} title={`Hold: ${row.hold}`} />
                      <div className="bg-rose-500" style={{ width: `${(row.reject / total) * 100}%` }} title={`Reject: ${row.reject}`} />
                    </div>
                    <div className="flex justify-between text-[10px] text-muted-foreground mt-0.5 tabular-nums">
                      <span>↑ {row.advance} advance</span>
                      <span>⏸ {row.hold} hold</span>
                      <span>↓ {row.reject} reject</span>
                    </div>
                  </motion.li>
                );
              })}
            </ul>
          </CardContent>
        </Card>
      </div>
    </div>
  );
}

function KpiCard({
  label, value, delta, trend, tone,
}: { label: string; value: string; delta: string; trend: "up" | "down"; tone: string }) {
  const TrendIcon = trend === "up" ? Sparkles : TrendingDown;
  return (
    <Card>
      <CardContent className="p-4">
        <div className="text-[10px] uppercase tracking-wider text-muted-foreground">{label}</div>
        <div className="mt-1 flex items-baseline gap-2">
          <span className="font-display text-2xl font-bold tabular-nums">{value}</span>
          <span className={cn("inline-flex items-center gap-0.5 text-[11px] font-medium tabular-nums", tone)}>
            <TrendIcon className="h-3 w-3" />
            {delta}
          </span>
        </div>
      </CardContent>
    </Card>
  );
}
