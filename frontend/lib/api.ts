import axios from "axios";

// Use relative path — Next.js rewrites /api/* → http://localhost:8000/api/*
const API_BASE_URL = "";

export const api = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    "Content-Type": "application/json",
  },
  timeout: 30000, // 增加到30秒
});

api.interceptors.response.use(
  (response) => response,
  (error) => {
    // 保留原始错误对象，不重写它
    return Promise.reject(error);
  }
);
