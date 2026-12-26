import { useState } from "react";

import { useMutation } from "@tanstack/react-query";

import {
  Plug,
  RefreshCw,
  ShoppingBag,
} from "lucide-react";

import { woocommerceApi } from "../api/endpoints";

import { useOrganization } from "../hooks/useOrganization";

export default function Integrations() {

  const { organizationId } = useOrganization();

  const [connectionId, setConnectionId] =
    useState("");

  const syncMutation = useMutation({
    mutationFn: () =>
      woocommerceApi.syncProducts(
        organizationId,
        connectionId
      ),
  });

  return (

    <div className="space-y-6">

      <div>
        <h1 className="text-2xl font-bold">
          Integrations
        </h1>

        <p className="mt-1 text-sm text-slate-500">
          Connect external commerce platforms.
        </p>
      </div>

      <div className="max-w-2xl rounded-xl border bg-white p-6">

        <div className="flex items-center gap-4">

          <div className="rounded-xl bg-purple-100 p-4 text-purple-700">
            <ShoppingBag size={28} />
          </div>

          <div>
            <h2 className="font-semibold">
              WooCommerce
            </h2>

            <p className="text-sm text-slate-500">
              Synchronize your store products.
            </p>
          </div>

          <div className="ml-auto">
            <Plug className="text-slate-400" />
          </div>

        </div>

        <div className="mt-6 space-y-3">

          <label className="block text-sm font-medium">
            Existing connection ID
          </label>

          <input
            value={connectionId}
            onChange={(e) =>
              setConnectionId(e.target.value)
            }
            placeholder="Enter WooCommerce connection UUID"
            className="w-full rounded-lg border p-3"
          />

          <button
            disabled={
              !connectionId.trim() ||
              syncMutation.isPending
            }
            onClick={() =>
              syncMutation.mutate()
            }
            className="flex w-full items-center justify-center gap-2 rounded-lg bg-blue-600 p-3 text-white"
          >

            <RefreshCw
              size={17}
              className={
                syncMutation.isPending
                  ? "animate-spin"
                  : ""
              }
            />

            {syncMutation.isPending
              ? "Synchronizing..."
              : "Synchronize products"}

          </button>

        </div>

        {syncMutation.isError && (

          <div className="mt-4 rounded-lg bg-red-50 p-3 text-sm text-red-700">
            {syncMutation.error.message}
          </div>

        )}

        {syncMutation.isSuccess && (

          <div className="mt-4 rounded-lg bg-green-50 p-3 text-sm text-green-700">
            Synchronization request completed.

            <pre className="mt-2 overflow-x-auto text-xs">
              {JSON.stringify(
                syncMutation.data,
                null,
                2
              )}
            </pre>

          </div>

        )}

      </div>

    </div>

  );
}
