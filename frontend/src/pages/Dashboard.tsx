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
  productsApi,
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

  const products = useQuery({
    queryKey: ["products", organizationId],
    queryFn: () => productsApi.list(organizationId),
  });

  const productName = (id: string) =>
    products.data?.find((p) => p.id === id)?.title ?? `Product ${id.slice(0, 8)}`;
  const warehouseName = (id: string) =>
    warehouses.data?.find((w) => w.id === id)?.name ?? "";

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
                    fill="#0f6b61"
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
                      {productName(item.product_id)}
                    </p>

                    <p className="mt-1 text-xs text-slate-500">
                      {warehouseName(item.warehouse_id)}: {Number(item.quantity)} left,
                      minimum {Number(item.minimum_stock)}
                    </p>

                    <div
                      role="meter"
                      aria-label="Stock against minimum"
                      aria-valuemin={0}
                      aria-valuemax={Number(item.minimum_stock)}
                      aria-valuenow={Number(item.quantity)}
                      className="mt-2 h-2 bg-slate-100"
                    >
                      <div
                        className="hazard h-full bg-amber/30"
                        style={{
                          width: `${Math.min(
                            100,
                            (Number(item.quantity) / (Number(item.minimum_stock) || 1)) * 100
                          )}%`,
                        }}
                      />
                    </div>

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
