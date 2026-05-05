/**
 * @fileoverview Dashboard layout — sticky collapsible sidebar (handled by the
 * AppSidebar component itself), compact topbar, scrollable main area.
 */
import { AppSidebar } from "@/components/app-sidebar";
import { AppTopbar } from "@/components/app-topbar";

export default function DashboardLayout({ children }: { children: React.ReactNode }) {
  return (
    <div className="flex min-h-screen bg-background">
      <AppSidebar surface="dashboard" />
      <div className="flex-1 flex flex-col min-w-0">
        <AppTopbar />
        <main className="flex-1">
          <div className="px-4 md:px-8 py-6 md:py-8 max-w-[1400px] mx-auto w-full">
            {children}
          </div>
        </main>
      </div>
    </div>
  );
}
