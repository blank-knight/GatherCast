"use client";

import { useState } from "react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { api } from "@/lib/api";
import { ExternalLink, Star, Check, ChevronDown, ChevronUp } from "lucide-react";
import { mutate } from "swr";

export interface FeedItem {
  id: number;
  source_id: number;
  title: string;
  content: string | null;
  url: string;
  author: string | null;
  published_at: string | null;
  fetched_at: string;
  full_content_fetched: boolean;
  ai_summary: string | null;
  ai_tags: string[];
  relevance_score: number;
  is_read: boolean;
  is_starred: boolean;
}

interface FeedCardProps {
  item: FeedItem;
  feedKey: string;
}

export function FeedCard({ item, feedKey }: FeedCardProps) {
  const [expanded, setExpanded] = useState(false);

  const displaySummary = item.ai_summary ?? item.content;
  const aiPending = !item.ai_summary;

  const handleRead = async () => {
    await api.post(`/api/v1/feed/${item.id}/read`);
    mutate(feedKey);
  };

  const handleStar = async () => {
    await api.post(
      `/api/v1/feed/${item.id}/${item.is_starred ? "unstar" : "star"}`
    );
    mutate(feedKey);
  };

  const timeLabel = item.published_at
    ? new Date(item.published_at).toLocaleString("zh-CN", {
        month: "short",
        day: "numeric",
        hour: "2-digit",
        minute: "2-digit",
      })
    : new Date(item.fetched_at).toLocaleString("zh-CN", {
        month: "short",
        day: "numeric",
        hour: "2-digit",
        minute: "2-digit",
      });

  return (
    <div
      className={`rounded-xl border bg-white p-5 shadow-sm transition-all ${
        item.is_read ? "opacity-60" : ""
      }`}
    >
      {/* Header */}
      <div className="flex items-start justify-between gap-3">
        <button
          className="flex-1 text-left"
          onClick={() => {
            setExpanded((v) => !v);
            if (!item.is_read) handleRead();
          }}
        >
          <h3 className="font-semibold text-zinc-900 leading-snug hover:text-zinc-700">
            {item.title}
          </h3>
        </button>
        <div className="flex items-center gap-1 shrink-0">
          <Button
            variant="ghost"
            size="sm"
            onClick={handleStar}
            className={item.is_starred ? "text-yellow-500" : "text-zinc-400"}
          >
            <Star className="w-4 h-4" fill={item.is_starred ? "currentColor" : "none"} />
          </Button>
          <a
            href={item.url}
            target="_blank"
            rel="noopener noreferrer"
            className="inline-flex items-center justify-center h-8 w-8 rounded-md text-zinc-400 hover:text-zinc-600 hover:bg-zinc-100"
          >
            <ExternalLink className="w-4 h-4" />
          </a>
        </div>
      </div>

      {/* Meta */}
      <div className="flex items-center gap-2 mt-1 text-xs text-zinc-400">
        <span>{timeLabel}</span>
        {item.author && <span>· {item.author}</span>}
        {aiPending && (
          <Badge variant="secondary" className="text-xs py-0">
            AI 处理中
          </Badge>
        )}
      </div>

      {/* Tags */}
      {item.ai_tags.length > 0 && (
        <div className="flex flex-wrap gap-1 mt-2">
          {item.ai_tags.map((tag) => (
            <Badge key={tag} variant="outline" className="text-xs">
              {tag}
            </Badge>
          ))}
        </div>
      )}

      {/* Summary (collapsed) */}
      {!expanded && displaySummary && (
        <p className="text-sm text-zinc-600 mt-2 line-clamp-2 leading-relaxed">
          {displaySummary}
        </p>
      )}

      {/* Expanded content */}
      {expanded && (
        <div className="mt-3 text-sm text-zinc-700 leading-relaxed whitespace-pre-wrap border-t pt-3">
          {item.ai_summary ? (
            <>
              <p className="text-xs font-medium text-zinc-400 mb-1">AI 摘要</p>
              <p>{item.ai_summary}</p>
            </>
          ) : (
            item.content && <p>{item.content}</p>
          )}
        </div>
      )}

      {/* Expand toggle */}
      <button
        onClick={() => setExpanded((v) => !v)}
        className="mt-2 flex items-center gap-1 text-xs text-zinc-400 hover:text-zinc-600"
      >
        {expanded ? (
          <>
            <ChevronUp className="w-3 h-3" /> 收起
          </>
        ) : (
          <>
            <ChevronDown className="w-3 h-3" /> 展开
          </>
        )}
      </button>
    </div>
  );
}
