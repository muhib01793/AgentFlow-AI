import { useQuery } from "@tanstack/react-query";
import { Link } from "react-router-dom";
import { Bot, CheckCircle2, FileText, FolderOpen, ListChecks, MessageSquare, Plus } from "lucide-react";
import { agentsApi, analyticsApi, tasksApi } from "@/services/api";
import { useAuthStore } from "@/store/authStore";
import { Badge, Button, Card, CardContent, CardHeader, CardTitle } from "@/components/ui";

export default function DashboardPage() {
  const user = useAuthStore((s) => s.user);
  const { data: overview } = useQuery({ queryKey: ["analytics-overview"], queryFn: analyticsApi.overview });
  const { data: tasks = [] } = useQuery({ queryKey: ["tasks"], queryFn: tasksApi.list });
  const { data: agents = [] } = useQuery({ queryKey: ["agents"], queryFn: agentsApi.list });

  const stats = [
    { label: "Total Tasks", value: overview?.tasks_total ?? 0, icon: ListChecks },
    { label: "Completed Tasks", value: overview?.tasks_completed ?? 0, icon: CheckCircle2 },
    { label: "Documents (RAG)", value: overview?.documents ?? 0, icon: FolderOpen },
    { label: "PDF Reports", value: overview?.reports ?? 0, icon: FileText },
  ];

  return (
    <div className="space-y-6 max-w-6xl mx-auto">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">Welcome back, {user?.full_name || "Explorer"}</h1>
          <p className="text-sm text-muted-foreground">Monitor autonomous agents, launch research tasks, and manage knowledge.</p>
        </div>
        <div className="flex gap-2">
          <Link to="/chat">
            <Button variant="outline">
              <MessageSquare className="h-4 w-4" /> AI Chat
            </Button>
          </Link>
          <Link to="/tasks">
            <Button>
              <Plus className="h-4 w-4" /> New AI Task
            </Button>
          </Link>
        </div>
      </div>

      {/* Stats */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        {stats.map((s) => (
          <Card key={s.label}>
            <CardHeader className="flex flex-row items-center justify-between pb-2">
              <CardTitle className="text-sm font-medium text-muted-foreground">{s.label}</CardTitle>
              <s.icon className="h-4 w-4 text-primary" />
            </CardHeader>
            <CardContent>
              <div className="text-2xl font-bold">{s.value}</div>
            </CardContent>
          </Card>
        ))}
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Recent Tasks */}
        <Card>
          <CardHeader className="flex flex-row items-center justify-between">
            <CardTitle>Recent Tasks</CardTitle>
            <Link to="/tasks" className="text-xs text-primary hover:underline">
              View all
            </Link>
          </CardHeader>
          <CardContent className="space-y-3">
            {tasks.length === 0 ? (
              <p className="text-sm text-muted-foreground">No tasks yet. Launch your first autonomous goal in Task Planner.</p>
            ) : (
              tasks.slice(0, 5).map((t) => (
                <div key={t.id} className="flex items-center justify-between p-3 rounded-lg border border-border bg-secondary/20">
                  <div className="min-w-0 pr-3">
                    <p className="text-sm font-medium truncate">{t.title}</p>
                    <p className="text-xs text-muted-foreground truncate">{t.goal}</p>
                  </div>
                  <Badge variant={t.status === "completed" ? "success" : t.status === "failed" ? "destructive" : "warning"}>
                    {t.status}
                  </Badge>
                </div>
              ))
            )}
          </CardContent>
        </Card>

        {/* Agent Status */}
        <Card>
          <CardHeader className="flex flex-row items-center justify-between">
            <CardTitle>Active Multi-Agent Fleet</CardTitle>
            <Link to="/agents" className="text-xs text-primary hover:underline">
              Manage
            </Link>
          </CardHeader>
          <CardContent className="space-y-3">
            {agents.map((a) => (
              <div key={a.id} className="flex items-center justify-between p-3 rounded-lg border border-border bg-secondary/20">
                <div className="flex items-center gap-3 min-w-0">
                  <Bot className="h-4 w-4 text-primary shrink-0" />
                  <div className="min-w-0">
                    <p className="text-sm font-medium capitalize">{a.name} Agent</p>
                    <p className="text-xs text-muted-foreground truncate">{a.role}</p>
                  </div>
                </div>
                <Badge variant={a.is_active ? "success" : "outline"}>{a.is_active ? "Ready" : "Idle"}</Badge>
              </div>
            ))}
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
