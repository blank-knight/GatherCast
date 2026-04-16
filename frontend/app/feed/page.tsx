"use client";

import { useState, useCallback } from "react";
import useSWR from "swr";
import { api } from "@/lib/api";
import { FeedCard, FeedItem } from "@/components/feed-card";
import { Checkbox } from "@/components/ui/checkbox";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { useFeedStore } from "@/store/feed-store";
import { RefreshCw, BookOpen, Star, FileText } from "lucide-react";

interface Source {
  id: number;
  name: string;
  type: string;
  is_active: boolean;
}

interface FeedMeta {
  page: number;
  size: number;
  total: number;
}

const fetcher = (url: string) => api.get(url).then((r) => r.data);

const PAGE_SIZE = 20;

function buildFeedUrl(
  page: number,
  sourceIds: number[],
  showUnreadOnly: boolean,
  showStarredOnly: boolean
) {
  const params = new URLSearchParams();
  params.set("page", String(page));
  params.set("size", String(PAGE_SIZE));
  sourceIds.forEach((id) => params.append("source_ids", String(id)));
  if (showUnreadOnly) params.set("is_read", "false");
  if (showStarredOnly) params.set("is_starred", "true");
  return `/api/v1/feed?${params.toString()}`;
}

export default function FeedPage() {
  const [page, setPage] = useState(1);
  const [allItems, setAllItems] = useState<FeedItem[]>([]);
  const [loadedPages, setLoadedPages] = useState<Set<number>>(new Set());
  const [summarizing, setSummarizing] = useState(false);

  const { selectedSourceIds, showUnreadOnly, showStarredOnly, toggleSourceId,
          setShowUnreadOnly, setShowStarredOnly } = useFeedStore();

  const feedUrl = buildFeedUrl(page, selectedSourceIds, showUnreadOnly, showStarredOnly);
  const firstPageUrl = buildFeedUrl(1, selectedSourceIds, showUnreadOnly, showStarredOnly);

  const { data: sourcesData } = useSWR<Source[]>(
    "/api/v1/sources",
    (url: string) => api.get(url).then((r) => r.data.data)
  );
  const sources = sourcesData ?? [];

  const { data: feedData, isLoading, mutate: mutateFeed } = useSWR<{
    data: FeedItem[];
    meta: FeedMeta;
  }>(feedUrl, fetcher, {
    onSuccess(data) {
      if (!loadedPages.has(page)) {
        setAllItems((prev) => (page === 1 ? data.data : [...prev, ...data.data]));
        setLoadedPages((prev) => new Set(prev).add(page));
      }
    },
  });

  const meta = feedData?.meta;
  const hasMore = meta ? allItems.length < meta.total : false;

  const resetAndLoad = useCallback(() => {
    setPage(1);
    setAllItems([]);
    setLoadedPages(new Set());
  }, []);

  const handleSummarize = async () => {
    setSummarizing(true);
    try {
      // 增加超时时间到30秒
      const controller = new AbortController();
      const timeoutId = setTimeout(() => controller.abort(), 30000);
      
      const response = await api.get("/api/v1/ai/summarize-feed", {
        signal: controller.signal
      });
      
      clearTimeout(timeoutId);
      const summary = response.data.data.summary;
      
      // 显示总结结果
      if (summary) {
        // 使用更美观的方式显示总结
        const summaryElement = document.createElement('div');
        summaryElement.innerHTML = `
          <div style="background: #1e1e1e; color: #fff; padding: 20px; border-radius: 8px; max-width: 800px; max-height: 600px; overflow-y: auto;">
            <h3 style="margin-top: 0; font-size: 18px; font-weight: bold; margin-bottom: 15px;">信息流总结</h3>
            <div style="white-space: pre-wrap; line-height: 1.5;">${summary}</div>
          </div>
        `;
        
        // 创建模态框
        const modal = document.createElement('div');
        modal.style.cssText = `
          position: fixed; top: 0; left: 0; width: 100%; height: 100%; 
          background: rgba(0,0,0,0.7); display: flex; align-items: center; 
          justify-content: center; z-index: 10000;
        `;
        modal.appendChild(summaryElement);
        
        // 点击关闭
        modal.addEventListener('click', (e) => {
          if (e.target === modal) {
            document.body.removeChild(modal);
          }
        });
        
        document.body.appendChild(modal);
      }
    } catch (error: any) {
      console.error("Summarization error:", error);
      if (error.name === 'AbortError') {
        alert('生成总结超时，请稍后再试');
      } else {
        alert(`生成总结失败: ${error.response?.data?.error?.detail || "未知错误"}`);
      }
    } finally {
      setSummarizing(false);
    }
  };

  const handleFilterChange = (fn: () => void) => {
    fn();
    resetAndLoad();
  };

  return (
    <div className="flex h-screen bg-zinc-50">
      {/* Sidebar */}
      <aside className="w-64 shrink-0 border-r bg-white flex flex-col">
        <div className="p-4 border-b">
          <h2 className="font-semibold text-zinc-900 text-sm">GatherCast</h2>
        </div>

        <nav className="p-3 space-y-1">
          <button
            onClick={() => handleFilterChange(() => { setShowUnreadOnly(false); setShowStarredOnly(false); })}
            className={`w-full flex items-center gap-2 px-3 py-2 rounded-lg text-sm ${
              !showUnreadOnly && !showStarredOnly
                ? "bg-zinc-100 text-zinc-900 font-medium"
                : "text-zinc-600 hover:bg-zinc-50"
            }`}
          >
            <BookOpen className="w-4 h-4" />
            全部文章
            {meta && <span className="ml-auto text-xs text-zinc-400">{meta.total}</span>}
          </button>
          <button
            onClick={() => handleFilterChange(() => { setShowUnreadOnly(true); setShowStarredOnly(false); })}
            className={`w-full flex items-center gap-2 px-3 py-2 rounded-lg text-sm ${
              showUnreadOnly
                ? "bg-zinc-100 text-zinc-900 font-medium"
                : "text-zinc-600 hover:bg-zinc-50"
            }`}
          >
            <RefreshCw className="w-4 h-4" />
            未读
          </button>
          <button
            onClick={() => handleFilterChange(() => { setShowStarredOnly(true); setShowUnreadOnly(false); })}
            className={`w-full flex items-center gap-2 px-3 py-2 rounded-lg text-sm ${
              showStarredOnly
                ? "bg-zinc-100 text-zinc-900 font-medium"
                : "text-zinc-600 hover:bg-zinc-50"
            }`}
          >
            <Star className="w-4 h-4" />
            已收藏
          </button>
        </nav>

        {sources.length > 0 && (
          <div className="p-3 border-t mt-2">
            <p className="text-xs font-medium text-zinc-500 px-3 mb-2">信息源</p>
            <div className="space-y-1">
              {sources.map((source) => (
                <label
                  key={source.id}
                  className="flex items-center gap-2 px-3 py-1.5 rounded-lg cursor-pointer hover:bg-zinc-50"
                >
                  <Checkbox
                    checked={selectedSourceIds.includes(source.id)}
                    onCheckedChange={() =>
                      handleFilterChange(() => toggleSourceId(source.id))
                    }
                  />
                  <span className="text-sm text-zinc-700 truncate flex-1">
                    {source.name}
                  </span>
                  {!source.is_active && (
                    <Badge variant="secondary" className="text-xs py-0">
                      已禁用
                    </Badge>
                  )}
                </label>
              ))}
            </div>
          </div>
        )}

        <div className="mt-auto p-3 border-t">
          <a
            href="/sources"
            className="block px-3 py-2 text-sm text-zinc-500 hover:text-zinc-900 rounded-lg hover:bg-zinc-50"
          >
            管理信息源 →
          </a>
          <a
            href="/search"
            className="block px-3 py-2 text-sm text-zinc-500 hover:text-zinc-900 rounded-lg hover:bg-zinc-50"
          >
            搜索 →
          </a>
          <a
            href="/write"
            className="block px-3 py-2 text-sm text-zinc-500 hover:text-zinc-900 rounded-lg hover:bg-zinc-50"
          >
            写文章 →
          </a>
          <a
            href="/settings"
            className="block px-3 py-2 text-sm text-zinc-500 hover:text-zinc-900 rounded-lg hover:bg-zinc-50"
          >
            发布平台 →
          </a>
          <a
            href="/preferences"
            className="block px-3 py-2 text-sm text-zinc-500 hover:text-zinc-900 rounded-lg hover:bg-zinc-50"
          >
            兴趣偏好 →
          </a>
        </div>
      </aside>

      {/* Main */}
      <main className="flex-1 overflow-y-auto">
        <div className="mx-auto py-8 px-4">
          {/* Toolbar */}
          <div className="flex items-center justify-between mb-6">
            <h1 className="text-xl font-bold text-zinc-900">
              {showStarredOnly ? "已收藏" : showUnreadOnly ? "未读" : "信息流"}
            </h1>
            <div className="flex items-center gap-2">
              <Button
                variant="ghost"
                size="sm"
                onClick={() => { resetAndLoad(); mutateFeed(); }}
              >
                <RefreshCw className="w-4 h-4 mr-1" />
                刷新
              </Button>
              <Button
                variant="default"
                size="sm"
                onClick={handleSummarize}
                disabled={summarizing}
              >
                {summarizing ? (
                  <><RefreshCw className="w-4 h-4 mr-2 animate-spin" />生成总结中...</>
                ) : (
                  <><FileText className="w-4 h-4 mr-2" />一键总结</>
                )}
              </Button>
            </div>
          </div>

          {/* Feed items */}
          {isLoading && allItems.length === 0 ? (
            <div className="flex items-center gap-2 text-zinc-400 py-16 justify-center">
              <RefreshCw className="w-4 h-4 animate-spin" />
              加载中...
            </div>
          ) : allItems.length === 0 ? (
            <div className="text-center py-16 text-zinc-400">
              <p>暂无文章</p>
              <p className="text-sm mt-1">先添加信息源并等待抓取</p>
            </div>
          ) : (
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-3">
              {allItems.map((item) => (
                <FeedCard key={item.id} item={item} feedKey={firstPageUrl} />
              ))}

              {hasMore && (
                <div className="col-span-1 md:col-span-2 flex justify-center pt-4">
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
          )}
        </div>
      </main>
    </div>
  );
}
