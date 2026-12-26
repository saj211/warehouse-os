import {
  useQuery,
} from "@tanstack/react-query";

import {
  Package,
  Boxes,
  Warehouse,
  AlertTriangle,
} from "lucide-react";

import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  Tooltip,
  ResponsiveContainer,
  CartesianGrid,
} from "recharts";

import {
  dashboardApi,
  warehousesApi,
} from "../api/endpoints";

import { useOrganization } from "../hooks/useOrganization";

function StatCard({
  title,
  value,
  icon: Icon,
}: {
  title: string;
  value: string | number;
  icon: React.ElementType;
}) {

  return (
    <div className="rounded-xl border border-slate-200 bg-white p-5">

      <div className="flex items-center justify-between">

        <p className="text-sm text-slate-500">
          {title}
        </p>

        <div className="rounded-lg bg-blue-50 p-2 text-blue-600">
          <Icon size={20} />
        </div>

      </div>

      <p className="mt-4 text-3xl font-bold text-slate-900">
        {value}
      </p>

    </div>
  );
}

export default function Dashboard() {

  const { organizationId } = useOrganization();

  const overview = useQuery({
    queryKey: ["dashboard", organizationId],
    queryFn: () =>
      dashboardApi.overview(organizationId),
    enabled: Boolean(organizationId),
  });

  const lowStock = useQuery({
    queryKey: ["low-stock", organizationId],
    queryFn: () =>
      dashboardApi.lowStock(organizationId),
    enabled: Boolean(organizationId),
  });

  const warehouses = useQuery({
    queryKey: ["warehouses", organizationId],
    queryFn: () =>
      warehousesApi.list(organizationId),
    enabled: Boolean(organizationId),
  });

  if (overview.isLoading) {
    return <p>Loading dashboard...</p>;
  }

  if (overview.isError) {
    return (
      <div className="rounded-xl bg-red-50 p-5 text-red-700">
        {overview.error.message}
      </div>
    );
  }

  const data = overview.data!;

  const chartData = data.purchases.map(
    (item) => ({
      status: item.status,
      orders: item.order_count,
    })
  );

  return (

    <div className="space-y-8">

      <div>
        <h1 className="text-2xl font-bold">
          Overview
        </h1>

        <p className="mt-1 text-sm text-slate-500">
          Monitor your warehouse operations.
        </p>
      </div>

      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">

        <StatCard
          title="Total products"
          value={data.products.total_products}
          icon={Package}
        />

        <StatCard
          title="Total stock units"
          value={Number(
            data.inventory.total_stock_units
          ).toLocaleString()}
          icon={Boxes}
        />

        <StatCard
          title="Warehouses"
          value={warehouses.data?.length ?? data.inventory.warehouse_count}
          icon={Warehouse}
        />

        <StatCard
          title="Low stock items"
          value={data.inventory.low_stock_count}
          icon={AlertTriangle}
        />

      </div>

      <div className="grid gap-5 xl:grid-cols-3">

        <div className="rounded-xl border border-slate-200 bg-white p-6 xl:col-span-2">

          <h2 className="font-semibold">
            Purchase order distribution
          </h2>

          {chartData.length === 0 ? (

            <p className="mt-10 text-center text-sm text-slate-400">
              No purchase order data available.
            </p>

          ) : (

            <div className="mt-6 h-72">

              <ResponsiveContainer width="100%" height="100%">

                <BarChart data={chartData}>

                  <CartesianGrid
                    strokeDasharray="3 3"
                    vertical={false}
                  />

                  <XAxis dataKey="status" />

                  <YAxis allowDecimals={false} />

                  <Tooltip />

                  <Bar
                    dataKey="orders"
                    fill="#2563eb"
                    radius={[5, 5, 0, 0]}
                  />

                </BarChart>

              </ResponsiveContainer>

            </div>

          )}

        </div>

        <div className="rounded-xl border border-slate-200 bg-white p-6">

          <h2 className="font-semibold">
            Low stock alerts
          </h2>

          {lowStock.isLoading ? (

            <p className="mt-5 text-sm text-slate-400">
              Loading...
            </p>

          ) : lowStock.data?.length ? (

            <div className="mt-4 space-y-4">

              {lowStock.data.slice(0, 6).map(
                (item) => (

                  <div
                    key={item.id}
                    className="border-b border-slate-100 pb-3"
                  >

                    <p className="text-sm font-medium">
                      Product {item.product_id.slice(0, 8)}
                    </p>

                    <p className="mt-1 text-xs text-red-600">
                      Current: {item.quantity}
                      {" · "}
                      Minimum: {item.minimum_stock}
                    </p>

                  </div>

                )
              )}

            </div>

          ) : (

            <p className="mt-5 text-sm text-slate-400">
              No low stock items.
            </p>

          )}

        </div>

      </div>

    </div>

  );
}
