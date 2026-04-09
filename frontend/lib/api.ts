import axios from "axios";

// Use relative path — Next.js rewrites /api/* → http://localhost:8000/api/*
const API_BASE_URL = "";

export const api = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    "Content-Type": "application/json",
  },
  timeout: 10000,
});

api.interceptors.response.use(
  (response) => response,
  (error) => {
    const message = error.response?.data?.error || error.message || "Unknown error";
    return Promise.reject(new Error(message));
  }
);
