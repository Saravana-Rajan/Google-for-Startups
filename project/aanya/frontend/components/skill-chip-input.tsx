"use client";

import * as React from "react";
import { X } from "lucide-react";
import { cn } from "@/lib/utils";

export interface SkillChipInputProps {
  /** Current chip values (controlled). */
  value: string[];
  /** Called whenever the chip list changes. */
  onChange: (next: string[]) => void;
  /** Placeholder shown inside the inline text input. */
  placeholder?: string;
  /** Optional id used for the underlying input (so a <label> can target it). */
  id?: string;
  /** Forwarded aria-describedby (e.g. form helper text id). */
  "aria-describedby"?: string;
  /** Called on blur of the inner input — needed so RHF can mark the field touched. */
  onBlur?: () => void;
  /** Disable chip add / remove. */
  disabled?: boolean;
  /** Suggested chips shown as tappable shortcuts beneath the input. */
  suggestions?: string[];
  /** Whether duplicate chips are allowed (default: false, dedupes case-insensitively). */
  allowDuplicates?: boolean;
  /** Maximum number of chips. */
  max?: number;
  className?: string;
}

/**
 * `<SkillChipInput />` — type a value and press Enter (or comma) to add it
 * as a chip. Backspace on an empty input removes the last chip.
 *
 * Accessibility:
 *  - Each chip has its own remove button with aria-label.
 *  - The input gets aria-describedby + aria-invalid forwarded when used with
 *    react-hook-form's `<FormControl>`.
 */
export const SkillChipInput = React.forwardRef<
  HTMLInputElement,
  SkillChipInputProps
>(function SkillChipInput(
  {
    value,
    onChange,
    placeholder = "Type a skill and press Enter…",
    id,
    onBlur,
    disabled,
    suggestions,
    allowDuplicates = false,
    max,
    className,
    ...rest
  },
  ref
) {
  const [draft, setDraft] = React.useState("");

  const tryAdd = (raw: string) => {
    const cleaned = raw.trim().replace(/^,+|,+$/g, "").trim();
    if (!cleaned) return;
    if (max !== undefined && value.length >= max) return;
    if (
      !allowDuplicates &&
      value.some((v) => v.toLowerCase() === cleaned.toLowerCase())
    ) {
      setDraft("");
      return;
    }
    onChange([...value, cleaned]);
    setDraft("");
  };

  const removeAt = (idx: number) => {
    const next = value.slice();
    next.splice(idx, 1);
    onChange(next);
  };

  const onKeyDown = (e: React.KeyboardEvent<HTMLInputElement>) => {
    if (e.key === "Enter" || e.key === ",") {
      e.preventDefault();
      tryAdd(draft);
    } else if (e.key === "Backspace" && draft === "" && value.length > 0) {
      e.preventDefault();
      removeAt(value.length - 1);
    } else if (e.key === "Tab" && draft.trim()) {
      // Allow tab-to-commit without preventing default focus move.
      tryAdd(draft);
    }
  };

  const onPaste = (e: React.ClipboardEvent<HTMLInputElement>) => {
    const text = e.clipboardData.getData("text");
    if (text.includes(",")) {
      e.preventDefault();
      text
        .split(/[,\n]/g)
        .map((s) => s.trim())
        .filter(Boolean)
        .forEach(tryAdd);
    }
  };

  return (
    <div className={cn("space-y-2", className)}>
      <div
        className={cn(
          "flex min-h-9 w-full flex-wrap items-center gap-1.5 rounded-md border border-input bg-transparent px-2 py-1.5 text-sm shadow-sm transition-colors focus-within:ring-2 focus-within:ring-ring",
          disabled && "opacity-50 pointer-events-none"
        )}
        onClick={() => {
          // Focus the input when the surrounding box is clicked.
          const el = document.getElementById(id ?? "");
          if (el && el instanceof HTMLInputElement) el.focus();
        }}
        role="group"
        aria-label="Skills"
      >
        {value.map((chip, idx) => (
          <span
            key={`${chip}-${idx}`}
            className="inline-flex items-center gap-1 rounded-md bg-primary/10 text-primary px-2 py-0.5 text-xs font-medium"
          >
            {chip}
            <button
              type="button"
              onClick={(e) => {
                e.stopPropagation();
                removeAt(idx);
              }}
              aria-label={`Remove ${chip}`}
              className="grid place-items-center rounded-full hover:bg-primary/20 h-4 w-4 -mr-0.5"
              tabIndex={-1}
            >
              <X className="h-3 w-3" />
            </button>
          </span>
        ))}
        <input
          ref={ref}
          id={id}
          type="text"
          value={draft}
          onChange={(e) => setDraft(e.target.value)}
          onKeyDown={onKeyDown}
          onPaste={onPaste}
          onBlur={() => {
            if (draft.trim()) tryAdd(draft);
            onBlur?.();
          }}
          placeholder={value.length === 0 ? placeholder : ""}
          disabled={disabled}
          className="flex-1 min-w-[120px] bg-transparent border-0 outline-none text-sm placeholder:text-muted-foreground py-0.5"
          {...rest}
        />
      </div>
      {suggestions && suggestions.length > 0 && (
        <div className="flex flex-wrap gap-1.5">
          <span className="text-[11px] text-muted-foreground self-center mr-1">
            Suggestions:
          </span>
          {suggestions
            .filter(
              (s) =>
                allowDuplicates ||
                !value.some((v) => v.toLowerCase() === s.toLowerCase())
            )
            .map((s) => (
              <button
                key={s}
                type="button"
                onClick={() => tryAdd(s)}
                className="text-[11px] rounded-full border border-dashed border-input px-2 py-0.5 text-muted-foreground hover:border-primary hover:text-primary transition-colors"
              >
                + {s}
              </button>
            ))}
        </div>
      )}
    </div>
  );
});
