"use client";

import { useEffect, useState } from "react";
import useSWR, { mutate } from "swr";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Badge } from "@/components/ui/badge";
import { Switch } from "@/components/ui/switch";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
  DialogTrigger,
} from "@/components/ui/dialog";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { api } from "@/lib/api";
import { Plus, Trash2, RefreshCw } from "lucide-react";

interface Source {
  id: number;
  name: string;
  type: string;
  url: string;
  tags: string[];
  fetch_interval_minutes: number;
  is_active: boolean;
  last_fetched_at: string | null;
  created_at: string;
}

const fetcher = (url: string) => api.get(url).then((r) => r.data.data);

const TYPE_LABELS: Record<string, string> = {
  rss: "RSS/Atom",
  webpage: "网页爬取",
  xiaohongshu: "小红书",
};

export default function SourcesPage() {
  const { data: sources = [], isLoading } = useSWR<Source[]>(
    "/api/v1/sources",
    fetcher
  );
  const [open, setOpen] = useState(false);
  const [form, setForm] = useState({
    name: "",
    type: "rss",
    url: "",
    tags: "",
    fetch_interval_minutes: 60,
  });
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState("");
  const [fetchingAll, setFetchingAll] = useState(false);

  const handleCreate = async () => {
    setError("");
    setSubmitting(true);
    try {
      await api.post("/api/v1/sources", {
        ...form,
        tags: form.tags
          .split(",")
          .map((t) => t.trim())
          .filter(Boolean),
      });
      await mutate("/api/v1/sources");
      setOpen(false);
      setForm({ name: "", type: "rss", url: "", tags: "", fetch_interval_minutes: 60 });
    } catch (e: any) {
      setError(e.message || "创建失败");
    } finally {
      setSubmitting(false);
    }
  };

  const handleToggle = async (source: Source) => {
    await api.patch(`/api/v1/sources/${source.id}`, {
      is_active: !source.is_active,
    });
    await mutate("/api/v1/sources");
  };

  const handleDelete = async (id: number) => {
    if (!confirm("确认删除该信息源？")) return;
    await api.delete(`/api/v1/sources/${id}`);
    await mutate("/api/v1/sources");
  };

  const handleFetch = async (id: number) => {
    try {
      await api.post(`/api/v1/sources/${id}/fetch`);
      alert("抓取已触发，请稍候查看结果");
      // 延迟刷新列表，让抓取有时间完成
      setTimeout(() => {
        mutate("/api/v1/sources");
      }, 3000);
    } catch (e: any) {
      alert("抓取失败：" + (e.message || "未知错误"));
    }
  };

  const handleFetchAll = async () => {
    if (!confirm("确认更新所有信息源？这可能需要一些时间。")) return;
    
    setFetchingAll(true);
    try {
      const response = await api.post("/api/v1/sources/fetch-all");
      const sourceCount = response.data.data.source_count;
      alert(`已触发 ${sourceCount} 个信息源的抓取，请稍候查看结果`);
      // 延迟刷新列表，让抓取有时间完成
      setTimeout(() => {
        mutate("/api/v1/sources");
      }, 5000);
    } catch (e: any) {
      alert("抓取失败：" + (e.message || "未知错误"));
    } finally {
      setFetchingAll(false);
    }
  };

  return (
    <div className="flex h-screen bg-zinc-50">
      {/* Sidebar */}
      <aside className="w-64 shrink-0 border-r bg-white flex flex-col">
        <div className="p-4 border-b">
          <h2 className="font-semibold text-zinc-900 text-sm">GatherCast</h2>
        </div>

        <nav className="p-3 space-y-1">
          <a
            href="/feed"
            className="block px-3 py-2 text-sm text-zinc-600 hover:bg-zinc-50 rounded-lg"
          >
            全部文章
          </a>
          <a
            href="/sources"
            className="block px-3 py-2 text-sm bg-zinc-100 text-zinc-900 font-medium rounded-lg"
          >
            管理信息源
          </a>
          <a
            href="/preferences"
            className="block px-3 py-2 text-sm text-zinc-600 hover:bg-zinc-50 rounded-lg"
          >
            兴趣偏好
          </a>
        </nav>

        <div className="mt-auto p-3 border-t">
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
        </div>
      </aside>

      {/* Main */}
      <main className="flex-1 overflow-y-auto">
        <div className="max-w-5xl mx-auto py-8 px-4">
          <div className="flex items-center justify-between mb-6">
            <h1 className="text-2xl font-bold text-zinc-900">信息源管理</h1>
            <div className="flex items-center gap-2">
              <Button
                variant="outline"
                size="sm"
                onClick={handleFetchAll}
                disabled={fetchingAll}
              >
                {fetchingAll ? (
                  <><RefreshCw className="w-4 h-4 mr-2 animate-spin" />更新中...</>
                ) : (
                  <><RefreshCw className="w-4 h-4 mr-2" />更新所有</>
                )}
              </Button>
              <Dialog open={open} onOpenChange={setOpen}>
                <DialogTrigger render={<Button />}>
                  <Plus className="w-4 h-4 mr-2" />
                  添加信息源
                </DialogTrigger>
                <DialogContent className="sm:max-w-md">
                  <DialogHeader>
                    <DialogTitle>添加信息源</DialogTitle>
                  </DialogHeader>
                  <div className="space-y-4 pt-2">
                    <div className="space-y-1">
                      <Label>名称</Label>
                      <Input
                        placeholder="例：科技日报 RSS"
                        value={form.name}
                        onChange={(e) => setForm({ ...form, name: e.target.value })}
                      />
                    </div>
                    <div className="space-y-1">
                      <Label>类型</Label>
                      <Select
                        value={form.type}
                        onValueChange={(v) => setForm({ ...form, type: v ?? form.type })}
                      >
                        <SelectTrigger>
                          <SelectValue />
                        </SelectTrigger>
                        <SelectContent>
                          <SelectItem value="rss">RSS / Atom</SelectItem>
                          <SelectItem value="webpage">网页爬取</SelectItem>
                          <SelectItem value="xiaohongshu">小红书</SelectItem>
                        </SelectContent>
                      </Select>
                    </div>
                    <div className="space-y-1">
                      <Label>URL</Label>
                      <Input
                        placeholder="https://example.com/feed.xml"
                        value={form.url}
                        onChange={(e) => setForm({ ...form, url: e.target.value })}
                      />
                    </div>
                    <div className="space-y-1">
                      <Label>标签（逗号分隔）</Label>
                      <Input
                        placeholder="AI, 科技, 投资"
                        value={form.tags}
                        onChange={(e) => setForm({ ...form, tags: e.target.value })}
                      />
                    </div>
                    <div className="space-y-1">
                      <Label>抓取频率（分钟）</Label>
                      <Input
                        type="number"
                        min={5}
                        value={form.fetch_interval_minutes}
                        onChange={(e) =>
                          setForm({
                            ...form,
                            fetch_interval_minutes: Number(e.target.value),
                          })
                        }
                      />
                    </div>
                    {error && <p className="text-sm text-red-500">{error}</p>}
                    <div className="flex justify-end gap-2 pt-2">
                      <Button variant="outline" onClick={() => setOpen(false)}>
                        取消
                      </Button>
                      <Button onClick={handleCreate} disabled={submitting || !form.name || !form.url}>
                        {submitting ? "创建中..." : "创建"}
                      </Button>
                    </div>
                  </div>
                </DialogContent>
              </Dialog>
            </div>
          </div>

          {isLoading ? (
            <div className="flex items-center gap-2 text-zinc-500">
              <RefreshCw className="w-4 h-4 animate-spin" />
              加载中...
            </div>
          ) : sources.length === 0 ? (
            <div className="text-center py-16 text-zinc-400">
              <p className="text-lg">还没有信息源</p>
              <p className="text-sm mt-1">点击「添加信息源」开始</p>
            </div>
          ) : (
            <Table>
              <TableHeader>
                <TableRow>
                  <TableHead>名称</TableHead>
                  <TableHead>类型</TableHead>
                  <TableHead>标签</TableHead>
                  <TableHead>频率</TableHead>
                  <TableHead>最近抓取</TableHead>
                  <TableHead>启用</TableHead>
                  <TableHead className="w-16"></TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {sources.map((source) => (
                  <TableRow key={source.id}>
                    <TableCell className="font-medium">
                      <div>{source.name}</div>
                      <div className="text-xs text-zinc-400 truncate max-w-xs">
                        {source.url}
                      </div>
                    </TableCell>
                    <TableCell>
                      <Badge variant="secondary">
                        {TYPE_LABELS[source.type] || source.type}
                      </Badge>
                    </TableCell>
                    <TableCell>
                      <div className="flex flex-wrap gap-1">
                        {source.tags.map((tag) => (
                          <Badge key={tag} variant="outline" className="text-xs">
                            {tag}
                          </Badge>
                        ))}
                      </div>
                    </TableCell>
                    <TableCell>{source.fetch_interval_minutes} 分钟</TableCell>
                    <TableCell className="text-zinc-500 text-sm">
                      {source.last_fetched_at
                        ? new Date(source.last_fetched_at).toLocaleString("zh-CN")
                        : "从未"}
                    </TableCell>
                    <TableCell>
                      <Switch
                        checked={source.is_active}
                        onCheckedChange={() => handleToggle(source)}
                      />
                    </TableCell>
                    <TableCell>
                      <div className="flex gap-2">
                        <Button
                          variant="ghost"
                          size="sm"
                          onClick={() => handleFetch(source.id)}
                          className="text-blue-500 hover:text-blue-600"
                        >
                          <RefreshCw className="w-4 h-4" />
                        </Button>
                        <Button
                          variant="ghost"
                          size="sm"
                          onClick={() => handleDelete(source.id)}
                          className="text-red-500 hover:text-red-600"
                        >
                          <Trash2 className="w-4 h-4" />
                        </Button>
                      </div>
                    </TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          )}
        </div>
      </main>
    </div>
  );
}
