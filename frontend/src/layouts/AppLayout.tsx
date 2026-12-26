import { useState } from "react";

import {
  Menu,
  Bell,
  Search,
  ChevronDown,
} from "lucide-react";

import { Outlet } from "react-router-dom";

import Sidebar from "../components/Sidebar";

export default function AppLayout() {

  const [sidebarOpen, setSidebarOpen] =
    useState(false);

  return (
    <div className="flex min-h-screen">

      <Sidebar
        open={sidebarOpen}
        onClose={() => setSidebarOpen(false)}
      />

      <div className="min-w-0 flex-1">

        <header className="sticky top-0 z-30 flex h-20 items-center justify-between border-b border-slate-200 bg-white px-5 lg:px-8">

          <div className="flex items-center gap-4">

            <button
              className="lg:hidden"
              onClick={() => setSidebarOpen(true)}
            >
              <Menu />
            </button>

            <div className="hidden items-center gap-2 rounded-lg bg-slate-100 px-3 py-2 md:flex">
              <Search
                size={17}
                className="text-slate-400"
              />

              <input
                placeholder="Search..."
                className="w-48 bg-transparent text-sm outline-none"
              />
            </div>

          </div>

          <div className="flex items-center gap-5">

            <button className="text-slate-500">
              <Bell size={20} />
            </button>

            <button className="flex items-center gap-3">

              <div className="flex h-9 w-9 items-center justify-center rounded-full bg-blue-100 font-semibold text-blue-700">
                W
              </div>

              <div className="hidden text-left sm:block">
                <p className="text-sm font-semibold">
                  Workspace
                </p>

                <p className="text-xs text-slate-500">
                  Development account
                </p>
              </div>

              <ChevronDown size={16} />

            </button>

          </div>

        </header>

        <main className="mx-auto max-w-[1600px] p-5 lg:p-8">
          <Outlet />
        </main>

      </div>
    </div>
  );
}
