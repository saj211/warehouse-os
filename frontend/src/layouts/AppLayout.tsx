import { useState } from "react";

import { Menu } from "lucide-react";

import { Outlet } from "react-router-dom";

import Sidebar from "../components/Sidebar";
import { getSession } from "../auth";
import { useOrganization } from "../hooks/useOrganization";

export default function AppLayout() {

  const { organization } = useOrganization();
  const [sidebarOpen, setSidebarOpen] =
    useState(false);

  return (
    <div className="flex min-h-screen">

      <Sidebar
        open={sidebarOpen}
        onClose={() => setSidebarOpen(false)}
      />

      <div className="min-w-0 flex-1">

        <header className="sticky top-0 z-30 flex h-16 items-center justify-between border-b border-slate-200 bg-white px-5 lg:px-8">

          <div className="flex items-center gap-4">

            <button
              aria-label="Open navigation"
              className="lg:hidden"
              onClick={() => setSidebarOpen(true)}
            >
              <Menu />
            </button>

            <p className="font-semibold">{organization.name}</p>

          </div>

          <p className="text-sm text-slate-500">
            {getSession()?.user.full_name}, {organization.role}
          </p>

        </header>

        <main className="mx-auto max-w-[1600px] p-5 lg:p-8">
          <Outlet />
        </main>

      </div>
    </div>
  );
}
