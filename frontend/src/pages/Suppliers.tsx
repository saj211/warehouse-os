import { useState } from "react";

import {
  useMutation,
  useQuery,
  useQueryClient,
} from "@tanstack/react-query";

import { suppliersApi } from "../api/endpoints";

import { useOrganization } from "../hooks/useOrganization";

import type { SupplierCreate } from "../types";

export default function Suppliers() {

  const { organizationId } = useOrganization();

  const queryClient = useQueryClient();

  const [showForm, setShowForm] = useState(false);

  const [form, setForm] = useState<SupplierCreate>({
    code: "",
    name: "",
    contact_person: "",
    email: "",
    phone: "",
    address: "",
    notes: "",
  });

  const suppliers = useQuery({
    queryKey: ["suppliers", organizationId],
    queryFn: () =>
      suppliersApi.list(organizationId),
  });

  const createMutation = useMutation({
    mutationFn: () =>
      suppliersApi.create(
        organizationId,
        form
      ),

    onSuccess: async () => {

      await queryClient.invalidateQueries({
        queryKey: ["suppliers", organizationId],
      });

      setShowForm(false);
    },
  });

  const deactivateMutation = useMutation({
    mutationFn: (id: string) =>
      suppliersApi.deactivate(
        organizationId,
        id
      ),

    onSuccess: () =>
      queryClient.invalidateQueries({
        queryKey: ["suppliers", organizationId],
      }),
  });

  return (

    <div className="space-y-6">

      <div className="flex items-center justify-between">

        <div>
          <h1 className="text-2xl font-bold">
            Suppliers
          </h1>

          <p className="mt-1 text-sm text-slate-500">
            Manage your supplier relationships.
          </p>
        </div>

        <button
          onClick={() => setShowForm(!showForm)}
          className="rounded-lg bg-blue-600 px-4 py-2 text-white"
        >
          Add supplier
        </button>

      </div>

      {showForm && (

        <form
          onSubmit={(e) => {
            e.preventDefault();
            createMutation.mutate();
          }}
          className="grid gap-3 rounded-xl border bg-white p-5 md:grid-cols-2"
        >

          {(
            [
              "code",
              "name",
              "contact_person",
              "email",
              "phone",
              "address",
              "notes",
            ] as const
          ).map((field) => (

            <input
              key={field}
              required={
                field === "code" ||
                field === "name"
              }
              type={field === "email" ? "email" : "text"}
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
            className="rounded-lg bg-blue-600 p-3 text-white md:col-span-2"
          >
            Create supplier
          </button>

          {createMutation.isError && (
            <p className="text-sm text-red-600 md:col-span-2">
              {createMutation.error.message}
            </p>
          )}

        </form>

      )}

      {suppliers.isLoading ? (

        <p>Loading suppliers...</p>

      ) : suppliers.isError ? (

        <p className="text-red-600">
          {suppliers.error.message}
        </p>

      ) : (

        <div className="overflow-x-auto rounded-xl border bg-white">

          <table className="w-full text-left text-sm">

            <thead className="bg-slate-50 text-slate-500">
              <tr>
                <th className="p-4">Code</th>
                <th className="p-4">Supplier</th>
                <th className="p-4">Contact</th>
                <th className="p-4">Email</th>
                <th className="p-4">Phone</th>
                <th className="p-4">Action</th>
              </tr>
            </thead>

            <tbody>

              {suppliers.data?.map((supplier) => (

                <tr
                  key={supplier.id}
                  className="border-t"
                >

                  <td className="p-4">
                    {supplier.code}
                  </td>

                  <td className="p-4 font-medium">
                    {supplier.name}
                  </td>

                  <td className="p-4">
                    {supplier.contact_person ?? "—"}
                  </td>

                  <td className="p-4">
                    {supplier.email ?? "—"}
                  </td>

                  <td className="p-4">
                    {supplier.phone ?? "—"}
                  </td>

                  <td className="p-4">

                    {supplier.is_active && (

                      <button
                        disabled={deactivateMutation.isPending}
                        onClick={() =>
                          deactivateMutation.mutate(
                            supplier.id
                          )
                        }
                        className="text-red-600"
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
