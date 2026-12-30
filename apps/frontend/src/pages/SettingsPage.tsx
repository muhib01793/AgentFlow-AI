import React, { useEffect, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { authApi } from "@/services/api";
import { useAuthStore } from "@/store/authStore";
import { Button, Card, CardContent, CardDescription, CardHeader, CardTitle, Input } from "@/components/ui";

export default function SettingsPage() {
  const { user, setUser, theme, setTheme } = useAuthStore();
  const [fullName, setFullName] = useState(user?.full_name || "");
  const [model, setModel] = useState("gemini-3.5-flash-lite");
  const [maxSteps, setMaxSteps] = useState(25);
  const [savedMsg, setSavedMsg] = useState("");

  const { data: settingsData } = useQuery({ queryKey: ["user-settings"], queryFn: authApi.getSettings });

  useEffect(() => {
    if (settingsData) {
      const m = settingsData.preferred_model;
      setModel(m === "gemini-2.5-flash" ? "gemini-3.5-flash-lite" : m);
      setMaxSteps(settingsData.max_workflow_steps);
    }
  }, [settingsData]);

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    setSavedMsg("");
    const updatedUser = await authApi.updateProfile({ full_name: fullName });
    setUser(updatedUser);
    await authApi.updateSettings({
      preferred_model: model,
      max_workflow_steps: maxSteps,
      theme,
    });
    setSavedMsg("Settings saved successfully.");
  };

  return (
    <div className="max-w-3xl mx-auto space-y-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight">Settings</h1>
        <p className="text-sm text-muted-foreground">Manage your profile, AI model preferences, and workflow guardrails.</p>
      </div>

      <Card>
        <CardHeader>
          <CardTitle>Profile & AI Configuration</CardTitle>
          <CardDescription>API keys are stored securely on the backend and never exposed to the browser.</CardDescription>
        </CardHeader>
        <CardContent>
          <form onSubmit={handleSave} className="space-y-4">
            {savedMsg && <div className="p-3 rounded-md bg-emerald-500/15 text-emerald-400 text-sm">{savedMsg}</div>}
            <div className="space-y-1.5">
              <label className="text-sm font-medium">Full Name</label>
              <Input value={fullName} onChange={(e) => setFullName(e.target.value)} required />
            </div>
            <div className="space-y-1.5">
              <label className="text-sm font-medium">Preferred Gemini Model</label>
              <Input value={model} onChange={(e) => setModel(e.target.value)} />
            </div>
            <div className="space-y-1.5">
              <label className="text-sm font-medium">Max Workflow Steps Guardrail</label>
              <Input type="number" min={1} max={50} value={maxSteps} onChange={(e) => setMaxSteps(Number(e.target.value))} />
            </div>
            <div className="space-y-1.5">
              <label className="text-sm font-medium">Theme</label>
              <div className="flex gap-2">
                <Button type="button" variant={theme === "dark" ? "primary" : "outline"} onClick={() => setTheme("dark")}>
                  Dark Navy
                </Button>
                <Button type="button" variant={theme === "light" ? "primary" : "outline"} onClick={() => setTheme("light")}>
                  Light
                </Button>
              </div>
            </div>
            <Button type="submit">Save Changes</Button>
          </form>
        </CardContent>
      </Card>
    </div>
  );
}
