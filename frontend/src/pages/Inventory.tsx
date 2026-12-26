import { useState } from "react";

import {
  useMutation,
  useQuery,
  useQueryClient,
} from "@tanstack/react-query";

import {
  inventoryApi,
  productsApi,
  warehousesApi,
} from "../api/endpoints";

import { useOrganization } from "../hooks/useOrganization";

type Operation = "receive" | "issue" | "transfer";

export default function InventoryPage() {

  const { organizationId } = useOrganization();

  const queryClient = useQueryClient();

  const [warehouseFilter, setWarehouseFilter] =
    useState("");

  const [productFilter, setProductFilter] =
    useState("");

  const [operation, setOperation] =
    useState<Operation>("receive");

  const [showForm, setShowForm] =
    useState(false);

  const [form, setForm] = useState({
    product_id: "",
    quantity: 1,
    source_warehouse_id: "",
    destination_warehouse_id: "",
    notes: "",
  });

  const inventory = useQuery({
    queryKey: [
      "inventory",
      organizationId,
      warehouseFilter,
      productFilter,
    ],

    queryFn: () =>
      inventoryApi.list(
        organizationId,
        warehouseFilter || undefined,
        productFilter || undefined
      ),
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

  const refresh = async () => {

    await Promise.all([
      queryClient.invalidateQueries({
        queryKey: ["inventory", organizationId],
      }),

      queryClient.invalidateQueries({
        queryKey: ["dashboard", organizationId],
      }),

      queryClient.invalidateQueries({
        queryKey: ["low-stock", organizationId],
      }),
    ]);
  };

  const operationMutation = useMutation({

    mutationFn: async () => {

      if (operation === "transfer") {

        return inventoryApi.transfer(
          organizationId,
          {
            product_id: form.product_id,
            quantity: form.quantity,
            source_warehouse_id:
              form.source_warehouse_id,
            destination_warehouse_id:
              form.destination_warehouse_id,
            notes: form.notes,
          }
        );

      }

      if (!form.source_warehouse_id) {
        throw new Error(
          "Select a warehouse."
        );
      }

      const payload = {
        product_id: form.product_id,
        quantity: form.quantity,
        notes: form.notes,
      };

      if (operation === "receive") {

        return inventoryApi.receive(
          organizationId,
          form.source_warehouse_id,
          payload
        );

      }

      return inventoryApi.issue(
        organizationId,
        form.source_warehouse_id,
        payload
      );
    },

    onSuccess: async () => {

      await refresh();

      setShowForm(false);

    },
  });

  return (

    <div className="space-y-6">

      <div className="flex flex-wrap justify-between gap-3">

        <div>
          <h1 className="text-2xl font-bold">
            Inventory
          </h1>

          <p className="mt-1 text-sm text-slate-500">
            Track stock across your warehouses.
          </p>
        </div>

        <button
          onClick={() => setShowForm(!showForm)}
          className="rounded-lg bg-blue-600 px-4 py-2 text-white"
        >
          Stock operation
        </button>

      </div>

      <div className="flex flex-wrap gap-3">

        <select
          value={warehouseFilter}
          onChange={(e) =>
            setWarehouseFilter(e.target.value)
          }
          className="rounded-lg border bg-white p-3"
        >
          <option value="">All warehouses</option>

          {warehouses.data?.map((w) => (
            <option key={w.id} value={w.id}>
              {w.name}
            </option>
          ))}

        </select>

        <select
          value={productFilter}
          onChange={(e) =>
            setProductFilter(e.target.value)
          }
          className="rounded-lg border bg-white p-3"
        >
          <option value="">All products</option>

          {products.data?.map((p) => (
            <option key={p.id} value={p.id}>
              {p.title}
            </option>
          ))}

        </select>

      </div>

      {showForm && (

        <form
          onSubmit={(e) => {
            e.preventDefault();
            operationMutation.mutate();
          }}
          className="space-y-4 rounded-xl border bg-white p-5"
        >

          <h2 className="font-semibold">
            Stock operation
          </h2>

          <div className="flex flex-wrap gap-2">

      {(["receive", "issue", "transfer"] as Operation[]).map((item) => (

              <button
                type="button"
                key={item}
                onClick={() => setOperation(item)}
                className={
                  `rounded-lg px-4 py-2 text-sm ${
                    operation === item
                      ? "bg-blue-600 text-white"
                      : "bg-slate-100"
                  }`
                }
              >
                {item}
              </button>

            ))}

          </div>

          <select
            required
            value={form.product_id}
            onChange={(e) =>
              setForm({
                ...form,
                product_id: e.target.value,
              })
            }
            className="w-full rounded-lg border p-3"
          >

            <option value="">Select product</option>

            {products.data?.map((p) => (
              <option key={p.id} value={p.id}>
                {p.title} · {p.sku}
              </option>
            ))}

          </select>

          {operation !== "transfer" ? (

            <select
              required
              value={form.source_warehouse_id}
              onChange={(e) =>
                setForm({
                  ...form,
                  source_warehouse_id:
                    e.target.value,
                })
              }
              className="w-full rounded-lg border p-3"
            >

              <option value="">
                Select warehouse
              </option>

              {warehouses.data
                ?.filter((w) => w.is_active)
                .map((w) => (
                  <option key={w.id} value={w.id}>
                    {w.name}
                  </option>
                ))}

            </select>

          ) : (

            <div className="grid gap-3 md:grid-cols-2">

              <select
                required
                value={form.source_warehouse_id}
                onChange={(e) =>
                  setForm({
                    ...form,
                    source_warehouse_id:
                      e.target.value,
                  })
                }
                className="rounded-lg border p-3"
              >
                <option value="">
                  Source warehouse
                </option>

                {warehouses.data?.map((w) => (
                  <option key={w.id} value={w.id}>
                    {w.name}
                  </option>
                ))}
              </select>

              <select
                required
                value={form.destination_warehouse_id}
                onChange={(e) =>
                  setForm({
                    ...form,
                    destination_warehouse_id:
                      e.target.value,
                  })
                }
                className="rounded-lg border p-3"
              >
                <option value="">
                  Destination warehouse
                </option>

                {warehouses.data?.map((w) => (
                  <option key={w.id} value={w.id}>
                    {w.name}
                  </option>
                ))}
              </select>

            </div>

          )}

          <input
            required
            type="number"
            min="0.001"
            step="0.001"
            value={form.quantity}
            onChange={(e) =>
              setForm({
                ...form,
                quantity: Number(e.target.value),
              })
            }
            className="w-full rounded-lg border p-3"
            placeholder="Quantity"
          />

          <textarea
            value={form.notes}
            onChange={(e) =>
              setForm({
                ...form,
                notes: e.target.value,
              })
            }
            placeholder="Notes"
            className="w-full rounded-lg border p-3"
          />

          <button
            disabled={operationMutation.isPending}
            className="rounded-lg bg-blue-600 px-5 py-3 text-white"
          >
            {operationMutation.isPending
              ? "Processing..."
              : "Confirm operation"}
          </button>

          {operationMutation.isError && (
            <p className="text-sm text-red-600">
              {operationMutation.error.message}
            </p>
          )}

        </form>

      )}

      {inventory.isLoading ? (

        <p>Loading inventory...</p>

      ) : inventory.isError ? (

        <p className="text-red-600">
          {inventory.error.message}
        </p>

      ) : (

        <div className="overflow-x-auto rounded-xl border bg-white">

          <table className="w-full text-left text-sm">

            <thead className="bg-slate-50 text-slate-500">
              <tr>
                <th className="p-4">Product</th>
                <th className="p-4">Warehouse</th>
                <th className="p-4">Quantity</th>
                <th className="p-4">Minimum stock</th>
                <th className="p-4">Updated</th>
              </tr>
            </thead>

            <tbody>

              {inventory.data?.map((item) => (

                <tr
                  key={item.id}
                  className="border-t"
                >

                  <td className="p-4">
                    {products.data?.find(
                      (p) => p.id === item.product_id
                    )?.title ?? item.product_id}
                  </td>

                  <td className="p-4">
                    {warehouses.data?.find(
                      (w) => w.id === item.warehouse_id
                    )?.name ?? item.warehouse_id}
                  </td>

                  <td className="p-4 font-semibold">
                    {item.quantity}
                  </td>

                  <td className="p-4">
                    {item.minimum_stock}
                  </td>

                  <td className="p-4 text-slate-500">
                    {new Date(
                      item.updated_at
                    ).toLocaleDateString()}
                  </td>

                </tr>

              ))}

            </tbody>

          </table>

        </div>

      )}

    </div>

  );
}
