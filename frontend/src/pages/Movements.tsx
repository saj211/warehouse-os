import { useState } from "react";

import { useQuery } from "@tanstack/react-query";

import {
  inventoryApi,
  productsApi,
  warehousesApi,
} from "../api/endpoints";

import { useOrganization } from "../hooks/useOrganization";

export default function Movements() {

  const { organizationId } = useOrganization();

  const [inventoryId, setInventoryId] =
    useState("");

  const inventory = useQuery({
    queryKey: ["inventory", organizationId],
    queryFn: () =>
      inventoryApi.list(organizationId),
  });

  const products = useQuery({
    queryKey: ["products", organizationId],
    queryFn: () =>
      productsApi.list(organizationId),
  });

  const warehouses = useQuery({
    queryKey: ["warehouses", organizationId],
    queryFn: () =>
      warehousesApi.list(organizationId),
  });

  const movements = useQuery({
    queryKey: [
      "movements",
      organizationId,
      inventoryId,
    ],

    queryFn: () =>
      inventoryApi.movements(
        organizationId,
        inventoryId
      ),

    enabled: Boolean(inventoryId),
  });

  return (

    <div className="space-y-6">

      <div>
        <h1 className="text-2xl font-bold">
          Stock movements
        </h1>

        <p className="mt-1 text-sm text-slate-500">
          Review stock history and inventory changes.
        </p>
      </div>

      <select
        value={inventoryId}
        onChange={(e) =>
          setInventoryId(e.target.value)
        }
        className="w-full max-w-xl rounded-lg border bg-white p-3"
      >

        <option value="">
          Select an inventory record
        </option>

        {inventory.data?.map((item) => {

          const product = products.data?.find(
            (p) => p.id === item.product_id
          );

          const warehouse = warehouses.data?.find(
            (w) => w.id === item.warehouse_id
          );

          return (
            <option
              key={item.id}
              value={item.id}
            >
              {product?.title ?? item.product_id}
              {" — "}
              {warehouse?.name ?? item.warehouse_id}
            </option>
          );
        })}

      </select>

      {movements.isLoading && (
        <p>Loading movements...</p>
      )}

      {movements.isError && (
        <p className="text-red-600">
          {movements.error.message}
        </p>
      )}

      {movements.data && (

        <div className="overflow-x-auto rounded-xl border bg-white">

          <table className="w-full text-left text-sm">

            <thead className="bg-slate-50 text-slate-500">
              <tr>
                <th className="p-4">Type</th>
                <th className="p-4">Before</th>
                <th className="p-4">Change</th>
                <th className="p-4">After</th>
                <th className="p-4">Reference</th>
                <th className="p-4">Date</th>
              </tr>
            </thead>

            <tbody>

              {movements.data.map((movement) => (

                <tr
                  key={movement.id}
                  className="border-t"
                >

                  <td className="p-4 font-medium">
                    {movement.movement_type}
                  </td>

                  <td className="p-4">
                    {movement.quantity_before}
                  </td>

                  <td className="p-4">
                    {movement.quantity_change}
                  </td>

                  <td className="p-4 font-semibold">
                    {movement.quantity_after}
                  </td>

                  <td className="p-4">
                    {movement.reference_id ?? "—"}
                  </td>

                  <td className="p-4">
                    {new Date(
                      movement.created_at
                    ).toLocaleString()}
                  </td>

                </tr>

              ))}

            </tbody>

          </table>

          {movements.data.length === 0 && (
            <p className="p-6 text-center text-slate-400">
              No movements found.
            </p>
          )}

        </div>

      )}

    </div>

  );
}
