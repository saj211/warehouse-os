import { useState } from "react";

import {
  useMutation,
  useQuery,
  useQueryClient,
} from "@tanstack/react-query";

import { productsApi } from "../api/endpoints";

import { useOrganization } from "../hooks/useOrganization";

import type { ProductCreate } from "../types";

export default function Products() {

  const { organizationId } = useOrganization();

  const queryClient = useQueryClient();

  const [showForm, setShowForm] = useState(false);

  const [form, setForm] = useState<ProductCreate>({
    sku: "",
    title: "",
    description: "",
    purchase_price: 0,
    selling_price: 0,
  });

  const products = useQuery({
    queryKey: ["products", organizationId],
    queryFn: () =>
      productsApi.list(organizationId),
  });

  const createMutation = useMutation({
    mutationFn: () =>
      productsApi.create(
        organizationId,
        form
      ),

    onSuccess: async () => {
      await queryClient.invalidateQueries({
        queryKey: ["products", organizationId],
      });

      setShowForm(false);

      setForm({
        sku: "",
        title: "",
        description: "",
        purchase_price: 0,
        selling_price: 0,
      });
    },
  });

  const deactivateMutation = useMutation({
    mutationFn: (id: string) =>
      productsApi.deactivate(
        organizationId,
        id
      ),

    onSuccess: () =>
      queryClient.invalidateQueries({
        queryKey: ["products", organizationId],
      }),
  });

  return (

    <div className="space-y-6">

      <div className="flex flex-wrap items-center justify-between gap-3">

        <div>
          <h1 className="text-2xl font-bold">
            Products
          </h1>

          <p className="mt-1 text-sm text-slate-500">
            Manage your product catalog.
          </p>
        </div>

        <button
          onClick={() => setShowForm(!showForm)}
          className="rounded-lg bg-blue-600 px-4 py-2.5 text-sm font-medium text-white"
        >
          {showForm ? "Close form" : "Add product"}
        </button>

      </div>

      {showForm && (

        <form
          onSubmit={(e) => {
            e.preventDefault();
            createMutation.mutate();
          }}
          className="grid gap-4 rounded-xl border bg-white p-6 md:grid-cols-2"
        >

          <input
            required
            placeholder="SKU"
            value={form.sku}
            onChange={(e) =>
              setForm({
                ...form,
                sku: e.target.value,
              })
            }
            className="rounded-lg border p-3"
          />

          <input
            required
            placeholder="Product title"
            value={form.title}
            onChange={(e) =>
              setForm({
                ...form,
                title: e.target.value,
              })
            }
            className="rounded-lg border p-3"
          />

          <input
            type="number"
            min="0"
            step="0.01"
            required
            placeholder="Purchase price"
            value={form.purchase_price}
            onChange={(e) =>
              setForm({
                ...form,
                purchase_price: Number(e.target.value),
              })
            }
            className="rounded-lg border p-3"
          />

          <input
            type="number"
            min="0"
            step="0.01"
            required
            placeholder="Selling price"
            value={form.selling_price}
            onChange={(e) =>
              setForm({
                ...form,
                selling_price: Number(e.target.value),
              })
            }
            className="rounded-lg border p-3"
          />

          <textarea
            placeholder="Description"
            value={form.description}
            onChange={(e) =>
              setForm({
                ...form,
                description: e.target.value,
              })
            }
            className="rounded-lg border p-3 md:col-span-2"
          />

          <button
            type="submit"
            disabled={createMutation.isPending}
            className="rounded-lg bg-blue-600 p-3 text-white md:col-span-2"
          >
            {createMutation.isPending
              ? "Creating..."
              : "Create product"}
          </button>

          {createMutation.isError && (
            <p className="text-sm text-red-600 md:col-span-2">
              {createMutation.error.message}
            </p>
          )}

        </form>

      )}

      {products.isLoading ? (

        <p>Loading products...</p>

      ) : products.isError ? (

        <p className="text-red-600">
          {products.error.message}
        </p>

      ) : (

        <div className="overflow-x-auto rounded-xl border bg-white">

          <table className="w-full text-left text-sm">

            <thead className="bg-slate-50 text-slate-500">
              <tr>
                <th className="p-4">SKU</th>
                <th className="p-4">Product</th>
                <th className="p-4">Purchase</th>
                <th className="p-4">Selling</th>
                <th className="p-4">Status</th>
                <th className="p-4">Action</th>
              </tr>
            </thead>

            <tbody>

              {products.data?.map((product) => (

                <tr
                  key={product.id}
                  className="border-t"
                >

                  <td className="p-4 font-medium">
                    {product.sku}
                  </td>

                  <td className="p-4">
                    {product.title}
                  </td>

                  <td className="p-4">
                    {product.purchase_price}
                  </td>

                  <td className="p-4">
                    {product.selling_price}
                  </td>

                  <td className="p-4">
                    {product.is_active
                      ? "Active"
                      : "Inactive"}
                  </td>

                  <td className="p-4">
                    {product.is_active && (
                      <button
                        disabled={deactivateMutation.isPending}
                        onClick={() =>
                          deactivateMutation.mutate(
                            product.id
                          )
                        }
                        className="text-red-600 hover:underline"
                      >
                        Deactivate
                      </button>
                    )}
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
