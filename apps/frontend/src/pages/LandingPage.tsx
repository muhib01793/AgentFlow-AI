import { Link } from "react-router-dom";
import { ArrowRight, Bot, Brain, CheckCircle2, FileText, GitBranch, Globe, Shield } from "lucide-react";
import { Button, Card, CardContent, CardHeader, CardTitle } from "@/components/ui";

const FEATURES = [
  {
    icon: GitBranch,
    title: "LangGraph Multi-Agent Workflows",
    desc: "Planner, Research, Analysis, Document, Report, and Supervisor agents collaborate with conditional routing.",
  },
  {
    icon: Globe,
    title: "Live Web Research & Citations",
    desc: "Powered by Tavily Search to gather real-time evidence while preserving every source URL.",
  },
  {
    icon: Brain,
    title: "Isolated RAG & Long-Term Memory",
    desc: "ChromaDB vector retrieval for PDF, DOCX, and TXT files with strict per-user data isolation.",
  },
  {
    icon: FileText,
    title: "Executive PDF Reports",
    desc: "Automatically compile findings, methodology, and recommendations into downloadable PDF reports.",
  },
  {
    icon: Shield,
    title: "Human-in-the-Loop Guardrails",
    desc: "Approval gates, safe asteval math execution, step limits, and JWT-authenticated endpoints.",
  },
  {
    icon: Bot,
    title: "Provider-Agnostic AI Core",
    desc: "Google Gemini primary integration with a clean abstraction for OpenAI and Anthropic.",
  },
];

export default function LandingPage() {
  return (
    <div className="min-h-screen bg-background text-foreground">
      <header className="border-b border-border/60 bg-card/40 backdrop-blur sticky top-0 z-20">
        <div className="max-w-6xl mx-auto px-4 h-16 flex items-center justify-between">
          <div className="flex items-center gap-2.5">
            <div className="h-8 w-8 rounded-lg bg-primary/20 border border-primary/40 flex items-center justify-center text-primary">
              <Bot className="h-5 w-5" />
            </div>
            <span className="font-bold tracking-tight">AgentFlow AI</span>
          </div>
          <div className="flex items-center gap-3">
            <Link to="/login">
              <Button variant="ghost">Sign In</Button>
            </Link>
            <Link to="/register">
              <Button>Get Started</Button>
            </Link>
          </div>
        </div>
      </header>

      <main>
        {/* Hero */}
        <section className="max-w-6xl mx-auto px-4 py-20 text-center space-y-6">
          <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full border border-primary/30 bg-primary/10 text-primary text-xs font-medium">
            Autonomous AI Research & Productivity Platform
          </div>
          <h1 className="text-4xl sm:text-6xl font-bold tracking-tight max-w-4xl mx-auto leading-tight">
            Turn Natural Language Goals into{" "}
            <span className="text-primary">Autonomous Multi-Agent Execution</span>
          </h1>
          <p className="text-muted-foreground text-lg max-w-2xl mx-auto">
            AgentFlow AI plans complex tasks, searches the live web, queries your private documents,
            analyzes data, and generates executive PDF reports—with real-time monitoring and human approvals.
          </p>
          <div className="flex flex-wrap items-center justify-center gap-4 pt-2">
            <Link to="/register">
              <Button size="lg">
                Launch Workspace <ArrowRight className="h-4 w-4" />
              </Button>
            </Link>
            <Link to="/login">
              <Button variant="outline" size="lg">
                Sign In to Dashboard
              </Button>
            </Link>
          </div>
        </section>

        {/* Features */}
        <section className="max-w-6xl mx-auto px-4 py-14">
          <h2 className="text-2xl font-bold text-center mb-10">Enterprise Agentic Capabilities</h2>
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5">
            {FEATURES.map((f) => (
              <Card key={f.title} className="bg-card/80">
                <CardHeader>
                  <div className="h-10 w-10 rounded-lg bg-primary/15 text-primary flex items-center justify-center mb-2">
                    <f.icon className="h-5 w-5" />
                  </div>
                  <CardTitle>{f.title}</CardTitle>
                </CardHeader>
                <CardContent>
                  <p className="text-sm text-muted-foreground">{f.desc}</p>
                </CardContent>
              </Card>
            ))}
          </div>
        </section>

        {/* How it works & Stack */}
        <section className="max-w-6xl mx-auto px-4 py-14 border-t border-border/60">
          <div className="grid md:grid-cols-2 gap-10 items-start">
            <div className="space-y-4">
              <h2 className="text-2xl font-bold">How It Works</h2>
              <ol className="space-y-3 text-sm text-muted-foreground">
                <li>1. <strong className="text-foreground">Describe your goal</strong> in plain English.</li>
                <li>2. <strong className="text-foreground">Planner Agent</strong> decomposes the goal into dependent steps.</li>
                <li>3. <strong className="text-foreground">Supervisor Agent</strong> routes work to Research, Document, or Analysis agents.</li>
                <li>4. <strong className="text-foreground">Human Approval</strong> pauses sensitive actions before final report generation.</li>
                <li>5. <strong className="text-foreground">Report Agent</strong> outputs structured insights and a downloadable PDF.</li>
              </ol>
            </div>
            <div className="space-y-4">
              <h2 className="text-2xl font-bold">Production Tech Stack</h2>
              <div className="grid grid-cols-2 gap-3 text-sm">
                {[
                  "React + TypeScript + Vite",
                  "FastAPI + Python 3.12",
                  "Google Gemini + LangChain",
                  "LangGraph Checkpoints",
                  "PostgreSQL + Alembic",
                  "Redis + ChromaDB + Tavily",
                ].map((tech) => (
                  <div key={tech} className="flex items-center gap-2 p-3 rounded-lg border border-border bg-card">
                    <CheckCircle2 className="h-4 w-4 text-primary shrink-0" />
                    <span>{tech}</span>
                  </div>
                ))}
              </div>
            </div>
          </div>
        </section>

        {/* Pricing */}
        <section className="max-w-6xl mx-auto px-4 py-14 border-t border-border/60">
          <h2 className="text-2xl font-bold text-center mb-10">Simple, Transparent Plans</h2>
          <div className="grid md:grid-cols-3 gap-6">
            {[
              { name: "Starter", price: "$0", desc: "Self-hosted developer tier", items: ["6 Built-in Agents", "Local ChromaDB & RAG", "PDF Report Export"] },
              { name: "Pro", price: "$29/mo", desc: "For autonomous researchers", items: ["Unlimited Workflows", "Live WebSocket Monitoring", "Human-in-the-Loop Gates"] },
              { name: "Enterprise", price: "Custom", desc: "Dedicated cloud deployment", items: ["SSO & RBAC", "Custom MCP Servers", "Dedicated Postgres & Redis"] },
            ].map((tier) => (
              <Card key={tier.name}>
                <CardHeader>
                  <CardTitle>{tier.name}</CardTitle>
                  <p className="text-2xl font-bold pt-2">{tier.price}</p>
                  <p className="text-xs text-muted-foreground">{tier.desc}</p>
                </CardHeader>
                <CardContent className="space-y-2">
                  {tier.items.map((item) => (
                    <div key={item} className="flex items-center gap-2 text-sm">
                      <CheckCircle2 className="h-4 w-4 text-primary" />
                      <span>{item}</span>
                    </div>
                  ))}
                </CardContent>
              </Card>
            ))}
          </div>
        </section>
      </main>
    </div>
  );
}
