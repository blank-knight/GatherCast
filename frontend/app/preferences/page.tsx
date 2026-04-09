"use client";

import { useState, useEffect } from "react";
import { api } from "@/lib/api";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Badge } from "@/components/ui/badge";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { ArrowLeft, X, Plus } from "lucide-react";
import { useRouter } from "next/navigation";

interface Preferences {
  interest_keywords: string[];
  interest_topics: string[];
  summary_language: string;
}

export default function PreferencesPage() {
  const router = useRouter();
  const [pref, setPref] = useState<Preferences>({
    interest_keywords: [],
    interest_topics: [],
    summary_language: "zh",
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
    <div className="p-8 max-w-2xl mx-auto">
      <div className="flex items-center gap-3 mb-8">
        <button onClick={() => router.push("/feed")} className="text-zinc-400 hover:text-zinc-700">
          <ArrowLeft className="w-5 h-5" />
        </button>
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

        <div className="flex items-center gap-3 pt-4">
          <Button onClick={handleSave} disabled={saving}>
            {saving ? "保存中…" : "保存设置"}
          </Button>
          {saved && <span className="text-sm text-green-600">已保存</span>}
        </div>
      </div>
    </div>
  );
}
