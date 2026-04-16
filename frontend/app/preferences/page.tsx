"use client";

import { useState, useEffect } from "react";
import { api } from "@/lib/api";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Badge } from "@/components/ui/badge";
import { Switch } from "@/components/ui/switch";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { ArrowLeft, X, Plus, BookOpen } from "lucide-react";
import { useRouter } from "next/navigation";

interface Preferences {
  interest_keywords: string[];
  interest_topics: string[];
  summary_language: string;
  enable_ai_summary: boolean;
}

export default function PreferencesPage() {
  const router = useRouter();
  const [pref, setPref] = useState<Preferences>({
    interest_keywords: [],
    interest_topics: [],
    summary_language: "zh",
    enable_ai_summary: true,
  });
  const [kwInput, setKwInput] = useState("");
  const [topicInput, setTopicInput] = useState("");
  const [saving, setSaving] = useState(false);
  const [saved, setSaved] = useState(false);

  useEffect(() => {
    api.get("/api/v1/preferences").then((r) => setPref(r.data.data));
  }, []);

  const addKeyword = () => {
    const kw = kwInput.trim();
    if (!kw || pref.interest_keywords.includes(kw)) return;
    setPref((p) => ({ ...p, interest_keywords: [...p.interest_keywords, kw] }));
    setKwInput("");
  };

  const removeKeyword = (kw: string) => {
    setPref((p) => ({ ...p, interest_keywords: p.interest_keywords.filter((k) => k !== kw) }));
  };

  const addTopic = () => {
    const t = topicInput.trim();
    if (!t || pref.interest_topics.includes(t)) return;
    setPref((p) => ({ ...p, interest_topics: [...p.interest_topics, t] }));
    setTopicInput("");
  };

  const removeTopic = (t: string) => {
    setPref((p) => ({ ...p, interest_topics: p.interest_topics.filter((x) => x !== t) }));
  };

  const handleSave = async () => {
    setSaving(true);
    try {
      await api.patch("/api/v1/preferences", pref);
      setSaved(true);
      setTimeout(() => setSaved(false), 2000);
    } finally {
      setSaving(false);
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
          <button
            onClick={() => router.push("/feed")}
            className="w-full flex items-center gap-2 px-3 py-2 rounded-lg text-sm text-zinc-600 hover:bg-zinc-50"
          >
            <BookOpen className="w-4 h-4" />
            全部文章
          </button>
          <a
            href="/sources"
            className="block px-3 py-2 text-sm text-zinc-600 hover:bg-zinc-50 rounded-lg"
          >
            管理信息源
          </a>
          <a
            href="/preferences"
            className="block px-3 py-2 text-sm bg-zinc-100 text-zinc-900 font-medium rounded-lg"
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
        <div className="max-w-2xl mx-auto py-8 px-4">
          <div className="flex items-center gap-3 mb-8">
            <h1 className="text-2xl font-bold text-zinc-900">兴趣偏好配置</h1>
          </div>

          <div className="space-y-8">
            {/* Interest keywords */}
            <div className="space-y-3">
              <Label className="text-base font-medium">兴趣关键词</Label>
              <p className="text-sm text-zinc-500">AI 处理文章时会计算与这些关键词的相关度评分，便于排序过滤</p>
              <div className="flex gap-2">
                <Input
                  placeholder="输入关键词，回车添加"
                  value={kwInput}
                  onChange={(e) => setKwInput(e.target.value)}
                  onKeyDown={(e) => e.key === "Enter" && addKeyword()}
                  className="flex-1"
                />
                <Button variant="outline" size="sm" onClick={addKeyword}>
                  <Plus className="w-4 h-4" />
                </Button>
              </div>
              <div className="flex flex-wrap gap-2">
                {pref.interest_keywords.map((kw) => (
                  <Badge key={kw} variant="secondary" className="gap-1">
                    {kw}
                    <button onClick={() => removeKeyword(kw)} className="ml-1 hover:text-red-500">
                      <X className="w-3 h-3" />
                    </button>
                  </Badge>
                ))}
                {pref.interest_keywords.length === 0 && (
                  <p className="text-sm text-zinc-400">暂无关键词</p>
                )}
              </div>
            </div>

            {/* Interest topics */}
            <div className="space-y-3">
              <Label className="text-base font-medium">关注话题</Label>
              <div className="flex gap-2">
                <Input
                  placeholder="例：人工智能、金融、科技"
                  value={topicInput}
                  onChange={(e) => setTopicInput(e.target.value)}
                  onKeyDown={(e) => e.key === "Enter" && addTopic()}
                  className="flex-1"
                />
                <Button variant="outline" size="sm" onClick={addTopic}>
                  <Plus className="w-4 h-4" />
                </Button>
              </div>
              <div className="flex flex-wrap gap-2">
                {pref.interest_topics.map((t) => (
                  <Badge key={t} variant="outline" className="gap-1">
                    {t}
                    <button onClick={() => removeTopic(t)} className="ml-1 hover:text-red-500">
                      <X className="w-3 h-3" />
                    </button>
                  </Badge>
                ))}
                {pref.interest_topics.length === 0 && (
                  <p className="text-sm text-zinc-400">暂无话题</p>
                )}
              </div>
            </div>

            {/* Summary language */}
            <div className="space-y-3">
              <Label className="text-base font-medium">AI 摘要语言</Label>
              <Select
                value={pref.summary_language}
                onValueChange={(v) => setPref((p) => ({ ...p, summary_language: v ?? p.summary_language }))}
              >
                <SelectTrigger className="w-40">
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="zh">中文</SelectItem>
                  <SelectItem value="en">English</SelectItem>
                </SelectContent>
              </Select>
            </div>

            {/* Enable AI summary */}
            <div className="space-y-3">
              <div className="flex items-center justify-between">
                <div>
                  <Label className="text-base font-medium">启用 AI 摘要</Label>
                  <p className="text-sm text-zinc-500">禁用后将直接展示原始内容，不再生成AI摘要</p>
                </div>
                <Switch
                  checked={pref.enable_ai_summary}
                  onCheckedChange={(checked) => setPref((p) => ({ ...p, enable_ai_summary: checked }))}
                />
              </div>
            </div>

            <div className="flex items-center gap-3 pt-4">
              <Button onClick={handleSave} disabled={saving}>
                {saving ? "保存中…" : "保存设置"}
              </Button>
              {saved && <span className="text-sm text-green-600">已保存</span>}
            </div>
          </div>
        </div>
      </main>
    </div>
  );
}
