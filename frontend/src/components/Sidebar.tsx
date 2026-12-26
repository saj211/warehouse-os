import {
  LayoutDashboard,
  Package,
  Warehouse,
  Boxes,
  ArrowLeftRight,
  Truck,
  ShoppingCart,
  Plug,
  Bot,
  Settings,
  X,
} from "lucide-react";

import { NavLink } from "react-router-dom";

const navigation = [
  {
    title: "Overview",
    path: "/",
    icon: LayoutDashboard,
  },
  {
    title: "Products",
    path: "/products",
    icon: Package,
  },
  {
    title: "Warehouses",
    path: "/warehouses",
    icon: Warehouse,
  },
  {
    title: "Inventory",
    path: "/inventory",
    icon: Boxes,
  },
  {
    title: "Stock movements",
    path: "/movements",
    icon: ArrowLeftRight,
  },
  {
    title: "Suppliers",
    path: "/suppliers",
    icon: Truck,
  },
  {
    title: "Purchase orders",
    path: "/purchase-orders",
    icon: ShoppingCart,
  },
  {
    title: "Integrations",
    path: "/integrations",
    icon: Plug,
  },
  {
    title: "AI assistant",
    path: "/ai",
    icon: Bot,
  },
];

interface SidebarProps {
  open: boolean;
  onClose: () => void;
}

export default function Sidebar({
  open,
  onClose,
}: SidebarProps) {

  return (
    <>
      {open && (
        <button
          aria-label="Close navigation"
          onClick={onClose}
          className="fixed inset-0 z-40 bg-black/40 lg:hidden"
        />
      )}

      <aside
        className={`
          fixed inset-y-0 left-0 z-50
          flex w-64 flex-col
          bg-[#17243a] text-white
          transition-transform duration-200
          lg:static lg:translate-x-0
          ${open ? "translate-x-0" : "-translate-x-full"}
        `}
      >
        <div className="flex h-20 items-center justify-between px-6">
          <div className="flex items-center gap-3">
            <div className="rounded-xl bg-blue-500 p-2">
              <Boxes size={22} />
            </div>

            <div>
              <h1 className="font-bold tracking-wide">
                WAREHOUSE OS
              </h1>

              <p className="text-xs text-slate-400">
                Inventory management
              </p>
            </div>
          </div>

          <button
            className="lg:hidden"
            onClick={onClose}
          >
            <X />
          </button>
        </div>

        <div className="px-4 py-5">
          <p className="mb-3 px-3 text-xs font-semibold uppercase tracking-wider text-slate-400">
            Workspace
          </p>

          <nav className="space-y-1">
            {navigation.map((item) => {
              const Icon = item.icon;

              return (
                <NavLink
                  key={item.path}
                  to={item.path}
                  end={item.path === "/"}
                  onClick={onClose}
                  className={({ isActive }) =>
                    `
                    flex items-center gap-3 rounded-lg
                    px-3 py-3 text-sm transition
                    ${
                      isActive
                        ? "bg-blue-600 text-white"
                        : "text-slate-300 hover:bg-slate-700"
                    }
                    `
                  }
                >
                  <Icon size={19} />

                  {item.title}
                </NavLink>
              );
            })}
          </nav>
        </div>

        <div className="mt-auto border-t border-slate-700 p-4">
          <NavLink
            to="/settings"
            className="flex items-center gap-3 rounded-lg px-3 py-3 text-sm text-slate-300 hover:bg-slate-700"
          >
            <Settings size={19} />
            Settings
          </NavLink>

          <p className="mt-4 px-3 text-xs text-slate-500">
            Warehouse OS · Development
          </p>
        </div>
      </aside>
    </>
  );
}
