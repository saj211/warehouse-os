import { useState } from "react";

import {
  useMutation,
  useQuery,
  useQueryClient
} from "@tanstack/react-query";

import {
  Plug,
  RefreshCw,
  ShoppingBag,
  CheckCircle2
} from "lucide-react";

import {
  woocommerceApi,
  warehousesApi
} from "../api/endpoints";

import { useOrganization } from "../hooks/useOrganization";


export default function Integrations() {
  const { organizationId } = useOrganization();

  const queryClient = useQueryClient();

  const [storeUrl, setStoreUrl] = useState("");
  const [consumerKey, setConsumerKey] = useState("");
  const [consumerSecret, setConsumerSecret] = useState("");
  const [warehouseId, setWarehouseId] = useState("");

  const warehousesQuery = useQuery({
    queryKey: ["warehouses", organizationId],
    queryFn: () => warehousesApi.list(organizationId)
  });

  const connectionsQuery = useQuery({
    queryKey: ["woocommerce-connections", organizationId],
    queryFn: () => woocommerceApi.listConnections(organizationId)
  });

  const createMutation = useMutation({
    mutationFn: () =>
      woocommerceApi.createConnection(
        organizationId,
        {
          store_url: storeUrl,
          consumer_key: consumerKey,
          consumer_secret: consumerSecret,
          default_warehouse_id: warehouseId
        }
      ),

    onSuccess: () => {
      setStoreUrl("");
      setConsumerKey("");
      setConsumerSecret("");
      setWarehouseId("");

      queryClient.invalidateQueries({
        queryKey: ["woocommerce-connections", organizationId]
      });
    }
  });

  const syncMutation = useMutation({
    mutationFn: (connectionId: string) =>
      woocommerceApi.syncProducts(
        organizationId,
        connectionId
      )
  });

  const connections = connectionsQuery.data ?? [];
  const warehouses = warehousesQuery.data ?? [];

  return (
    <div className="space-y-6">

      <div>
        <h1 className="text-2xl font-bold">
          Integrations
        </h1>

        <p className="mt-1 text-sm text-slate-500">
          Connect your external commerce platforms.
        </p>
      </div>

      <div className="max-w-3xl rounded-xl border bg-white p-6">

        <div className="flex items-center gap-4">

          <div className="rounded-xl bg-purple-100 p-4 text-purple-700">
            <ShoppingBag size={28} />
          </div>

          <div>
            <h2 className="font-semibold">
              WooCommerce
            </h2>

            <p className="text-sm text-slate-500">
              Connect and synchronize your online store.
            </p>
          </div>

          <div className="ml-auto">
            <Plug className="text-slate-400" />
          </div>

        </div>

        <form
          onSubmit={(event) => {
            event.preventDefault();
            createMutation.mutate();
          }}
          className="mt-6 space-y-4"
        >

          <div>
            <label className="mb-2 block text-sm font-medium">
              Store URL
            </label>

            <input
              type="url"
              required
              value={storeUrl}
              onChange={(e) => setStoreUrl(e.target.value)}
              placeholder="https://yourstore.com"
              className="w-full rounded-lg border p-3"
            />
          </div>

          <div>
            <label className="mb-2 block text-sm font-medium">
              Consumer Key
            </label>

            <input
              required
              type="password"
              value={consumerKey}
              onChange={(e) => setConsumerKey(e.target.value)}
              placeholder="ck_..."
              className="w-full rounded-lg border p-3"
            />
          </div>

          <div>
            <label className="mb-2 block text-sm font-medium">
              Consumer Secret
            </label>

            <input
              required
              type="password"
              value={consumerSecret}
              onChange={(e) => setConsumerSecret(e.target.value)}
              placeholder="cs_..."
              className="w-full rounded-lg border p-3"
            />
          </div>

          <div>
            <label className="mb-2 block text-sm font-medium">
              Default Warehouse
            </label>

            <select
              required
              value={warehouseId}
              onChange={(e) => setWarehouseId(e.target.value)}
              className="w-full rounded-lg border p-3"
            >
              <option value="">
                Select a warehouse
              </option>

              {warehouses.map((warehouse: any) => (
                <option
                  key={warehouse.id}
                  value={warehouse.id}
                >
                  {warehouse.name}
                </option>
              ))}
            </select>
          </div>

          <button
            type="submit"
            disabled={
              createMutation.isPending ||
              !warehouses.length
            }
            className="w-full rounded-lg bg-blue-600 p-3 font-medium text-white disabled:opacity-50"
          >
            {createMutation.isPending
              ? "Connecting..."
              : "Connect WooCommerce"}
          </button>

        </form>

        {createMutation.isError && (
          <div className="mt-4 rounded-lg bg-red-50 p-3 text-sm text-red-700">
            {createMutation.error.message}
          </div>
        )}

        {createMutation.isSuccess && (
          <div className="mt-4 rounded-lg bg-green-50 p-3 text-sm text-green-700">
            <p className="font-semibold">Connected. Copy these now: the secret is shown once.</p>
            <p className="mt-2">
              In WooCommerce, go to Settings, Advanced, Webhooks and add two webhooks
              (topics "Order created" and "Order updated") with:
            </p>
            <p className="mt-2 break-all">
              Delivery URL: <code>https://YOUR-API-DOMAIN{createMutation.data.webhook_path}</code>
            </p>
            <p className="break-all">Secret: <code>{createMutation.data.webhook_secret}</code></p>
          </div>
        )}

      </div>

      <div className="max-w-3xl rounded-xl border bg-white p-6">

        <h2 className="font-semibold">
          Connected Stores
        </h2>

        <div className="mt-4 space-y-3">

          {connections.map((connection: any) => (
            <div
              key={connection.id}
              className="flex flex-wrap items-center justify-between gap-3 rounded-lg border p-4"
            >

              <div>
                <div className="flex items-center gap-2 font-medium">
                  <CheckCircle2
                    size={17}
                    className="text-green-600"
                  />

                  {connection.store_url}
                </div>

                <p className="mt-1 text-xs text-slate-500">
                  Connection ID: {connection.id}
                </p>
              </div>

              <button
                onClick={() =>
                  syncMutation.mutate(connection.id)
                }
                disabled={syncMutation.isPending}
                className="flex items-center gap-2 rounded-lg border px-4 py-2 text-sm hover:bg-slate-50"
              >
                <RefreshCw size={15} />

                Synchronize
              </button>

            </div>
          ))}

          {connections.length === 0 && (
            <p className="text-sm text-slate-500">
              No WooCommerce stores connected yet.
            </p>
          )}

        </div>

        {syncMutation.isError && (
          <p className="mt-4 text-sm text-red-600">
            {syncMutation.error.message}
          </p>
        )}

{syncMutation.isSuccess && (
  <div className="mt-4 rounded-lg bg-green-50 p-4 text-sm text-green-800">

    <h3 className="font-semibold">
      Synchronization completed
    </h3>

    <div className="mt-3 grid grid-cols-2 gap-3">

      <div>
        <p className="text-xs text-green-700">
          Products created
        </p>
        <p className="text-xl font-bold">
          {syncMutation.data.created}
        </p>
      </div>

      <div>
        <p className="text-xs text-green-700">
          Products updated
        </p>
        <p className="text-xl font-bold">
          {syncMutation.data.updated}
        </p>
      </div>

      <div>
        <p className="text-xs text-green-700">
          Mappings created
        </p>
        <p className="text-xl font-bold">
          {syncMutation.data.mappings_created}
        </p>
      </div>

      <div>
        <p className="text-xs text-green-700">
          Inventory records created
        </p>
        <p className="text-xl font-bold">
          {syncMutation.data.inventory_created}
        </p>
      </div>

    </div>

    <p className="mt-3">
      Skipped products: {syncMutation.data.skipped}
    </p>

  </div>
)}

      </div>

    </div>
  );
}