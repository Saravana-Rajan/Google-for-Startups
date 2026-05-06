/**
 * @fileoverview Agent observability — the unique-to-HireJays page judges will
 * love. Shows all 15 agents, their status, tasks-today and last action; a
 * real-time event stream from all agents (auto-streaming via setInterval);
 * and a visual A2A communication graph (15 nodes, edges light up when agents
 * "talk" to each other, all driven from mock seed data for now).
 */
"use client";

import * as React from "react";
import { motion, AnimatePresence } from "framer-motion";
import { Activity, Zap, Sparkles, Clock } from "lucide-react";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { AgentAvatar } from "@/components/agent-avatar";
import {
  allAgents, liveEventTemplates, seedAgentEvents, agentColors,
  type AgentEvent, type AgentName, type AgentStatus,
} from "@/lib/mock-data";
import { cn } from "@/lib/utils";

const statusBadge = (s: AgentStatus) => {
  if (s === "online") return <Badge variant="success" className="text-[10px]">● Online</Badge>;
  if (s === "processing") return <Badge variant="info" className="text-[10px]">● Processing</Badge>;
  return <Badge variant="secondary" className="text-[10px]">● Idle</Badge>;
};

export default function AgentsPage() {
  // Streaming events — same generator pattern as the dashboard.
  const [events, setEvents] = React.useState<AgentEvent[]>(seedAgentEvents);
  const [activeEdge, setActiveEdge] = React.useState<{ from: AgentName; to: AgentName } | null>(null);

  React.useEffect(() => {
    const interval = setInterval(() => {
      const t = liveEventTemplates[Math.floor(Math.random() * liveEventTemplates.length)];
      const ev: AgentEvent = {
        id: `live-${Date.now()}`,
        agent: t.agent, to: t.to, message: t.message, ts: "Just now",
      };
      setEvents((prev) => [ev, ...prev.slice(0, 14)]);
      if (t.to) {
        setActiveEdge({ from: t.agent, to: t.to });
        setTimeout(() => setActiveEdge(null), 2200);
      }
    }, 3500);
    return () => clearInterval(interval);
  }, []);

  return (
    <div className="space-y-6 animate-fade-in">
      <div className="flex flex-col sm:flex-row sm:items-end sm:justify-between gap-3">
        <div>
          <h1 className="font-display text-2xl md:text-3xl font-bold tracking-tightest">
            Agent console
          </h1>
          <p className="text-sm text-muted-foreground mt-1">
            15 agents collaborating in real-time — observe, audit, debug.
          </p>
        </div>
        <div className="flex items-center gap-3 text-xs text-muted-foreground">
          <span className="inline-flex items-center gap-1.5">
            <span className="relative flex h-2 w-2">
              <span className="absolute inset-0 rounded-full bg-emerald-500 brand-ping" />
              <span className="relative h-2 w-2 rounded-full bg-emerald-500" />
            </span>
            All systems operational
          </span>
          <Badge variant="outline" className="gap-1">
            <Zap className="h-3 w-3" /> A2A protocol live
          </Badge>
        </div>
      </div>

      {/* Live event stream */}
      <Card>
        <CardHeader className="pb-3">
          <div className="flex items-center justify-between">
            <div>
              <CardTitle className="text-base flex items-center gap-2">
                Live event stream
                <span className="relative flex h-2 w-2">
                  <span className="absolute inset-0 rounded-full bg-emerald-500 brand-ping" />
                  <span className="relative h-2 w-2 rounded-full bg-emerald-500" />
                </span>
              </CardTitle>
              <p className="text-xs text-muted-foreground mt-0.5">
                Most recent first · streaming
              </p>
            </div>
          </div>
        </CardHeader>
        <CardContent>
          <ol className="space-y-2 max-h-[300px] overflow-auto">
            <AnimatePresence initial={false}>
              {events.map((e) => (
                <motion.li
                  key={e.id}
                  layout
                  initial={{ opacity: 0, y: -6, height: 0 }}
                  animate={{ opacity: 1, y: 0, height: "auto" }}
                  exit={{ opacity: 0, height: 0 }}
                  transition={{ duration: 0.26 }}
                  className="flex items-start gap-2.5 rounded-md px-2 py-1.5 -mx-2 hover:bg-muted/30 transition-colors"
                >
                  <AgentAvatar name={e.agent} size="sm" />
                  <div className="min-w-0 flex-1">
                    <div className="flex items-baseline justify-between gap-2">
                      <span className="text-[11px] font-semibold uppercase tracking-wide">
                        {e.agent}
                        {e.to && (
                          <>
                            {" "}<span className="text-muted-foreground">→</span>{" "}
                            <span className="text-muted-foreground">{e.to}</span>
                          </>
                        )}
                      </span>
                      <span className="text-[10px] text-muted-foreground tabular-nums shrink-0">{e.ts}</span>
                    </div>
                    <p className="text-[13px] leading-snug text-foreground/90 mt-0.5">{e.message}</p>
                  </div>
                </motion.li>
              ))}
            </AnimatePresence>
          </ol>
        </CardContent>
      </Card>

      {/* Agent grid */}
      <div>
        <div className="flex items-center justify-between mb-3">
          <h2 className="font-display text-base font-semibold">All agents · {allAgents.length}</h2>
          <span className="text-xs text-muted-foreground tabular-nums">
            {allAgents.reduce((sum, a) => sum + a.tasksToday, 0)} tasks today
          </span>
        </div>
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-3">
          {allAgents.map((a, i) => (
            <motion.div
              key={a.name}
              initial={{ opacity: 0, y: 6 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.26, delay: Math.min(i, 12) * 0.03 }}
            >
              <Card className="h-full border-border/70 hover:border-border hover:-translate-y-0.5 transition-all">
                <CardContent className="p-4">
                  <div className="flex items-start justify-between gap-2 mb-3">
                    <div className="flex items-start gap-2.5 min-w-0">
                      <AgentAvatar name={a.name} size="md" />
                      <div className="min-w-0">
                        <div className="text-sm font-semibold truncate">{a.name}</div>
                        <div className="text-[10px] text-muted-foreground uppercase tracking-wider">
                          {a.category}
                        </div>
                      </div>
                    </div>
                    {statusBadge(a.status)}
                  </div>
                  <div className="grid grid-cols-2 gap-2 text-[11px]">
                    <div className="rounded-md bg-muted/40 px-2 py-1.5">
                      <div className="text-muted-foreground inline-flex items-center gap-1">
                        <Activity className="h-3 w-3" /> Today
                      </div>
                      <div className="font-semibold tabular-nums">{a.tasksToday}</div>
                    </div>
                    <div className="rounded-md bg-muted/40 px-2 py-1.5">
                      <div className="text-muted-foreground inline-flex items-center gap-1">
                        <Clock className="h-3 w-3" /> Avg latency
                      </div>
                      <div className="font-semibold tabular-nums">{a.avgLatencyMs} ms</div>
                    </div>
                  </div>
                  <div className="mt-3 text-[11px] text-muted-foreground border-t border-border/70 pt-2">
                    <div className="text-[10px] uppercase tracking-wider mb-0.5">Last action</div>
                    <p className="text-foreground/80 line-clamp-2 leading-snug">{a.lastAction}</p>
                    <div className="text-[10px] text-muted-foreground mt-1 tabular-nums">{a.lastActionAt}</div>
                  </div>
                  <div className="flex justify-end mt-2">
                    <Button variant="ghost" size="sm" className="h-6 px-2 text-[11px]">
                      View logs →
                    </Button>
                  </div>
                </CardContent>
              </Card>
            </motion.div>
          ))}
        </div>
      </div>

      {/* A2A graph */}
      <Card>
        <CardHeader className="pb-3">
          <div className="flex items-center justify-between">
            <div>
              <CardTitle className="text-base flex items-center gap-2">
                Agent-to-agent communication
                <Sparkles className="h-3.5 w-3.5 text-primary" />
              </CardTitle>
              <p className="text-xs text-muted-foreground mt-0.5">
                Live A2A protocol — edges light up when agents hand off work
              </p>
            </div>
          </div>
        </CardHeader>
        <CardContent>
          <AgentGraph activeEdge={activeEdge} />
        </CardContent>
      </Card>
    </div>
  );
}

