import { useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { ArrowRight, GitBranch, Plus } from "lucide-react";
import { workflowsApi } from "@/services/api";
import { Badge, Button, Card, CardContent, CardDescription, CardHeader, CardTitle, Input } from "@/components/ui";

const GRAPH_NODES = [
  { id: "planner", label: "Planner Agent", desc: "Decomposes goal" },
  { id: "supervisor", label: "Supervisor Router", desc: "Conditional routing & limits" },
  { id: "research", label: "Research Agent", desc: "Tavily web search" },
  { id: "document", label: "Document Agent", desc: "ChromaDB RAG" },
  { id: "analysis", label: "Analysis Agent", desc: "Synthesis & calculator" },
  { id: "human_approval", label: "Human Approval", desc: "Checkpoint gate" },
  { id: "report", label: "Report Agent", desc: "PDF generator" },
];

export default function WorkflowsPage() {
  const qc = useQueryClient();
  const [name, setName] = useState("");
  const [desc, setDesc] = useState("");
  const { data: workflows = [] } = useQuery({ queryKey: ["workflows"], queryFn: workflowsApi.list });

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!name.trim()) return;
    await workflowsApi.create({
      name: name.trim(),
      description: desc.trim(),
      graph_definition: { nodes: GRAPH_NODES.map((n) => n.id) },
    });
    setName("");
    setDesc("");
    await qc.invalidateQueries({ queryKey: ["workflows"] });
  };

  return (
    <div className="max-w-7xl mx-auto space-y-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight">Workflow Builder & Graph Engine</h1>
        <p className="text-sm text-muted-foreground">Visual representation of the stateful LangGraph multi-agent topology.</p>
      </div>

      {/* Visual Graph */}
      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <GitBranch className="h-5 w-5 text-primary" /> LangGraph Orchestration Topology
          </CardTitle>
          <CardDescription>Conditional routing ensures only required specialist agents run for each goal.</CardDescription>
        </CardHeader>
        <CardContent>
          <div className="flex flex-wrap items-center gap-3 py-2">
            {GRAPH_NODES.map((node, idx) => (
              <div key={node.id} className="flex items-center gap-3">
                <div className="p-3 rounded-xl border border-primary/30 bg-primary/10 min-w-[150px]">
                  <p className="text-xs font-bold text-primary">{node.label}</p>
                  <p className="text-[11px] text-muted-foreground mt-0.5">{node.desc}</p>
                </div>
                {idx < GRAPH_NODES.length - 1 && <ArrowRight className="h-4 w-4 text-muted-foreground shrink-0" />}
              </div>
            ))}
          </div>
        </CardContent>
      </Card>

      <div className="grid md:grid-cols-2 gap-6">
        <Card>
          <CardHeader>
            <CardTitle>Save Custom Workflow Template</CardTitle>
          </CardHeader>
          <CardContent>
            <form onSubmit={handleCreate} className="space-y-3">
              <Input value={name} onChange={(e) => setName(e.target.value)} placeholder="Workflow name" required />
              <Input value={desc} onChange={(e) => setDesc(e.target.value)} placeholder="Description" />
              <Button type="submit">
                <Plus className="h-4 w-4" /> Save Workflow
              </Button>
            </form>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Saved Workflows</CardTitle>
          </CardHeader>
          <CardContent className="space-y-2">
            {workflows.length === 0 ? (
              <p className="text-sm text-muted-foreground">No custom workflows saved yet.</p>
            ) : (
              workflows.map((w) => (
                <div key={w.id} className="p-3 rounded-lg border border-border flex items-center justify-between">
                  <div>
                    <p className="text-sm font-medium">{w.name}</p>
                    <p className="text-xs text-muted-foreground">{w.description}</p>
                  </div>
                  <Badge variant="outline">{w.is_template ? "Template" : "Custom"}</Badge>
                </div>
              ))
            )}
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
