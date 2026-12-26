import { useState } from "react";

import {
  useMutation,
  useQuery,
  useQueryClient,
} from "@tanstack/react-query";

import { warehousesApi } from "../api/endpoints";

import { useOrganization } from "../hooks/useOrganization";

import type { WarehouseCreate } from "../types";

export default function Warehouses() {

  const { organizationId } = useOrganization();

  const queryClient = useQueryClient();

  const [showForm, setShowForm] = useState(false);

  const [form, setForm] = useState<WarehouseCreate>({
    name: "",
    code: "",
    address: "",
    description: "",
  });

  const warehouses = useQuery({
    queryKey: ["warehouses", organizationId],
    queryFn: () =>
      warehousesApi.list(organizationId),
  });

  const createMutation = useMutation({
    mutationFn: () =>
      warehousesApi.create(
        organizationId,
        form
      ),

    onSuccess: async () => {

      await queryClient.invalidateQueries({
        queryKey: ["warehouses", organizationId],
      });

      setShowForm(false);

      setForm({
        name: "",
        code: "",
        address: "",
        description: "",
      });
    },
  });

  const deactivateMutation = useMutation({
    mutationFn: (id: string) =>
      warehousesApi.deactivate(
        organizationId,
        id
      ),

    onSuccess: () =>
      queryClient.invalidateQueries({
        queryKey: ["warehouses", organizationId],
      }),
  });

  return (

    <div className="space-y-6">

      <div className="flex items-center justify-between">

        <div>
          <h1 className="text-2xl font-bold">
            Warehouses
          </h1>

          <p className="mt-1 text-sm text-slate-500">
            Manage storage locations.
          </p>
        </div>

        <button
          onClick={() => setShowForm(!showForm)}
          className="rounded-lg bg-blue-600 px-4 py-2 text-white"
        >
          Add warehouse
        </button>

      </div>

      {showForm && (

        <form
          onSubmit={(e) => {
            e.preventDefault();
            createMutation.mutate();
          }}
          className="grid gap-3 rounded-xl border bg-white p-5"
        >

      {(["name", "code", "address", "description"] as const).map((field) => (

            <input
              key={field}
              required={field !== "description"}
              placeholder={field.replace("_", " ")}
              value={form[field] ?? ""}
              onChange={(e) =>
                setForm({
                  ...form,
                  [field]: e.target.value,
                })
              }
              className="rounded-lg border p-3"
            />

          ))}

          <button
            disabled={createMutation.isPending}
            className="rounded-lg bg-blue-600 p-3 text-white"
          >
            {createMutation.isPending
              ? "Saving..."
              : "Create warehouse"}
          </button>

          {createMutation.isError && (
            <p className="text-sm text-red-600">
              {createMutation.error.message}
            </p>
          )}

        </form>

      )}

      {warehouses.isLoading ? (

        <p>Loading warehouses...</p>

      ) : warehouses.isError ? (

        <p className="text-red-600">
          {warehouses.error.message}
        </p>

      ) : (

        <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">

          {warehouses.data?.map((warehouse) => (

            <div
              key={warehouse.id}
              className="rounded-xl border bg-white p-5"
            >

              <div className="flex justify-between">

                <div>
                  <h3 className="font-semibold">
                    {warehouse.name}
                  </h3>

                  <p className="mt-1 text-xs text-slate-500">
                    {warehouse.code}
                  </p>
                </div>

                <span className="text-xs text-green-600">
                  {warehouse.is_active
                    ? "Active"
                    : "Inactive"}
                </span>

              </div>

              <p className="mt-4 text-sm text-slate-600">
                {warehouse.address}
              </p>

              {warehouse.description && (
                <p className="mt-2 text-sm text-slate-400">
                  {warehouse.description}
                </p>
              )}

              {warehouse.is_active && (

                <button
                  onClick={() =>
                    deactivateMutation.mutate(
                      warehouse.id
                    )
                  }
                  className="mt-5 text-sm text-red-600"
                >
                  Deactivate
                </button>

              )}

            </div>

          ))}

        </div>

      )}

    </div>

  );
}
