/**
 * @fileoverview Agent avatar — small colored disc with the agent's initial(s).
 * The colour is keyed off the agent name (see `agentColors` in mock-data) and
 * the disc gets a 1px ring matching the colour for a more "designed" feel than
 * a flat circle. Hover surfaces a Radix tooltip with the agent's role.
 */
"use client";

import { Avatar, AvatarFallback } from "@/components/ui/avatar";
import { Tooltip, TooltipContent, TooltipTrigger } from "@/components/ui/tooltip";
import { cn, initials } from "@/lib/utils";
import { agentColors, type AgentName } from "@/lib/mock-data";

interface AgentAvatarProps {
  name: AgentName | string;
  size?: "xs" | "sm" | "md";
  showLabel?: boolean;
  className?: string;
  /** Optional override for the tooltip content. */
  tooltip?: string;
}

const sizeClasses = {
  xs: "h-6 w-6 text-[9px]",
  sm: "h-7 w-7 text-[10px]",
  md: "h-9 w-9 text-xs",
} as const;

export function AgentAvatar({
  name,
  size = "sm",
  showLabel = false,
  className,
  tooltip,
}: AgentAvatarProps) {
  const sizeCls = sizeClasses[size];
  const color =
    (agentColors as Record<string, string>)[name] ?? "bg-stone-500 dark:bg-stone-600";

  const node = (
    <span className={cn("inline-flex items-center gap-2", className)}>
      <Avatar className={cn(sizeCls, "ring-2 ring-background shadow-soft")}>
        <AvatarFallback
          className={cn(
            "text-white font-semibold tracking-tight",
            color,
          )}
        >
          {initials(name)}
        </AvatarFallback>
      </Avatar>
      {showLabel && <span className="text-xs font-medium">{name}</span>}
    </span>
  );

  if (!tooltip && !showLabel) {
    return (
      <Tooltip>
        <TooltipTrigger asChild>{node}</TooltipTrigger>
        <TooltipContent side="top" sideOffset={4}>
          <span className="text-xs font-medium">{name}</span>
        </TooltipContent>
      </Tooltip>
    );
  }

  if (tooltip) {
    return (
      <Tooltip>
        <TooltipTrigger asChild>{node}</TooltipTrigger>
        <TooltipContent side="top" sideOffset={4}>
          <span className="text-xs">{tooltip}</span>
        </TooltipContent>
      </Tooltip>
    );
  }

  return node;
}
