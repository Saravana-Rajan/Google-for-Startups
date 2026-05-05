/**
 * @fileoverview Candidate portal layout — sidebar + topbar wrapper.
 * MCQ and Coding test pages render full-screen overlays so the wrapper
 * disappears beneath them during a test.
 */
import { AppSidebar } from "@/components/app-sidebar";
import { AppTopbar } from "@/components/app-topbar";

export default function PortalLayout({ children }: { children: React.ReactNode }) {
  return (
    <div className="flex min-h-screen bg-background">
      <AppSidebar surface="portal" />
      <div className="flex-1 flex flex-col min-w-0">
        <AppTopbar />
        <main className="flex-1">
          <div className="px-4 md:px-8 py-6 md:py-8 max-w-[1200px] mx-auto w-full">
            {children}
          </div>
        </main>
      </div>
    </div>
  );
}
