/**
 * @fileoverview Input primitive — matches Figma node 1146:1473. Uses
 * rounded-base (12px), border-default-medium (#e5e7eb), Figma shadow-xs,
 * Inter sm size with leading-5, and the bg-secondary-medium fill that the
 * Figma input field uses at rest.
 */
import * as React from "react";
import { cn } from "@/lib/utils";

export interface InputProps extends React.InputHTMLAttributes<HTMLInputElement> {}

const Input = React.forwardRef<HTMLInputElement, InputProps>(
  ({ className, type, ...props }, ref) => {
    return (
      <input
        type={type}
        className={cn(
          // h-10 = 40px (Figma input height = py-2.5 + leading-5 + border)
          "flex h-10 w-full rounded-base border border-[var(--color-border-default-medium)] bg-background px-3 py-2.5 text-sm text-heading shadow-xs transition-colors",
          "file:border-0 file:bg-transparent file:text-sm file:font-medium",
          "placeholder:text-body-subtle",
          "focus-visible:outline-none focus-visible:border-[var(--color-border-brand)] focus-visible:ring-2 focus-visible:ring-ring/30",
          "disabled:cursor-not-allowed disabled:opacity-50 disabled:bg-[var(--color-bg-secondary-medium)]",
          className
        )}
        ref={ref}
        {...props}
      />
    );
  }
);
Input.displayName = "Input";

export { Input };
