import React, { useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { Brain, Plus, Search, Trash2 } from "lucide-react";
import { memoryApi } from "@/services/api";
import { Badge, Button, Card, CardContent, CardHeader, CardTitle, Input } from "@/components/ui";

export default function MemoryPage() {
  const qc = useQueryClient();
  const [search, setSearch] = useState("");
  const [content, setContent] = useState("");
  const [category, setCategory] = useState<"fact" | "preference" | "interaction">("fact");

  const { data: memories = [] } = useQuery({
    queryKey: ["memories", search],
    queryFn: () => memoryApi.list(search || undefined),
  });

  const handleAdd = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!content.trim()) return;
    await memoryApi.create({ content: content.trim(), category });
    setContent("");
    await qc.invalidateQueries({ queryKey: ["memories"] });
  };

  const handleDelete = async (id: string) => {
    await memoryApi.delete(id);
    await qc.invalidateQueries({ queryKey: ["memories"] });
  };

  return (
    <div className="max-w-5xl mx-auto space-y-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight">Memory Management</h1>
        <p className="text-sm text-muted-foreground">Inspect, search, add, and delete your isolated long-term AI memories.</p>
      </div>

      <div className="grid md:grid-cols-2 gap-4">
        <Card>
          <CardHeader>
            <CardTitle className="text-sm">Add New Memory</CardTitle>
          </CardHeader>
          <CardContent>
            <form onSubmit={handleAdd} className="space-y-3">
              <Input value={content} onChange={(e) => setContent(e.target.value)} placeholder="e.g., Prefer concise executive bullet summaries" required />
              <div className="flex gap-2">
                <select
                  value={category}
                  onChange={(e) => setCategory(e.target.value as any)}
                  className="h-9 rounded-md border border-input bg-background px-3 text-sm"
                >
                  <option value="fact">Fact</option>
                  <option value="preference">Preference</option>
                  <option value="interaction">Interaction</option>
                </select>
                <Button type="submit" className="flex-1">
                  <Plus className="h-4 w-4" /> Save Memory
                </Button>
              </div>
            </form>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle className="text-sm">Search Memories</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="relative">
              <Search className="h-4 w-4 absolute left-3 top-2.5 text-muted-foreground" />
              <Input className="pl-9" value={search} onChange={(e) => setSearch(e.target.value)} placeholder="Filter saved memories..." />
            </div>
          </CardContent>
        </Card>
      </div>

      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <Brain className="h-5 w-5 text-primary" /> Saved Memories ({memories.length})
          </CardTitle>
        </CardHeader>
        <CardContent className="space-y-2">
          {memories.length === 0 ? (
            <p className="text-sm text-muted-foreground">No memories stored yet.</p>
          ) : (
            memories.map((m) => (
              <div key={m.id} className="p-3 rounded-lg border border-border flex items-center justify-between gap-3">
                <div>
                  <p className="text-sm">{m.content}</p>
                  <div className="flex items-center gap-2 mt-1">
                    <Badge variant="outline">{m.category}</Badge>
                    <span className="text-[11px] text-muted-foreground">Source: {m.source}</span>
                  </div>
                </div>
                <Button variant="ghost" size="sm" onClick={() => handleDelete(m.id)}>
                  <Trash2 className="h-4 w-4 text-destructive" />
                </Button>
              </div>
            ))
          )}
        </CardContent>
      </Card>
    </div>
  );
}
