import { Avatar, AvatarFallback } from "@/components/ui/avatar";
import { cn, initials } from "@/lib/utils";
import { agentColors, type AgentName } from "@/lib/mock-data";

interface AgentAvatarProps {
  name: AgentName;
  size?: "sm" | "md";
  showLabel?: boolean;
  className?: string;
}

export function AgentAvatar({ name, size = "sm", showLabel = false, className }: AgentAvatarProps) {
  const sizeCls = size === "sm" ? "h-7 w-7 text-[10px]" : "h-9 w-9 text-xs";
  const color = agentColors[name] ?? "bg-muted-foreground";

  return (
    <span className={cn("inline-flex items-center gap-2", className)}>
      <Avatar className={sizeCls}>
        <AvatarFallback className={cn("text-white font-semibold", color)}>
          {initials(name)}
        </AvatarFallback>
      </Avatar>
      {showLabel && <span className="text-xs font-medium">{name}</span>}
    </span>
  );
}
