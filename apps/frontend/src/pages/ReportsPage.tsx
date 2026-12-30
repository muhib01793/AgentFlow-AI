import { useQuery } from "@tanstack/react-query";
import { Download, FileText } from "lucide-react";
import { reportsApi } from "@/services/api";
import { useAuthStore } from "@/store/authStore";
import { Button, Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui";

export default function ReportsPage() {
  const accessToken = useAuthStore((s) => s.accessToken);
  const { data: reports = [] } = useQuery({ queryKey: ["reports"], queryFn: reportsApi.list });

  const handleDownload = async (id: string, title: string) => {
    const res = await fetch(reportsApi.downloadUrl(id), {
      headers: { Authorization: `Bearer ${accessToken}` },
    });
    if (!res.ok) return;
    const blob = await res.blob();
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `${title.slice(0, 40).replace(/\s+/g, "_")}.pdf`;
    a.click();
    URL.revokeObjectURL(url);
  };

  return (
    <div className="max-w-6xl mx-auto space-y-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight">Generated Reports</h1>
        <p className="text-sm text-muted-foreground">Preview structured research reports and download formatted PDFs.</p>
      </div>

      {reports.length === 0 ? (
        <Card className="p-8 text-center text-muted-foreground">
          No PDF reports generated yet. Ask the Task Planner to generate a report for your goal.
        </Card>
      ) : (
        <div className="grid gap-4">
          {reports.map((r) => (
            <Card key={r.id}>
              <CardHeader className="flex flex-row items-start justify-between gap-4">
                <div>
                  <CardTitle className="flex items-center gap-2">
                    <FileText className="h-5 w-5 text-primary" /> {r.title}
                  </CardTitle>
                  <CardDescription className="mt-1">
                    Generated {new Date(r.created_at).toLocaleString()}
                  </CardDescription>
                </div>
                <Button size="sm" onClick={() => handleDownload(r.id, r.title)}>
                  <Download className="h-4 w-4" /> Download PDF
                </Button>
              </CardHeader>
              <CardContent className="space-y-3">
                <p className="text-sm text-muted-foreground whitespace-pre-line">{r.executive_summary}</p>
                {r.sources && r.sources.length > 0 && (
                  <p className="text-xs text-primary">{r.sources.length} cited source URLs included in PDF</p>
                )}
              </CardContent>
            </Card>
          ))}
        </div>
      )}
    </div>
  );
}
