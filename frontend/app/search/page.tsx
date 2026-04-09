"use client";

import { useState, useCallback } from "react";
import useSWR from "swr";
import { api } from "@/lib/api";
import { FeedCard, FeedItem } from "@/components/feed-card";
import { Input } from "@/components/ui/input";
import { Button } from "@/components/ui/button";
import { Search, RefreshCw, ArrowLeft } from "lucide-react";
import { useRouter } from "next/navigation";

interface SearchMeta {
  page: number;
  size: number;
  total: number;
  query: string;
}

const PAGE_SIZE = 20;

function highlight(text: string, query: string): React.ReactNode {
  if (!query.trim() || !text) return text;
  const parts = text.split(new RegExp(`(${query.replace(/[.*+?^${}()|[\]\\]/g, "\\$&")})`, "gi"));
  return parts.map((part, i) =>
    part.toLowerCase() === query.toLowerCase() ? (
      <mark key={i} className="bg-yellow-200 text-zinc-900 rounded px-0.5">
        {part}
      </mark>
    ) : (
      part
    )
  );
}

export default function SearchPage() {
  const router = useRouter();
  const [inputValue, setInputValue] = useState("");
  const [query, setQuery] = useState("");
  const [page, setPage] = useState(1);
  const [allItems, setAllItems] = useState<FeedItem[]>([]);
  const [loadedPages, setLoadedPages] = useState<Set<number>>(new Set());

  const searchUrl =
    query.trim()
      ? `/api/v1/search?q=${encodeURIComponent(query)}&page=${page}&size=${PAGE_SIZE}`
      : null;

  const { data, isLoading } = useSWR<{ data: FeedItem[]; meta: SearchMeta }>(
    searchUrl,
    (url: string) => api.get(url).then((r) => r.data),
    {
      onSuccess(data) {
        if (!loadedPages.has(page)) {
          setAllItems((prev) => (page === 1 ? data.data : [...prev, ...data.data]));
          setLoadedPages((prev) => new Set(prev).add(page));
        }
      },
    }
  );

  const meta = data?.meta;
  const hasMore = meta ? allItems.length < meta.total : false;

  const handleSearch = useCallback(() => {
    const q = inputValue.trim();
    if (!q) return;
    setQuery(q);
    setPage(1);
    setAllItems([]);
    setLoadedPages(new Set());
  }, [inputValue]);

  return (
    <div className="min-h-screen bg-zinc-50">
      <div className="max-w-2xl mx-auto py-8 px-4">
        {/* Header */}
        <div className="flex items-center gap-3 mb-6">
          <button
            onClick={() => router.push("/feed")}
            className="text-zinc-400 hover:text-zinc-700"
          >
            <ArrowLeft className="w-5 h-5" />
          </button>
          <h1 className="text-xl font-bold text-zinc-900">搜索</h1>
        </div>

        {/* Search bar */}
        <div className="flex gap-2 mb-6">
          <Input
            placeholder="搜索文章标题、内容、摘要…"
            value={inputValue}
            onChange={(e) => setInputValue(e.target.value)}
            onKeyDown={(e) => e.key === "Enter" && handleSearch()}
            className="flex-1"
            autoFocus
          />
          <Button onClick={handleSearch} disabled={!inputValue.trim()}>
            <Search className="w-4 h-4 mr-1" />
            搜索
          </Button>
        </div>

        {/* Results */}
        {!query ? (
          <div className="text-center py-16 text-zinc-400">
            <Search className="w-8 h-8 mx-auto mb-3 opacity-30" />
            <p>输入关键词开始搜索</p>
            <p className="text-sm mt-1">支持中英文全文搜索</p>
          </div>
        ) : isLoading && allItems.length === 0 ? (
          <div className="flex items-center gap-2 text-zinc-400 py-16 justify-center">
            <RefreshCw className="w-4 h-4 animate-spin" />
            搜索中…
          </div>
        ) : allItems.length === 0 ? (
          <div className="text-center py-16 text-zinc-400">
            <p>没有找到相关文章</p>
            <p className="text-sm mt-1">尝试换个关键词</p>
          </div>
        ) : (
          <>
            <p className="text-sm text-zinc-500 mb-4">
              找到 <span className="font-medium text-zinc-700">{meta?.total}</span> 篇文章
            </p>
            <div className="space-y-4">
              {allItems.map((item) => (
                <FeedCard
                  key={item.id}
                  item={{
                    ...item,
                    title: item.title,
                    ai_summary: item.ai_summary,
                  }}
                  feedKey={searchUrl ?? ""}
                />
              ))}

              {hasMore && (
                <div className="flex justify-center pt-4">
                  <Button
                    variant="outline"
                    onClick={() => setPage((p) => p + 1)}
                    disabled={isLoading}
                  >
                    {isLoading ? (
                      <><RefreshCw className="w-4 h-4 mr-2 animate-spin" />加载中</>
                    ) : (
                      "加载更多"
                    )}
                  </Button>
                </div>
              )}
            </div>
          </>
        )}
      </div>
    </div>
  );
}
