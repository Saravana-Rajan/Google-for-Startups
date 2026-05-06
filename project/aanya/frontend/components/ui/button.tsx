/**
 * @fileoverview Button primitive — styled to match Figma node 1146:922 (Button
 * family). Uses the Figma rounded-base radius (12px), Inter font, brand
 * background #1447e6 with brand-strong (#193cb8) hover state, and the shadow-xs
 * elevation token. Variants and sizes preserve the original shadcn API so
 * existing call sites continue to work.
 */
import * as React from "react";
import { Slot } from "@radix-ui/react-slot";
import { cva, type VariantProps } from "class-variance-authority";
import { cn } from "@/lib/utils";

const buttonVariants = cva(
  // Base — Figma uses Inter Semibold/Medium for buttons, 12px radius, shadow-xs
  "inline-flex items-center justify-center gap-2 whitespace-nowrap rounded-base font-medium font-sans transition-all duration-150 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2 disabled:pointer-events-none disabled:opacity-50 [&_svg]:pointer-events-none [&_svg]:size-4 [&_svg]:shrink-0 active:scale-[0.985]",
  {
    variants: {
      variant: {
        // Primary — bg-brand #1447e6 → bg-brand-strong on hover
        default:
          "bg-primary text-primary-foreground shadow-xs hover:bg-[var(--color-bg-brand-strong)]",
        destructive:
          "bg-destructive text-destructive-foreground shadow-xs hover:bg-destructive/90",
        // Outline — uses border-default + bg-secondary-medium hover
        outline:
          "border border-[var(--color-border-default)] bg-background text-heading shadow-xs hover:bg-[var(--color-bg-secondary-medium)] hover:text-foreground",
        // Secondary — Figma bg-neutral-tertiary (#f3f4f6)
        secondary:
          "bg-[var(--color-bg-neutral-tertiary)] text-heading hover:bg-[var(--color-bg-secondary-medium)] border border-[var(--color-border-default)]",
        ghost:
          "text-heading hover:bg-[var(--color-bg-neutral-tertiary)] hover:text-foreground",
        link: "text-fg-brand underline-offset-4 hover:underline",
      },
      size: {
        // Heights mirror Figma button presets at standard text sizes
        default: "h-10 px-4 text-sm",     // 40 high, sm text, 16px x-pad
        sm: "h-8 px-3 text-xs rounded-sm", // 32 high
        lg: "h-12 px-5 text-base",         // 48 high, base text
        icon: "h-10 w-10",
      },
    },
    defaultVariants: { variant: "default", size: "default" },
  }
);

export interface ButtonProps
  extends React.ButtonHTMLAttributes<HTMLButtonElement>,
    VariantProps<typeof buttonVariants> {
  asChild?: boolean;
}

const Button = React.forwardRef<HTMLButtonElement, ButtonProps>(
  ({ className, variant, size, asChild = false, ...props }, ref) => {
    const Comp = asChild ? Slot : "button";
    return (
      <Comp
        className={cn(buttonVariants({ variant, size }), className)}
        ref={ref}
        {...props}
      />
    );
  }
);
Button.displayName = "Button";

export { Button, buttonVariants };
