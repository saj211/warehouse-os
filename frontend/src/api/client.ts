import axios from "axios";
import { getSession, signOut } from "../auth";

export const api = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL || "/api/v1",
  timeout: 75000, // the assistant can take a while
  headers: { "Content-Type": "application/json" },
});

api.interceptors.request.use((config) => {
  const token = getSession()?.token;
  if (token) config.headers.Authorization = `Bearer ${token}`;
  return config;
});

api.interceptors.response.use(
  (response) => response,
  (error) => {
    // An expired session goes back to the sign-in screen.
    if (error.response?.status === 401 && getSession()) signOut();

    const detail = error.response?.data?.detail;
    const message = Array.isArray(detail)
      ? detail.map((d) => `${d.loc?.at(-1)}: ${d.msg}`).join(", ")
      : detail || error.message || "Something went wrong.";

    return Promise.reject(new Error(message));
  }
);
