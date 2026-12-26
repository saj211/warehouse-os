import axios from "axios";

const baseURL =
  import.meta.env.VITE_API_BASE_URL || "/api/v1";

export const api = axios.create({
  baseURL,
  timeout: 20000,
  headers: {
    "Content-Type": "application/json",
  },
});

api.interceptors.response.use(
  (response) => response,

  (error) => {
    const message =
      error.response?.data?.detail ||
      error.message ||
      "An unexpected API error occurred.";

    return Promise.reject(
      new Error(message)
    );
  }
);