// ---------------------------------------------------------------------------
// SVG-based agent communication graph
// ---------------------------------------------------------------------------
function AgentGraph({ activeEdge }: { activeEdge: { from: AgentName; to: AgentName } | null }) {
  // Layout: HireJays in center, 14 satellites in a ring.
  const W = 720;
  const H = 420;
  const cx = W / 2;
  const cy = H / 2;
  const R = 170;
  const center = allAgents[0]; // HireJays
  const ring = allAgents.slice(1);

  const ringPositions = ring.map((_, i) => {
    const angle = (i / ring.length) * Math.PI * 2 - Math.PI / 2;
    return { x: cx + Math.cos(angle) * R, y: cy + Math.sin(angle) * R };
  });

  const isActive = (a: AgentName, b: AgentName) =>
    activeEdge && (
      (activeEdge.from === a && activeEdge.to === b) ||
      (activeEdge.from === b && activeEdge.to === a)
    );

  // Map agent name to a Tailwind class color (extract hex via mapping).
  const colorFor = (name: AgentName): string => {
    const cls = agentColors[name] ?? "bg-stone-500";
    // Crude tailwind→hex map for the dot fills used in the graph.
    const map: Record<string, string> = {
      "bg-indigo-500": "#6366f1", "bg-sky-500": "#0ea5e9", "bg-violet-500": "#8b5cf6",
      "bg-fuchsia-500": "#d946ef", "bg-rose-500": "#f43f5e", "bg-emerald-500": "#10b981",
      "bg-cyan-500": "#06b6d4", "bg-pink-500": "#ec4899", "bg-amber-500": "#f59e0b",
      "bg-lime-500": "#84cc16", "bg-orange-500": "#f97316", "bg-teal-500": "#14b8a6",
      "bg-blue-500": "#3b82f6", "bg-purple-500": "#a855f7", "bg-slate-500": "#64748b",
      "bg-stone-500": "#78716c",
    };
    return map[cls] ?? "#64748b";
  };

  return (
    <div className="relative w-full overflow-x-auto">
      <svg viewBox={`0 0 ${W} ${H}`} className="w-full h-auto" role="img" aria-label="Agent communication graph">
        <defs>
          <radialGradient id="bgGlow" cx="50%" cy="50%" r="50%">
            <stop offset="0%" stopColor="hsl(var(--primary) / 0.08)" />
            <stop offset="100%" stopColor="transparent" />
          </radialGradient>
          <filter id="dotGlow" x="-50%" y="-50%" width="200%" height="200%">
            <feGaussianBlur stdDeviation="3" result="blur" />
            <feMerge>
              <feMergeNode in="blur" />
              <feMergeNode in="SourceGraphic" />
            </feMerge>
          </filter>
        </defs>
        {/* Background glow */}
        <circle cx={cx} cy={cy} r={R + 60} fill="url(#bgGlow)" />

        {/* Edges (HireJays ↔ everyone, plus a few cross-connections) */}
        {ringPositions.map((p, i) => {
          const ringAgent = ring[i].name;
          const active = isActive(center.name, ringAgent);
          return (
            <line
              key={`e-center-${i}`}
              x1={cx} y1={cy} x2={p.x} y2={p.y}
              stroke={active ? "hsl(var(--primary))" : "hsl(var(--border))"}
              strokeWidth={active ? 2 : 1}
              strokeOpacity={active ? 0.9 : 0.35}
            >
              {active && (
                <animate attributeName="stroke-opacity" values="0.4;1;0.4" dur="0.9s" repeatCount="indefinite" />
              )}
            </line>
          );
        })}
        {/* Cross connections (a few static ones for graph density) */}
        {[
          [1, 4], [2, 5], [3, 6], [5, 11], [6, 9], [7, 12], [8, 13],
        ].map(([a, b], i) => {
          const pa = ringPositions[a]; const pb = ringPositions[b];
          const ringA = ring[a].name; const ringB = ring[b].name;
          const active = isActive(ringA, ringB);
          return (
            <line
              key={`e-cross-${i}`}
              x1={pa.x} y1={pa.y} x2={pb.x} y2={pb.y}
              stroke={active ? "hsl(var(--primary))" : "hsl(var(--border))"}
              strokeWidth={active ? 2 : 0.7}
              strokeOpacity={active ? 0.9 : 0.18}
              strokeDasharray={active ? "0" : "3 3"}
            >
              {active && (
                <animate attributeName="stroke-opacity" values="0.4;1;0.4" dur="0.9s" repeatCount="indefinite" />
              )}
            </line>
          );
        })}

        {/* Center node (HireJays) */}
        <g transform={`translate(${cx}, ${cy})`}>
          <circle r="28" fill={colorFor(center.name)} filter="url(#dotGlow)" />
          <circle r="32" fill="none" stroke={colorFor(center.name)} strokeOpacity="0.4" strokeWidth="1">
            <animate attributeName="r" values="28;38;28" dur="3s" repeatCount="indefinite" />
            <animate attributeName="stroke-opacity" values="0.6;0;0.6" dur="3s" repeatCount="indefinite" />
          </circle>
          <text textAnchor="middle" dy="4" fontSize="11" fontWeight="700" fill="white">
            HJ
          </text>
        </g>

        {/* Ring nodes */}
        {ringPositions.map((p, i) => {
          const a = ring[i];
          const active = activeEdge && (activeEdge.from === a.name || activeEdge.to === a.name);
          return (
            <g key={a.name} transform={`translate(${p.x}, ${p.y})`}>
              <circle r={active ? "18" : "15"} fill={colorFor(a.name)} filter={active ? "url(#dotGlow)" : undefined} />
              <text textAnchor="middle" dy="4" fontSize="9" fontWeight="700" fill="white">
                {(a.name.match(/\b\w/g) ?? []).slice(0, 2).join("")}
              </text>
              <text
                textAnchor="middle" y={p.y > cy ? 32 : -22} fontSize="10"
                fill="hsl(var(--muted-foreground))"
                fontWeight="500"
              >
                {a.name}
              </text>
            </g>
          );
        })}
      </svg>
      <div className="mt-3 text-[11px] text-muted-foreground text-center">
        {activeEdge ? (
          <span className="inline-flex items-center gap-1">
            <span className="relative flex h-2 w-2">
              <span className="absolute inset-0 rounded-full bg-emerald-500 brand-ping" />
              <span className="relative h-2 w-2 rounded-full bg-emerald-500" />
            </span>
            {activeEdge.from} → {activeEdge.to} (handing off…)
          </span>
        ) : (
          <span>Watching for handoffs…</span>
        )}
      </div>
    </div>
  );
}
