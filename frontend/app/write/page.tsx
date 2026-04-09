"use client";

import dynamic from "next/dynamic";
import { useState, useEffect, useCallback, useRef, Suspense } from "react";
import useSWR from "swr";
import { api } from "@/lib/api";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Badge } from "@/components/ui/badge";
import { ArrowLeft, Save, Plus, Trash2, Send } from "lucide-react";
import { useRouter, useSearchParams } from "next/navigation";
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogTrigger } from "@/components/ui/dialog";

interface Platform {
  id: number;
  name: string;
  type: string;
  is_active: boolean;
}

const MDEditor = dynamic(
  () => import("@uiw/react-md-editor").then((mod) => mod.default),
  { ssr: false }
);

interface Post {
  id: number;
  title: string;
  content_md: string;
  status: string;
  created_at: string;
  updated_at: string;
}

const fetcher = (url: string) => api.get(url).then((r) => r.data.data);

function formatTime(iso: string) {
  return new Date(iso).toLocaleString("zh-CN", {
    month: "short",
    day: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  });
}

function WriteEditor() {
  const router = useRouter();
  const searchParams = useSearchParams();
  const postIdParam = searchParams.get("id");

  const [postId, setPostId] = useState<number | null>(
    postIdParam ? Number(postIdParam) : null
  );
  const [title, setTitle] = useState("");
  const [content, setContent] = useState("");
  const [saving, setSaving] = useState(false);
  const [savedAt, setSavedAt] = useState<Date | null>(null);
  const debounceTimer = useRef<ReturnType<typeof setTimeout> | null>(null);
  const [publishOpen, setPublishOpen] = useState(false);
  const [selectedPlatforms, setSelectedPlatforms] = useState<number[]>([]);
  const [publishResults, setPublishResults] = useState<any[]>([]);
  const [publishing, setPublishing] = useState(false);

  const { data: posts = [], mutate: mutatePosts } = useSWR<Post[]>(
    "/api/v1/posts",
    fetcher
  );
  const { data: platforms = [] } = useSWR<Platform[]>(
    "/api/v1/platforms",
    fetcher
  );

  // Load existing post
  useEffect(() => {
    if (!postId) return;
    api.get(`/api/v1/posts/${postId}`).then((r) => {
      const post = r.data.data as Post;
      setTitle(post.title);
      setContent(post.content_md);
    });
  }, [postId]);

  const save = useCallback(
    async (t: string, c: string) => {
      setSaving(true);
      try {
        if (postId) {
          await api.patch(`/api/v1/posts/${postId}`, {
            title: t,
            content_md: c,
          });
        } else {
          const resp = await api.post("/api/v1/posts", {
            title: t || "无标题草稿",
            content_md: c,
          });
          const newPost = resp.data.data as Post;
          setPostId(newPost.id);
          router.replace(`/write?id=${newPost.id}`);
        }
        setSavedAt(new Date());
        mutatePosts();
      } finally {
        setSaving(false);
      }
    },
    [postId, router, mutatePosts]
  );

  // Debounced auto-save (2s)
  const scheduleAutoSave = useCallback(
    (t: string, c: string) => {
      if (debounceTimer.current) clearTimeout(debounceTimer.current);
      debounceTimer.current = setTimeout(() => save(t, c), 2000);
    },
    [save]
  );

  const handleTitleChange = (v: string) => {
    setTitle(v);
    scheduleAutoSave(v, content);
  };

  const handleContentChange = (v: string | undefined) => {
    const c = v ?? "";
    setContent(c);
    scheduleAutoSave(title, c);
  };

  const handleNewPost = () => {
    setPostId(null);
    setTitle("");
    setContent("");
    setSavedAt(null);
    router.replace("/write");
  };

  const handleSelectPost = (post: Post) => {
    setPostId(post.id);
    setTitle(post.title);
    setContent(post.content_md);
    setSavedAt(null);
    router.replace(`/write?id=${post.id}`);
  };

  const handlePublish = async () => {
    if (!postId || selectedPlatforms.length === 0) return;
    setPublishing(true);
    try {
      const resp = await api.post("/api/v1/publish", {
        post_id: postId,
        platform_ids: selectedPlatforms,
      });
      setPublishResults(resp.data.data);
      mutatePosts();
    } catch (e: any) {
      setPublishResults([{ status: "failed", error_msg: e.message }]);
    } finally {
      setPublishing(false);
    }
  };

  const handleDelete = async (id: number, e: React.MouseEvent) => {
    e.stopPropagation();
    if (!confirm("确认删除这篇草稿？")) return;
    await api.delete(`/api/v1/posts/${id}`);
    mutatePosts();
    if (postId === id) handleNewPost();
  };

  return (
    <div className="flex h-screen bg-zinc-50">
      {/* Draft sidebar */}
      <aside className="w-56 shrink-0 border-r bg-white flex flex-col">
        <div className="p-3 border-b flex items-center justify-between">
          <button
            onClick={() => router.push("/feed")}
            className="text-zinc-400 hover:text-zinc-700"
          >
            <ArrowLeft className="w-4 h-4" />
          </button>
          <span className="text-sm font-medium text-zinc-700">草稿</span>
          <button
            onClick={handleNewPost}
            className="text-zinc-400 hover:text-zinc-700"
          >
            <Plus className="w-4 h-4" />
          </button>
        </div>

        <div className="flex-1 overflow-y-auto">
          {posts.length === 0 ? (
            <p className="text-xs text-zinc-400 p-3 text-center">暂无草稿</p>
          ) : (
            posts.map((post) => (
              <div
                key={post.id}
                onClick={() => handleSelectPost(post)}
                className={`group p-3 cursor-pointer border-b hover:bg-zinc-50 ${
                  postId === post.id ? "bg-zinc-100" : ""
                }`}
              >
                <div className="flex items-start justify-between gap-1">
                  <p className="text-sm font-medium text-zinc-800 line-clamp-1 flex-1">
                    {post.title || "无标题"}
                  </p>
                  <button
                    onClick={(e) => handleDelete(post.id, e)}
                    className="opacity-0 group-hover:opacity-100 text-zinc-400 hover:text-red-500 shrink-0"
                  >
                    <Trash2 className="w-3 h-3" />
                  </button>
                </div>
                <p className="text-xs text-zinc-400 mt-0.5">
                  {formatTime(post.updated_at)}
                </p>
                {post.status === "published" && (
                  <Badge variant="secondary" className="text-xs py-0 mt-1">
                    已发布
                  </Badge>
                )}
              </div>
            ))
          )}
        </div>
      </aside>

      {/* Editor */}
      <main className="flex-1 flex flex-col min-w-0">
        {/* Toolbar */}
        <div className="shrink-0 border-b bg-white px-6 py-3 flex items-center justify-between gap-4">
          <Input
            placeholder="文章标题…"
            value={title}
            onChange={(e) => handleTitleChange(e.target.value)}
            className="text-lg font-semibold border-none shadow-none focus-visible:ring-0 px-0 text-zinc-900 placeholder:text-zinc-300"
          />
          <div className="flex items-center gap-2 shrink-0">
            {savedAt && (
              <span className="text-xs text-zinc-400">
                已保存 {savedAt.toLocaleTimeString("zh-CN", { hour: "2-digit", minute: "2-digit" })}
              </span>
            )}
            {saving && (
              <span className="text-xs text-zinc-400">保存中…</span>
            )}
            <Button
              size="sm"
              variant="outline"
              onClick={() => save(title, content)}
              disabled={saving}
            >
              <Save className="w-4 h-4 mr-1" />
              保存
            </Button>
            {postId && (
              <Dialog open={publishOpen} onOpenChange={(o) => { setPublishOpen(o); if (!o) setPublishResults([]); }}>
                <DialogTrigger render={<Button size="sm" />}>
                  <Send className="w-4 h-4 mr-1" />
                  发布
                </DialogTrigger>
                <DialogContent className="sm:max-w-md">
                  <DialogHeader><DialogTitle>选择发布平台</DialogTitle></DialogHeader>
                  <div className="space-y-3 pt-2">
                    {platforms.filter((p) => p.is_active).length === 0 ? (
                      <p className="text-sm text-zinc-500">
                        没有可用平台。
                        <a href="/settings" className="text-blue-500 ml-1">去添加 →</a>
                      </p>
                    ) : (
                      platforms.filter((p) => p.is_active).map((p) => {
                        const result = publishResults.find((r) => r.platform_id === p.id);
                        return (
                          <label key={p.id} className="flex items-center gap-2 cursor-pointer">
                            <input
                              type="checkbox"
                              checked={selectedPlatforms.includes(p.id)}
                              onChange={() => setSelectedPlatforms((prev) =>
                                prev.includes(p.id) ? prev.filter((x) => x !== p.id) : [...prev, p.id]
                              )}
                              className="rounded"
                            />
                            <span className="text-sm flex-1">{p.name}</span>
                            {result && (
                              <span className={`text-xs ${result.status === "success" ? "text-green-600" : "text-red-500"}`}>
                                {result.status === "success" ? "✓ 成功" : `✗ ${result.error_msg}`}
                              </span>
                            )}
                          </label>
                        );
                      })
                    )}
                    {publishResults.length === 0 && (
                      <div className="flex justify-end pt-2">
                        <Button
                          onClick={handlePublish}
                          disabled={publishing || selectedPlatforms.length === 0}
                        >
                          {publishing ? "发布中…" : "发布"}
                        </Button>
                      </div>
                    )}
                  </div>
                </DialogContent>
              </Dialog>
            )}
          </div>
        </div>

        {/* MD Editor */}
        <div className="flex-1 overflow-hidden" data-color-mode="light">
          <MDEditor
            value={content}
            onChange={handleContentChange}
            height="100%"
            preview="live"
            style={{ borderRadius: 0, border: "none" }}
          />
        </div>
      </main>
    </div>
  );
}

export default function WritePage() {
  return (
    <Suspense fallback={<div className="flex h-screen items-center justify-center text-zinc-400">加载中…</div>}>
      <WriteEditor />
    </Suspense>
  );
}
