import React, { useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import ReactMarkdown from "react-markdown";
import { Globe, Search } from "lucide-react";
import { tasksApi } from "@/services/api";
import { Badge, Button, Card, CardContent, CardDescription, CardHeader, CardTitle, Input } from "@/components/ui";

export default function ResearchPage() {
  const qc = useQueryClient();
  const [query, setQuery] = useState("");
  const [loading, setLoading] = useState(false);

  const { data: tasks = [] } = useQuery({ queryKey: ["tasks"], queryFn: tasksApi.list, refetchInterval: 4000 });
  const researchTasks = tasks.filter((t) => t.sources && t.sources.length > 0);

  const handleResearch = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!query.trim()) return;
    setLoading(true);
    try {
      await tasksApi.create({
        title: `Research: ${query.slice(0, 60)}`,
        goal: `Research and analyze: ${query}. Preserve all source URLs.`,
      });
      setQuery("");
      await qc.invalidateQueries({ queryKey: ["tasks"] });
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="max-w-6xl mx-auto space-y-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight">Research Workspace</h1>
        <p className="text-sm text-muted-foreground">Run Tavily-powered web research with preserved citations and AI synthesis.</p>
      </div>

      <Card>
        <CardContent className="pt-5">
          <form onSubmit={handleResearch} className="flex gap-2">
            <Input
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="Enter a research topic, e.g., Top AI startups in Pakistan 2026..."
            />
            <Button type="submit" disabled={loading || !query.trim()}>
              <Search className="h-4 w-4" /> {loading ? "Searching..." : "Research"}
            </Button>
          </form>
        </CardContent>
      </Card>

      <div className="space-y-4">
        {researchTasks.length === 0 ? (
          <Card className="p-8 text-center text-muted-foreground">
            No completed research tasks with web sources yet. Launch a research query above!
          </Card>
        ) : (
          researchTasks.map((t) => (
            <Card key={t.id}>
              <CardHeader>
                <div className="flex items-center justify-between">
                  <CardTitle className="flex items-center gap-2">
                    <Globe className="h-4 w-4 text-primary" /> {t.title}
                  </CardTitle>
                  <Badge variant="success">{t.sources?.length || 0} sources</Badge>
                </div>
                <CardDescription>{t.goal}</CardDescription>
              </CardHeader>
              <CardContent className="space-y-4">
                {t.final_output && (
                  <div className="prose prose-invert prose-sm max-w-none">
                    <ReactMarkdown>{t.final_output}</ReactMarkdown>
                  </div>
                )}
                <div className="border-t border-border pt-3 space-y-1">
                  <p className="text-xs font-semibold text-muted-foreground">Verified Source URLs:</p>
                  {t.sources?.map((s, idx) => (
                    <div key={idx} className="text-xs">
                      <a href={s.url} target="_blank" rel="noreferrer" className="text-primary hover:underline">
                        {s.title || s.url}
                      </a>
                    </div>
                  ))}
                </div>
              </CardContent>
            </Card>
          ))
        )}
      </div>
    </div>
  );
}
