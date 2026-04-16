"use client";

import { useState } from "react";
import useSWR, { mutate } from "swr";
import { api } from "@/lib/api";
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
import { ArrowLeft, Plus, Trash2, CheckCircle, XCircle } from "lucide-react";
import { useRouter } from "next/navigation";

interface Platform {
  id: number;
  name: string;
  type: string;
  is_active: boolean;
  created_at: string;
}

const fetcher = (url: string) => api.get(url).then((r) => r.data.data);

const TYPE_LABELS: Record<string, string> = {
  webhook: "Webhook",
  custom: "自定义 HTTP",
  twitter: "Twitter/X",
  xiaohongshu: "小红书",
};

const CREDENTIAL_FIELDS: Record<string, { key: string; label: string; placeholder: string }[]> = {
  webhook: [
    { key: "url", label: "Webhook URL", placeholder: "https://hooks.example.com/post" },
    { key: "token", label: "Bearer Token（可选）", placeholder: "your-token" },
  ],
  custom: [
    { key: "url", label: "目标 URL", placeholder: "https://api.example.com/post" },
    { key: "body_template", label: "Body 模板（JSON）", placeholder: '{"title":"{{title}}","content":"{{content}}"}' },
    { key: "headers", label: "请求头（JSON 字符串，可选）", placeholder: '{"X-Api-Key": "your-key"}' },
  ],
  twitter: [
    { key: "bearer_token", label: "Bearer Token", placeholder: "AAA..." },
  ],
  xiaohongshu: [
    { key: "cookie", label: "登录 Cookie", placeholder: "a1=xxx; web_session=yyy; ..." },
  ],
};

