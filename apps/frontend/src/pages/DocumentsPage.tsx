import React, { useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { FileText, Search, Trash2, Upload } from "lucide-react";
import { documentsApi } from "@/services/api";
import { Badge, Button, Card, CardContent, CardDescription, CardHeader, CardTitle, Input } from "@/components/ui";

export default function DocumentsPage() {
  const qc = useQueryClient();
  const [uploading, setUploading] = useState(false);
  const [error, setError] = useState("");
  const [query, setQuery] = useState("");
  const [hits, setHits] = useState<Array<Record<string, any>>>([]);

  const { data: docs = [] } = useQuery({ queryKey: ["documents"], queryFn: documentsApi.list });

  const handleUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    setError("");
    setUploading(true);
    try {
      await documentsApi.upload(file);
      await qc.invalidateQueries({ queryKey: ["documents"] });
    } catch (err: any) {
      setError(err.message || "Upload failed");
    } finally {
      setUploading(false);
      e.target.value = "";
    }
  };

  const handleQuery = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!query.trim()) return;
    const res = await documentsApi.query({ query: query.trim(), top_k: 5 });
    setHits(res.results);
  };

  const handleDelete = async (id: string) => {
    await documentsApi.delete(id);
    await qc.invalidateQueries({ queryKey: ["documents"] });
  };

  return (
    <div className="max-w-6xl mx-auto space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">Document Library (RAG)</h1>
          <p className="text-sm text-muted-foreground">Upload PDF, TXT, or DOCX files. Indexed privately in ChromaDB per user.</p>
        </div>
        <label className="cursor-pointer">
          <input type="file" accept=".pdf,.txt,.docx" className="hidden" onChange={handleUpload} disabled={uploading} />
          <span className="inline-flex items-center gap-2 rounded-md bg-primary text-primary-foreground px-4 h-9 text-sm font-medium hover:bg-primary/90">
            <Upload className="h-4 w-4" /> {uploading ? "Processing..." : "Upload Document"}
          </span>
        </label>
      </div>

      {error && <div className="p-3 rounded-md bg-destructive/15 text-destructive text-sm">{error}</div>}

      <div className="grid md:grid-cols-2 gap-6">
        <Card>
          <CardHeader>
            <CardTitle>Your Indexed Documents</CardTitle>
            <CardDescription>Strict user-level isolation enforced on every query.</CardDescription>
          </CardHeader>
          <CardContent className="space-y-2">
            {docs.length === 0 ? (
              <p className="text-sm text-muted-foreground">No documents uploaded yet.</p>
            ) : (
              docs.map((d) => (
                <div key={d.id} className="p-3 rounded-lg border border-border flex items-center justify-between gap-2">
                  <div className="flex items-center gap-2.5 min-w-0">
                    <FileText className="h-4 w-4 text-primary shrink-0" />
                    <div className="min-w-0">
                      <p className="text-sm font-medium truncate">{d.original_filename}</p>
                      <p className="text-xs text-muted-foreground">
                        {d.file_type.toUpperCase()} • {d.chunk_count} chunks
                      </p>
                    </div>
                  </div>
                  <div className="flex items-center gap-2">
                    <Badge variant={d.status === "ready" ? "success" : "destructive"}>{d.status}</Badge>
                    <Button variant="ghost" size="sm" onClick={() => handleDelete(d.id)}>
                      <Trash2 className="h-4 w-4 text-destructive" />
                    </Button>
                  </div>
                </div>
              ))
            )}
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Semantic RAG Retrieval Test</CardTitle>
            <CardDescription>Search across your uploaded document chunks.</CardDescription>
          </CardHeader>
          <CardContent className="space-y-4">
            <form onSubmit={handleQuery} className="flex gap-2">
              <Input value={query} onChange={(e) => setQuery(e.target.value)} placeholder="Ask a question about your documents..." />
              <Button type="submit">
                <Search className="h-4 w-4" />
              </Button>
            </form>
            <div className="space-y-2 max-h-72 overflow-y-auto">
              {hits.map((h, i) => (
                <div key={i} className="p-3 rounded-lg border border-border bg-secondary/20 text-xs space-y-1">
                  <div className="font-semibold text-primary">
                    {h.metadata?.filename} (chunk #{h.metadata?.chunk_index})
                  </div>
                  <p className="text-muted-foreground">{h.content}</p>
                </div>
              ))}
            </div>
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
