import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "GatherCast",
  description: "信息聚合 · 内容分发",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="zh-CN" className="h-full antialiased">
      <body className="min-h-full flex flex-col font-sans">{children}</body>
    </html>
  );
}
