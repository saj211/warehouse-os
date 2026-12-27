import { useState } from "react";
import { useMutation } from "@tanstack/react-query";
import { api } from "../api/client";
import { saveSession, type Session } from "../auth";

const fields = [
  { name: "full_name", label: "Your name", type: "text", signUpOnly: true },
  { name: "organization_name", label: "Business name", type: "text", signUpOnly: true },
  { name: "email", label: "Email", type: "email", signUpOnly: false },
  { name: "password", label: "Password (8+ characters)", type: "password", signUpOnly: false },
];

export default function Login() {
  const [signUp, setSignUp] = useState(false);
  const [values, setValues] = useState<Record<string, string>>({});

  const submit = useMutation({
    mutationFn: async () =>
      (await api.post<Session>(signUp ? "/auth/register" : "/auth/login", values)).data,
    onSuccess: (session) => {
      saveSession(session);
      window.location.reload();
    },
  });

  return (
    <div className="grid min-h-screen lg:grid-cols-2">
      <div className="hidden flex-col justify-end bg-ink p-14 text-white lg:flex">
        <div className="hazard mb-8 h-3 w-40" />
        <h1 className="max-w-md text-5xl font-semibold leading-tight">
          Every unit, on the right shelf.
        </h1>
        <p className="mt-5 max-w-md text-slate-300">
          Stock, purchasing and store sync for sellers with more than one place to keep things.
        </p>
      </div>

      <div className="flex items-center justify-center p-6">
        <form
          className="w-full max-w-sm space-y-4"
          onSubmit={(e) => {
            e.preventDefault();
            submit.mutate();
          }}
        >
          <h2 className="text-2xl font-semibold">
            {signUp ? "Create your workspace" : "Sign in to WarehouseOS"}
          </h2>

          {fields
            .filter((f) => signUp || !f.signUpOnly)
            .map((f) => (
              <label key={f.name} className="block text-sm font-medium">
                {f.label}
                <input
                  required
                  type={f.type}
                  minLength={f.type === "password" ? 8 : 1}
                  value={values[f.name] ?? ""}
                  onChange={(e) => setValues({ ...values, [f.name]: e.target.value })}
                  className="mt-1 w-full rounded-md border border-slate-300 bg-white p-3"
                />
              </label>
            ))}

          {submit.isError && (
            <p role="alert" className="text-sm text-red-700">{submit.error.message}</p>
          )}

          <button
            disabled={submit.isPending}
            className="w-full rounded-md bg-blue-600 p-3 font-medium text-white"
          >
            {signUp ? "Create workspace" : "Sign in"}
          </button>

          <button type="button" className="text-sm text-blue-700 underline"
            onClick={() => { setSignUp(!signUp); submit.reset(); }}>
            {signUp ? "I already have an account" : "Create a new workspace"}
          </button>
        </form>
      </div>
    </div>
  );
}
