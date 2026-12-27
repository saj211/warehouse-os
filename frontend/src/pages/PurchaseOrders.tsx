import { useState } from "react";

import {
  useMutation,
  useQuery,
  useQueryClient,
} from "@tanstack/react-query";

import {
  purchaseOrdersApi,
  suppliersApi,
  warehousesApi,
  productsApi,
} from "../api/endpoints";

import { useOrganization } from "../hooks/useOrganization";

type OrderItem = {
  product_id: string;
  quantity: number;
  unit_cost: number;
};

export default function PurchaseOrders() {

  const { organizationId } = useOrganization();

  const queryClient = useQueryClient();

  const [showForm, setShowForm] = useState(false);

  const [supplierId, setSupplierId] = useState("");

  const [warehouseId, setWarehouseId] = useState("");

  const [poNumber, setPoNumber] = useState("");

  const [notes, setNotes] = useState("");

  const [items, setItems] = useState<OrderItem[]>([
    {
      product_id: "",
      quantity: 1,
      unit_cost: 0,
    },
  ]);

  const orders = useQuery({
    queryKey: ["purchase-orders", organizationId],
    queryFn: () =>
      purchaseOrdersApi.list(organizationId),
  });

  const suppliers = useQuery({
    queryKey: ["suppliers", organizationId],
    queryFn: () =>
      suppliersApi.list(organizationId),
  });

  const warehouses = useQuery({
    queryKey: ["warehouses", organizationId],
    queryFn: () =>
      warehousesApi.list(organizationId),
  });

  const products = useQuery({
    queryKey: ["products", organizationId],
    queryFn: () =>
      productsApi.list(organizationId),
  });

  const createMutation = useMutation({

    mutationFn: () =>
      purchaseOrdersApi.create(
        organizationId,
        {
          supplier_id: supplierId,
          warehouse_id: warehouseId,
          po_number: poNumber,
          notes,
          items,
        }
      ),

    onSuccess: async () => {

      await queryClient.invalidateQueries({
        queryKey: ["purchase-orders", organizationId],
      });

      setShowForm(false);
    },
  });

  const submitMutation = useMutation({
    mutationFn: (id: string) =>
      purchaseOrdersApi.submit(
        organizationId,
        id
      ),

    onSuccess: () =>
      queryClient.invalidateQueries({
        queryKey: ["purchase-orders", organizationId],
      }),
  });

  const cancelMutation = useMutation({
    mutationFn: (id: string) =>
      purchaseOrdersApi.cancel(
        organizationId,
        id
      ),

    onSuccess: () =>
      queryClient.invalidateQueries({
        queryKey: ["purchase-orders", organizationId],
      }),
  });

  const receiveMutation = useMutation({

    mutationFn: ({
      orderId,
      itemId,
      quantity,
    }: {
      orderId: string;
      itemId: string;
      quantity: number;
    }) =>
      purchaseOrdersApi.receive(
        organizationId,
        orderId,
        itemId,
        quantity
      ),

    onSuccess: async () => {

      await Promise.all([
        queryClient.invalidateQueries({
          queryKey: ["purchase-orders", organizationId],
        }),

        queryClient.invalidateQueries({
          queryKey: ["inventory", organizationId],
        }),

        queryClient.invalidateQueries({
          queryKey: ["dashboard", organizationId],
        }),
      ]);
    },
  });

  const updateItem = (
    index: number,
    data: Partial<OrderItem>
  ) => {

    setItems((current) =>
      current.map((item, i) =>
        i === index
          ? { ...item, ...data }
          : item
      )
    );
  };

  return (

    <div className="space-y-6">

      <div className="flex items-center justify-between">

        <div>
          <h1 className="text-2xl font-bold">
            Purchase orders
          </h1>

          <p className="mt-1 text-sm text-slate-500">
            Manage procurement and stock receipts.
          </p>
        </div>

        <button
          onClick={() => setShowForm(!showForm)}
          className="rounded-lg bg-blue-600 px-4 py-2 text-white"
        >
          Create order
        </button>

      </div>

      {showForm && (

        <form
          onSubmit={(e) => {
            e.preventDefault();
            createMutation.mutate();
          }}
          className="space-y-5 rounded-xl border bg-white p-5"
        >

          <div className="grid gap-3 md:grid-cols-3">

            <input
              required
              value={poNumber}
              onChange={(e) =>
                setPoNumber(e.target.value)
              }
              placeholder="PO number"
              className="rounded-lg border p-3"
            />

            <select
              required
              value={supplierId}
              onChange={(e) =>
                setSupplierId(e.target.value)
              }
              className="rounded-lg border p-3"
            >
              <option value="">Select supplier</option>

              {suppliers.data
                ?.filter((s) => s.is_active)
                .map((s) => (
                  <option key={s.id} value={s.id}>
                    {s.name}
                  </option>
                ))}

            </select>

            <select
              required
              value={warehouseId}
              onChange={(e) =>
                setWarehouseId(e.target.value)
              }
              className="rounded-lg border p-3"
            >
              <option value="">Select warehouse</option>

              {warehouses.data
                ?.filter((w) => w.is_active)
                .map((w) => (
                  <option key={w.id} value={w.id}>
                    {w.name}
                  </option>
                ))}

            </select>

          </div>

          <h3 className="font-semibold">
            Order items
          </h3>

          {items.map((item, index) => (

            <div
              key={index}
              className="grid gap-3 rounded-lg bg-slate-50 p-4 md:grid-cols-4"
            >

              <select
                required
                value={item.product_id}
                onChange={(e) =>
                  updateItem(index, {
                    product_id: e.target.value,
                  })
                }
                className="rounded-lg border bg-white p-3"
              >
                <option value="">Select product</option>

                {products.data
                  ?.filter((p) => p.is_active)
                  .map((p) => (
                    <option key={p.id} value={p.id}>
                      {p.title}
                    </option>
                  ))}

              </select>

              <input
                type="number"
                min="0.001"
                step="0.001"
                required
                value={item.quantity}
                onChange={(e) =>
                  updateItem(index, {
                    quantity: Number(e.target.value),
                  })
                }
                className="rounded-lg border p-3"
                placeholder="Quantity"
              />

              <input
                type="number"
                min="0"
                step="0.01"
                required
                value={item.unit_cost}
                onChange={(e) =>
                  updateItem(index, {
                    unit_cost: Number(e.target.value),
                  })
                }
                className="rounded-lg border p-3"
                placeholder="Unit cost"
              />

              <button
                type="button"
                disabled={items.length === 1}
                onClick={() =>
                  setItems((current) =>
                    current.filter((_, i) => i !== index)
                  )
                }
                className="rounded-lg border border-red-200 text-red-600"
              >
                Remove item
              </button>

            </div>

          ))}

          <button
            type="button"
            onClick={() =>
              setItems((current) => [
                ...current,
                {
                  product_id: "",
                  quantity: 1,
                  unit_cost: 0,
                },
              ])
            }
            className="text-sm font-medium text-blue-600"
          >
            + Add another product
          </button>

          <textarea
            value={notes}
            onChange={(e) => setNotes(e.target.value)}
            placeholder="Order notes"
            className="w-full rounded-lg border p-3"
          />

          <button
            disabled={createMutation.isPending}
            className="rounded-lg bg-blue-600 px-5 py-3 text-white"
          >
            {createMutation.isPending
              ? "Creating..."
              : "Create purchase order"}
          </button>

          {createMutation.isError && (
            <p className="text-sm text-red-600">
              {createMutation.error.message}
            </p>
          )}

        </form>

      )}

      {orders.isLoading ? (

        <p>Loading orders...</p>

      ) : orders.isError ? (

        <p className="text-red-600">
          {orders.error.message}
        </p>

      ) : (

        <div className="overflow-x-auto rounded-xl border bg-white">

          <table className="w-full text-left text-sm">

            <thead className="bg-slate-50 text-slate-500">
              <tr>
                <th className="p-4">PO number</th>
                <th className="p-4">Supplier</th>
                <th className="p-4">Status</th>
                <th className="p-4">Items</th>
                <th className="p-4">Actions</th>
              </tr>
            </thead>

            <tbody>

              {orders.data?.map((order) => (

                <tr
                  key={order.id}
                  className="border-t align-top"
                >

                  <td className="p-4 font-medium">
                    {order.po_number}
                  </td>

                  <td className="p-4">
                    {suppliers.data?.find(
                      (s) => s.id === order.supplier_id
                    )?.name ?? order.supplier_id}
                  </td>

                  <td className="p-4">
                    {order.status}
                  </td>

                  <td className="p-4">
                    {order.items.length}
                  </td>

                  <td className="p-4">

                    <div className="flex flex-wrap gap-2">

                      {order.status === "draft" && (

                        <button
                          onClick={() =>
                            submitMutation.mutate(order.id)
                          }
                          className="text-blue-600"
                        >
                          Submit
                        </button>

                      )}

                      {order.status === "draft" && (

                        <button
                          onClick={() =>
                            cancelMutation.mutate(order.id)
                          }
                          className="text-red-600"
                        >
                          Cancel
                        </button>

                      )}

                      {order.items.map((item) => {

                        const remaining =
                          Number(item.quantity) -
                          Number(item.received_quantity) -
                          Number(item.cancelled_quantity);

                        if (
                          remaining <= 0 ||
                          !["submitted", "partially_received"].includes(
                            order.status
                          )
                        ) {
                          return null;
                        }

                        return (
                          <button
                            key={item.id}
                            onClick={() => {

                              const raw = window.prompt(
                                `Remaining quantity: ${remaining}. How many units are you receiving?`
                              );

                              if (raw === null) return;

                              const quantity = Number(raw);

                              if (
                                !Number.isFinite(quantity) ||
                                quantity <= 0 ||
                                quantity > remaining
                              ) {
                                window.alert(
                                  "Enter a valid quantity within the remaining amount."
                                );
                                return;
                              }

                              receiveMutation.mutate({
                                orderId: order.id,
                                itemId: item.id,
                                quantity,
                              });
                            }}
                            className="text-green-600"
                          >
                            Receive {remaining}
                          </button>
                        );
                      })}

                    </div>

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
