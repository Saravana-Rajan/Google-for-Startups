"use client";

import { useCallback, useState, useRef } from "react";
import {
  CheckCircle2,
  XCircle,
  Upload,
  FileText,
  AlertTriangle,
  Cloud,
} from "lucide-react";
import { Card, CardContent } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { documents as initialDocs, type DocSlot, type DocStatus } from "@/lib/mock-data";
import { cn } from "@/lib/utils";
import { toast } from "sonner";

const statusMeta: Record<DocStatus, { label: string; tone: string; icon: React.ReactNode }> = {
  not_uploaded: {
    label: "Not Uploaded",
    tone: "bg-muted text-muted-foreground",
    icon: <Cloud className="h-4 w-4" />,
  },
  uploaded: {
    label: "Awaiting Verification",
    tone: "bg-sky-100 text-sky-700 dark:bg-sky-900/30 dark:text-sky-300",
    icon: <FileText className="h-4 w-4" />,
  },
  verified: {
    label: "Verified",
    tone: "bg-emerald-100 text-emerald-700 dark:bg-emerald-900/30 dark:text-emerald-300",
    icon: <CheckCircle2 className="h-4 w-4" />,
  },
  failed: {
    label: "Verification Failed",
    tone: "bg-rose-100 text-rose-700 dark:bg-rose-900/30 dark:text-rose-300",
    icon: <XCircle className="h-4 w-4" />,
  },
};

export default function DocumentsPage() {
  const [docs, setDocs] = useState<DocSlot[]>(initialDocs);
  const [dragOverId, setDragOverId] = useState<string | null>(null);
  const fileInputs = useRef<Record<string, HTMLInputElement | null>>({});

  const verified = docs.filter((d) => d.status === "verified").length;
  const total = docs.length;

  const handleUpload = useCallback((id: string, file: File) => {
    setDocs((prev) =>
      prev.map((d) =>
        d.id === id ? { ...d, status: "uploaded", failureReason: undefined } : d
      )
    );
    toast.success(`${file.name} uploaded · Doc Verifier will review shortly`);
  }, []);

  const onDrop = (id: string) => (e: React.DragEvent) => {
    e.preventDefault();
    setDragOverId(null);
    const file = e.dataTransfer.files?.[0];
    if (file) handleUpload(id, file);
  };

  return (
    <div className="space-y-6 animate-fade-in">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
        <div>
          <h1 className="font-display text-2xl md:text-3xl font-bold tracking-tightest">Onboarding documents</h1>
          <p className="text-sm text-muted-foreground mt-1">
            Upload required documents — verified end-to-end by our Doc Verifier and Bank KYC agents.
          </p>
        </div>
        <Badge variant={verified === total ? "success" : "secondary"} className="text-sm py-1 px-3">
          {verified} of {total} verified
        </Badge>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        {docs.map((doc) => {
          const meta = statusMeta[doc.status];
          const dragging = dragOverId === doc.id;

          return (
            <Card key={doc.id} className="overflow-hidden">
              <CardContent className="p-5">
                <div className="flex items-start justify-between gap-3 mb-4">
                  <div className="min-w-0">
                    <div className="flex items-center gap-2">
                      <h3 className="font-semibold">{doc.label}</h3>
                      {doc.required && (
                        <Badge variant="outline" className="text-[10px] py-0">Required</Badge>
                      )}
                    </div>
                    <p className="text-xs text-muted-foreground mt-1">{doc.description}</p>
                  </div>
                  <div className={cn("flex items-center gap-1.5 rounded-md px-2 py-1 text-xs font-medium", meta.tone)}>
                    {meta.icon}
                    {meta.label}
                  </div>
                </div>

                {doc.status === "failed" && doc.failureReason && (
                  <div className="mb-3 flex items-start gap-2 rounded-md border border-rose-300 bg-rose-50 dark:bg-rose-950/20 dark:border-rose-800 p-2.5 text-xs">
                    <AlertTriangle className="h-4 w-4 text-rose-600 mt-0.5 shrink-0" />
                    <span className="text-rose-700 dark:text-rose-300">{doc.failureReason}</span>
                  </div>
                )}

                <label
                  htmlFor={`file-${doc.id}`}
                  onDragOver={(e) => {
                    e.preventDefault();
                    setDragOverId(doc.id);
                  }}
                  onDragLeave={() => setDragOverId(null)}
                  onDrop={onDrop(doc.id)}
                  className={cn(
                    "flex flex-col items-center justify-center gap-2 rounded-lg border-2 border-dashed p-6 text-center transition-colors cursor-pointer",
                    dragging
                      ? "border-primary bg-primary/5"
                      : "border-border hover:border-primary/40 hover:bg-muted/30"
                  )}
                >
                  <Upload className="h-5 w-5 text-muted-foreground" />
                  <div className="text-sm font-medium">
                    {doc.status === "verified"
                      ? "Replace document"
                      : doc.status === "uploaded"
                      ? "Replace upload"
                      : "Drop file or click to browse"}
                  </div>
                  <div className="text-[11px] text-muted-foreground">JPG, PNG or PDF · max 5 MB</div>
                  <input
                    ref={(el) => {
                      fileInputs.current[doc.id] = el;
                    }}
                    id={`file-${doc.id}`}
                    type="file"
                    accept=".jpg,.jpeg,.png,.pdf"
                    className="hidden"
                    onChange={(e) => {
                      const f = e.target.files?.[0];
                      if (f) handleUpload(doc.id, f);
                    }}
                  />
                </label>

                {doc.status === "failed" && (
                  <Button
                    variant="default"
                    size="sm"
                    className="mt-3 w-full"
                    onClick={() => fileInputs.current[doc.id]?.click()}
                  >
                    Re-upload
                  </Button>
                )}
              </CardContent>
            </Card>
          );
        })}
      </div>
    </div>
  );
}
