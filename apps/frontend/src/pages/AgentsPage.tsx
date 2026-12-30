import { useQuery } from "@tanstack/react-query";
import { Bot, Wrench } from "lucide-react";
import { agentsApi } from "@/services/api";
import { Badge, Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui";

export default function AgentsPage() {
  const { data: agents = [] } = useQuery({ queryKey: ["agents"], queryFn: agentsApi.list });
  const { data: executions = [] } = useQuery({ queryKey: ["agent-executions"], queryFn: agentsApi.executions });

  return (
    <div className="max-w-7xl mx-auto space-y-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight">Agent Workspace</h1>
        <p className="text-sm text-muted-foreground">Specialized LangGraph agents, roles, allowed tools, and execution logs.</p>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
        {agents.map((a) => (
          <Card key={a.id}>
            <CardHeader>
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-2">
                  <Bot className="h-5 w-5 text-primary" />
                  <CardTitle className="capitalize">{a.name} Agent</CardTitle>
                </div>
                <Badge variant={a.is_active ? "success" : "outline"}>{a.is_active ? "Active" : "Paused"}</Badge>
              </div>
              <CardDescription>{a.role}</CardDescription>
            </CardHeader>
            <CardContent className="space-y-3">
              <p className="text-sm text-muted-foreground">{a.description}</p>
              <div className="flex flex-wrap gap-1.5">
                {a.allowed_tools.length === 0 ? (
                  <Badge variant="outline">Orchestration Only</Badge>
                ) : (
                  a.allowed_tools.map((tool) => (
                    <Badge key={tool} variant="default" className="gap-1">
                      <Wrench className="h-3 w-3" /> {tool}
                    </Badge>
                  ))
                )}
              </div>
            </CardContent>
          </Card>
        ))}
      </div>

      <Card>
        <CardHeader>
          <CardTitle>Recent Agent Executions</CardTitle>
        </CardHeader>
        <CardContent className="space-y-2">
          {executions.length === 0 ? (
            <p className="text-sm text-muted-foreground">No agent executions recorded yet.</p>
          ) : (
            executions.slice(0, 10).map((ex: any) => (
              <div key={ex.id} className="p-3 rounded-lg border border-border flex items-center justify-between text-sm">
                <div>
                  <span className="font-medium capitalize">{ex.agent_name}</span>
                  <p className="text-xs text-muted-foreground">{ex.output_summary || ex.input_summary}</p>
                </div>
                <Badge variant={ex.status === "completed" ? "success" : "warning"}>{ex.status}</Badge>
              </div>
            ))
          )}
        </CardContent>
      </Card>
    </div>
  );
}