export default function SettingsPage() {
  const router = useRouter();
  const { data: platforms = [], isLoading } = useSWR<Platform[]>(
    "/api/v1/platforms",
    fetcher
  );

  const [open, setOpen] = useState(false);
  const [form, setForm] = useState<Record<string, string>>({ name: "", type: "webhook" });
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState("");
  const [testResults, setTestResults] = useState<Record<number, { ok: boolean; message?: string }>>({});

  const credFields = CREDENTIAL_FIELDS[form.type] ?? [];

  const handleCreate = async () => {
    setError("");
    setSubmitting(true);
    const { name, type, ...rest } = form;
    const credentials: Record<string, string> = {};
    credFields.forEach((f) => { if (rest[f.key]) credentials[f.key] = rest[f.key]; });
    try {
      await api.post("/api/v1/platforms", { name, type, credentials });
      await mutate("/api/v1/platforms");
      setOpen(false);
      setForm({ name: "", type: "webhook" });
    } catch (e: any) {
      setError(e.message || "创建失败");
    } finally {
      setSubmitting(false);
    }
  };

  const handleToggle = async (platform: Platform) => {
    await api.patch(`/api/v1/platforms/${platform.id}`, { is_active: !platform.is_active });
    await mutate("/api/v1/platforms");
  };

  const handleDelete = async (id: number) => {
    if (!confirm("确认删除该发布平台？")) return;
    await api.delete(`/api/v1/platforms/${id}`);
    await mutate("/api/v1/platforms");
  };

  const handleTest = async (id: number) => {
    try {
      const resp = await api.post(`/api/v1/platforms/${id}/test`);
      setTestResults((prev) => ({ ...prev, [id]: resp.data.data }));
    } catch {
      setTestResults((prev) => ({ ...prev, [id]: { ok: false, message: "请求失败" } }));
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
            className="block px-3 py-2 text-sm text-zinc-600 hover:bg-zinc-50 rounded-lg"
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
            className="block px-3 py-2 text-sm bg-zinc-100 text-zinc-900 font-medium rounded-lg"
          >
            发布平台 →
          </a>
        </div>
      </aside>

      {/* Main */}
      <main className="flex-1 overflow-y-auto">
        <div className="max-w-5xl mx-auto py-8 px-4">
          <div className="flex items-center justify-between mb-6">
            <h1 className="text-2xl font-bold text-zinc-900">发布平台设置</h1>
            <Dialog open={open} onOpenChange={setOpen}>
              <DialogTrigger render={<Button className="ml-auto" />}>
                <Plus className="w-4 h-4 mr-2" />
                添加平台
              </DialogTrigger>
          <DialogContent className="sm:max-w-lg">
            <DialogHeader>
              <DialogTitle>添加发布平台</DialogTitle>
            </DialogHeader>
            <div className="space-y-4 pt-2">
              <div className="space-y-1">
                <Label>平台名称</Label>
                <Input
                  placeholder="例：我的 Webhook"
                  value={form.name ?? ""}
                  onChange={(e) => setForm({ ...form, name: e.target.value })}
                />
              </div>
              <div className="space-y-1">
                <Label>类型</Label>
                <Select
                  value={form.type}
                  onValueChange={(v) => setForm({ ...form, type: v ?? form.type })}
                >
                  <SelectTrigger><SelectValue /></SelectTrigger>
                  <SelectContent>
                    <SelectItem value="webhook">Webhook</SelectItem>
                    <SelectItem value="custom">自定义 HTTP</SelectItem>
                    <SelectItem value="twitter">Twitter/X</SelectItem>
                    <SelectItem value="xiaohongshu">小红书</SelectItem>
                  </SelectContent>
                </Select>
              </div>
              {credFields.map((f) => (
                <div key={f.key} className="space-y-1">
                  <Label>{f.label}</Label>
                  <Input
                    placeholder={f.placeholder}
                    value={form[f.key] ?? ""}
                    onChange={(e) => setForm({ ...form, [f.key]: e.target.value })}
                  />
                </div>
              ))}
              {error && <p className="text-sm text-red-500">{error}</p>}
              <div className="flex justify-end gap-2 pt-2">
                <Button variant="outline" onClick={() => setOpen(false)}>取消</Button>
                <Button onClick={handleCreate} disabled={submitting || !form.name}>
                  {submitting ? "创建中…" : "创建"}
                </Button>
              </div>
            </div>
          </DialogContent>
        </Dialog>
      </div>

      {isLoading ? (
        <p className="text-zinc-400">加载中…</p>
      ) : platforms.length === 0 ? (
        <div className="text-center py-16 text-zinc-400">
          <p>还没有配置发布平台</p>
        </div>
      ) : (
        <Table>
          <TableHeader>
            <TableRow>
              <TableHead>名称</TableHead>
              <TableHead>类型</TableHead>
              <TableHead>测试结果</TableHead>
              <TableHead>启用</TableHead>
              <TableHead className="w-24"></TableHead>
            </TableRow>
          </TableHeader>
          <TableBody>
            {platforms.map((p) => (
              <TableRow key={p.id}>
                <TableCell className="font-medium">{p.name}</TableCell>
                <TableCell>
                  <Badge variant="secondary">{TYPE_LABELS[p.type] || p.type}</Badge>
                </TableCell>
                <TableCell>
                  {testResults[p.id] !== undefined ? (
                    testResults[p.id].ok ? (
                      <span className="flex items-center gap-1 text-green-600 text-sm">
                        <CheckCircle className="w-4 h-4" /> 成功
                      </span>
                    ) : (
                      <span className="flex items-center gap-1 text-red-500 text-sm">
                        <XCircle className="w-4 h-4" /> {testResults[p.id].message || "失败"}
                      </span>
                    )
                  ) : (
                    <Button variant="ghost" size="sm" onClick={() => handleTest(p.id)}>
                      测试连接
                    </Button>
                  )}
                </TableCell>
                <TableCell>
                  <Switch checked={p.is_active} onCheckedChange={() => handleToggle(p)} />
                </TableCell>
                <TableCell>
                  <Button
                    variant="ghost"
                    size="sm"
                    onClick={() => handleDelete(p.id)}
                    className="text-red-500 hover:text-red-600"
                  >
                    <Trash2 className="w-4 h-4" />
                  </Button>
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
