import React, { useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { useOutletContext } from "react-router-dom";
import ReactMarkdown from "react-markdown";
import { Check, Play, ShieldAlert, XCircle } from "lucide-react";
import { tasksApi } from "@/services/api";
import type { LiveExecutionEvent, TaskItem } from "@/types";
import { Badge, Button, Card, CardContent, CardDescription, CardHeader, CardTitle, Input, Textarea } from "@/components/ui";

export default function TasksPage() {
  const qc = useQueryClient();
  const { liveEvents } = useOutletContext<{ liveEvents: LiveExecutionEvent[] }>();
  const [title, setTitle] = useState("");
  const [goal, setGoal] = useState("");
  const [requiresApproval, setRequiresApproval] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [selectedTask, setSelectedTask] = useState<TaskItem | null>(null);

  const { data: tasks = [] } = useQuery({
    queryKey: ["tasks"],
    queryFn: tasksApi.list,
    refetchInterval: 3000,
  });

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!goal.trim()) return;
    setSubmitting(true);
    try {
      const created = await tasksApi.create({
        title: title.trim() || undefined,
        goal: goal.trim(),
        requires_approval: requiresApproval,
      });
      setTitle("");
      setGoal("");
      setSelectedTask(created);
      await qc.invalidateQueries({ queryKey: ["tasks"] });
    } finally {
      setSubmitting(false);
    }
  };

  const handleApprove = async (id: string, approved: boolean) => {
    const updated = await tasksApi.approve(id, approved);
    setSelectedTask(updated);
    await qc.invalidateQueries({ queryKey: ["tasks"] });
  };

  const handleCancel = async (id: string) => {
    const updated = await tasksApi.cancel(id);
    setSelectedTask(updated);
    await qc.invalidateQueries({ queryKey: ["tasks"] });
  };

  const activeTask = tasks.find((t) => t.id === selectedTask?.id) || tasks[0] || null;

  return (
    <div className="max-w-7xl mx-auto space-y-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight">AI Task Planner & Execution</h1>
        <p className="text-sm text-muted-foreground">
          Submit complex goals. LangGraph plans, delegates to specialized agents, and streams live progress.
        </p>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Create Task Form + History */}
        <div className="space-y-4">
          <Card>
            <CardHeader>
              <CardTitle>Submit New Goal</CardTitle>
              <CardDescription>Describe what you want the multi-agent system to accomplish.</CardDescription>
            </CardHeader>
            <CardContent>
              <form onSubmit={handleCreate} className="space-y-3">
                <Input
                  value={title}
                  onChange={(e) => setTitle(e.target.value)}
                  placeholder="Optional short title..."
                />
                <Textarea
                  required
                  value={goal}
                  onChange={(e) => setGoal(e.target.value)}
                  placeholder="e.g., Research top AI trends in 2026, analyze key opportunities, and generate a PDF report."
                />
                <label className="flex items-center gap-2 text-xs text-muted-foreground cursor-pointer">
                  <input
                    type="checkbox"
                    checked={requiresApproval}
                    onChange={(e) => setRequiresApproval(e.target.checked)}
                  />
                  Require human approval before report generation
                </label>
                <Button type="submit" className="w-full" disabled={submitting || !goal.trim()}>
                  <Play className="h-4 w-4" /> {submitting ? "Launching..." : "Launch Autonomous Task"}
                </Button>
              </form>
            </CardContent>
          </Card>

          <Card>
            <CardHeader>
              <CardTitle>Task History</CardTitle>
            </CardHeader>
            <CardContent className="space-y-2 max-h-96 overflow-y-auto">
              {tasks.map((t) => (
                <div
                  key={t.id}
                  onClick={() => setSelectedTask(t)}
                  className={`p-3 rounded-lg border cursor-pointer transition-colors ${
                    activeTask?.id === t.id ? "border-primary bg-primary/10" : "border-border hover:bg-secondary/50"
                  }`}
                >
                  <div className="flex items-center justify-between gap-2">
                    <span className="text-sm font-medium truncate">{t.title}</span>
                    <Badge variant={t.status === "completed" ? "success" : t.status === "failed" ? "destructive" : "warning"}>
                      {t.status}
                    </Badge>
                  </div>
                  <p className="text-xs text-muted-foreground truncate mt-1">{t.goal}</p>
                </div>
              ))}
            </CardContent>
          </Card>
        </div>

        {/* Active Task Details & Plan */}
        <div className="lg:col-span-2 space-y-4">
          {activeTask ? (
            <Card>
              <CardHeader className="flex flex-row items-start justify-between gap-4">
                <div>
                  <CardTitle>{activeTask.title}</CardTitle>
                  <CardDescription className="mt-1">{activeTask.goal}</CardDescription>
                </div>
                <div className="flex items-center gap-2">
                  <Badge variant={activeTask.status === "completed" ? "success" : activeTask.status === "failed" ? "destructive" : "warning"}>
                    {activeTask.status}
                  </Badge>
                  {["pending", "running", "awaiting_approval"].includes(activeTask.status) && (
                    <Button variant="outline" size="sm" onClick={() => handleCancel(activeTask.id)}>
                      <XCircle className="h-4 w-4" /> Cancel
                    </Button>
                  )}
                </div>
              </CardHeader>
              <CardContent className="space-y-5">
                {activeTask.status === "awaiting_approval" && (
                  <div className="p-4 rounded-lg border border-amber-500/40 bg-amber-500/10 flex flex-col sm:flex-row sm:items-center justify-between gap-3">
                    <div className="flex items-center gap-2 text-sm text-amber-300">
                      <ShieldAlert className="h-5 w-5 shrink-0" />
                      <span>Human approval required before generating the final report.</span>
                    </div>
                    <div className="flex gap-2">
                      <Button size="sm" onClick={() => handleApprove(activeTask.id, true)}>
                        <Check className="h-4 w-4" /> Approve
                      </Button>
                      <Button size="sm" variant="destructive" onClick={() => handleApprove(activeTask.id, false)}>
                        Reject
                      </Button>
                    </div>
                  </div>
                )}

                {activeTask.execution_plan && activeTask.execution_plan.length > 0 && (
                  <div className="space-y-2">
                    <h4 className="text-sm font-semibold">Execution Plan</h4>
                    <div className="space-y-2">
                      {activeTask.execution_plan.map((step) => (
                        <div key={step.step_index} className="p-3 rounded-lg border border-border bg-secondary/20 flex items-start justify-between gap-3">
                          <div>
                            <p className="text-sm font-medium">
                              Step {step.step_index + 1}: {step.title}
                            </p>
                            <p className="text-xs text-muted-foreground capitalize">Agent: {step.agent}</p>
                            {step.output_summary && (
                              <p className="text-xs text-muted-foreground mt-1">{step.output_summary}</p>
                            )}
                          </div>
                          <Badge variant={step.status === "completed" ? "success" : step.status === "failed" ? "destructive" : "outline"}>
                            {step.status}
                          </Badge>
                        </div>
                      ))}
                    </div>
                  </div>
                )}

                {activeTask.final_output && (
                  <div className="space-y-2">
                    <h4 className="text-sm font-semibold">Final Output</h4>
                    <div className="p-4 rounded-lg border border-border bg-secondary/20 prose prose-invert prose-sm max-w-none">
                      <ReactMarkdown>{activeTask.final_output}</ReactMarkdown>
                    </div>
                  </div>
                )}

                {activeTask.sources && activeTask.sources.length > 0 && (
                  <div className="space-y-1.5">
                    <h4 className="text-sm font-semibold">Preserved Sources</h4>
                    <ul className="space-y-1 text-xs">
                      {activeTask.sources.map((s, idx) => (
                        <li key={idx}>
                          <a href={s.url} target="_blank" rel="noreferrer" className="text-primary hover:underline">
                            {s.title || s.url}
                          </a>
                        </li>
                      ))}
                    </ul>
                  </div>
                )}
              </CardContent>
            </Card>
          ) : (
            <Card className="p-8 text-center text-muted-foreground">
              Select or create a task to inspect its LangGraph execution plan.
            </Card>
          )}

          {/* Live WebSocket Event Stream */}
          <Card>
            <CardHeader>
              <CardTitle className="text-sm">Live Agent Execution Monitor (WebSocket)</CardTitle>
            </CardHeader>
            <CardContent className="max-h-48 overflow-y-auto space-y-1.5 text-xs font-mono">
              {liveEvents.length === 0 ? (
                <p className="text-muted-foreground">Waiting for live workflow events...</p>
              ) : (
                liveEvents.slice(0, 15).map((ev, i) => (
                  <div key={i} className="p-2 rounded bg-secondary/30 border border-border/50 flex justify-between gap-2">
                    <span>
                      [{ev.type}] {ev.agent || ev.tool || ""} {ev.message || ""}
                    </span>
                    <span className="text-muted-foreground shrink-0">
                      {new Date(ev.timestamp).toLocaleTimeString()}
                    </span>
                  </div>
                ))
              )}
            </CardContent>
          </Card>
        </div>
      </div>
    </div>
  );
}
