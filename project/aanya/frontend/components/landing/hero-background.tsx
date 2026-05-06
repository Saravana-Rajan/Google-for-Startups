/**
 * @fileoverview Hero background — Figma-restrained.
 *
 * Previous version had three multi-color drifting orbs + conic gradient mesh
 * which read as "AI-generated wallpaper". Replaced with a single calm
 * brand-tinted wash + a tight 32px grid that fades out radially. This matches
 * the Figma design system aesthetic: quiet surface, content does the work.
 */
"use client";

export function HeroBackground() {
  return (
    <div aria-hidden className="pointer-events-none absolute inset-0 -z-10 overflow-hidden">
      {/* Tight 32px grid — fades to nothing in a soft ellipse so it never
          competes with the headline. */}
      <div className="absolute inset-0 bg-grid opacity-[0.45] [mask-image:radial-gradient(ellipse_60%_55%_at_50%_30%,black,transparent_75%)]" />

      {/* Single brand-tinted wash from the top-right — Figma-style "soft
          accent corner" that signals brand without spectacle. */}
      <div className="absolute -top-[20%] right-[-15%] h-[680px] w-[680px] rounded-full bg-[radial-gradient(circle,hsl(var(--primary)/0.12),transparent_65%)] blur-3xl" />

      {/* Cool secondary wash bottom-left for tonal balance. */}
      <div className="absolute bottom-[-30%] left-[-10%] h-[520px] w-[520px] rounded-full bg-[radial-gradient(circle,hsl(var(--primary)/0.06),transparent_70%)] blur-3xl" />
    </div>
  );
}
