import React, { useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import { Copy, Globe, MessageSquarePlus, RefreshCw, Send, Trash2 } from "lucide-react";
import { chatApi } from "@/services/api";
import { Badge, Button, Card, Input } from "@/components/ui";

export default function ChatPage() {
  const qc = useQueryClient();
  const [selectedId, setSelectedId] = useState<string | undefined>(undefined);
  const [input, setInput] = useState("");
  const [useWeb, setUseWeb] = useState(false);
  const [useRag, setUseRag] = useState(true);
  const [sending, setSending] = useState(false);
  const [error, setError] = useState("");

  const { data: conversations = [] } = useQuery({
    queryKey: ["conversations"],
    queryFn: chatApi.listConversations,
  });

  const { data: activeConv } = useQuery({
    queryKey: ["conversation", selectedId],
    queryFn: () => chatApi.getConversation(selectedId!),
    enabled: !!selectedId,
  });

  const handleSend = async (customText?: string) => {
    const text = (customText ?? input).trim();
    if (!text || sending) return;
    setError("");
    setSending(true);
    if (!customText) setInput("");

    try {
      const res = await chatApi.send({
        message: text,
        conversation_id: selectedId,
        use_web_search: useWeb,
        use_rag: useRag,
        stream: false,
      });
      setSelectedId(res.conversation_id);
      await qc.invalidateQueries({ queryKey: ["conversations"] });
      await qc.invalidateQueries({ queryKey: ["conversation", res.conversation_id] });
    } catch (err: any) {
      setError(err.message || "Failed to send message");
    } finally {
      setSending(false);
    }
  };

  const handleDelete = async (id: string) => {
    await chatApi.deleteConversation(id);
    if (selectedId === id) setSelectedId(undefined);
    await qc.invalidateQueries({ queryKey: ["conversations"] });
  };

  const messages = activeConv?.messages || [];

  return (
    <div className="h-[calc(100vh-8rem)] flex gap-4 max-w-7xl mx-auto">
      {/* Conversation Sidebar */}
      <Card className="w-64 shrink-0 hidden md:flex flex-col p-3">
        <Button
          variant="outline"
          className="w-full mb-3 justify-start"
          onClick={() => setSelectedId(undefined)}
        >
          <MessageSquarePlus className="h-4 w-4" /> New Chat
        </Button>
        <div className="flex-1 overflow-y-auto space-y-1">
          {conversations.map((c) => (
            <div
              key={c.id}
              className={`group flex items-center justify-between px-2.5 py-2 rounded-lg text-sm cursor-pointer ${
                selectedId === c.id ? "bg-primary/15 text-primary" : "hover:bg-secondary/60 text-muted-foreground"
              }`}
              onClick={() => setSelectedId(c.id)}
            >
              <span className="truncate">{c.title}</span>
              <button
                className="opacity-0 group-hover:opacity-100 hover:text-destructive"
                onClick={(e) => {
                  e.stopPropagation();
                  handleDelete(c.id);
                }}
                title="Delete conversation"
              >
                <Trash2 className="h-3.5 w-3.5" />
              </button>
            </div>
          ))}
        </div>
      </Card>

      {/* Main Chat Area */}
      <Card className="flex-1 flex flex-col overflow-hidden">
        <div className="flex-1 overflow-y-auto p-5 space-y-4">
          {messages.length === 0 ? (
            <div className="h-full flex flex-col items-center justify-center text-center text-muted-foreground space-y-2">
              <p className="text-lg font-semibold text-foreground">AgentFlow AI Assistant</p>
              <p className="text-sm max-w-md">
                Ask questions, run calculations, search the web with Tavily, or query your uploaded RAG documents.
              </p>
            </div>
          ) : (
            messages.map((m, idx) => (
              <div key={m.id} className={`flex ${m.role === "user" ? "justify-end" : "justify-start"}`}>
                <div
                  className={`max-w-3xl rounded-xl px-4 py-3 text-sm space-y-2 ${
                    m.role === "user"
                      ? "bg-primary text-primary-foreground"
                      : "bg-secondary/50 border border-border"
                  }`}
                >
                  <div className="prose prose-invert prose-sm max-w-none">
                    <ReactMarkdown remarkPlugins={[remarkGfm]}>{m.content}</ReactMarkdown>
                  </div>

                  {m.tool_calls && m.tool_calls.length > 0 && (
                    <div className="flex flex-wrap gap-1.5 pt-1">
                      {m.tool_calls.map((tc, i) => (
                        <Badge key={i} variant="outline" className="text-[11px]">
                          Tool: {String(tc.tool)} ({String(tc.status)})
                        </Badge>
                      ))}
                    </div>
                  )}

                  {m.sources && m.sources.length > 0 && (
                    <div className="pt-2 border-t border-border/50 space-y-1">
                      <p className="text-[11px] font-semibold text-muted-foreground">Sources:</p>
                      {m.sources.map((s, i) => (
                        <div key={i} className="text-xs text-primary truncate">
                          {s.url.startsWith("http") ? (
                            <a href={s.url} target="_blank" rel="noreferrer" className="hover:underline">
                              {s.title || s.url}
                            </a>
                          ) : (
                            <span>{s.title}</span>
                          )}
                        </div>
                      ))}
                    </div>
                  )}

                  {m.role === "assistant" && (
                    <div className="flex items-center gap-2 pt-1">
                      <button
                        className="text-xs text-muted-foreground hover:text-foreground inline-flex items-center gap-1"
                        onClick={() => navigator.clipboard.writeText(m.content)}
                      >
                        <Copy className="h-3 w-3" /> Copy
                      </button>
                      {idx === messages.length - 1 && messages[idx - 1]?.role === "user" && (
                        <button
                          className="text-xs text-muted-foreground hover:text-foreground inline-flex items-center gap-1"
                          onClick={() => handleSend(messages[idx - 1].content)}
                        >
                          <RefreshCw className="h-3 w-3" /> Regenerate
                        </button>
                      )}
                    </div>
                  )}
                </div>
              </div>
            ))
          )}
        </div>

        {error && <div className="px-4 py-2 bg-destructive/15 text-destructive text-xs">{error}</div>}

        <form
          onSubmit={(e) => {
            e.preventDefault();
            handleSend();
          }}
          className="p-4 border-t border-border space-y-2"
        >
          <div className="flex items-center gap-4 text-xs text-muted-foreground">
            <label className="flex items-center gap-1.5 cursor-pointer">
              <input type="checkbox" checked={useRag} onChange={(e) => setUseRag(e.target.checked)} />
              Use RAG Documents
            </label>
            <label className="flex items-center gap-1.5 cursor-pointer">
              <input type="checkbox" checked={useWeb} onChange={(e) => setUseWeb(e.target.checked)} />
              <Globe className="h-3.5 w-3.5" /> Live Web Search (Tavily)
            </label>
          </div>
          <div className="flex gap-2">
            <Input
              value={input}
              onChange={(e) => setInput(e.target.value)}
              placeholder="Ask AgentFlow AI anything..."
              disabled={sending}
            />
            <Button type="submit" disabled={sending || !input.trim()}>
              <Send className="h-4 w-4" />
            </Button>
          </div>
        </form>
      </Card>
    </div>
  );
}
