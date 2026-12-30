import { useEffect, useState } from "react";
import { useAuthStore } from "@/store/authStore";
import type { LiveExecutionEvent } from "@/types";

export function useExecutionSocket() {
  const accessToken = useAuthStore((s) => s.accessToken);
  const [connected, setConnected] = useState(false);
  const [events, setEvents] = useState<LiveExecutionEvent[]>([]);

  useEffect(() => {
    if (!accessToken) {
      setConnected(false);
      return;
    }

    const wsBase =
      import.meta.env.VITE_WS_BASE_URL ||
      `${window.location.protocol === "https:" ? "wss:" : "ws:"}//${window.location.host}/ws`;

    const ws = new WebSocket(`${wsBase}/executions?token=${encodeURIComponent(accessToken)}`);

    ws.onopen = () => setConnected(true);
    ws.onclose = () => setConnected(false);
    ws.onmessage = (msg) => {
      try {
        const parsed = JSON.parse(msg.data) as LiveExecutionEvent;
        setEvents((prev) => [parsed, ...prev].slice(0, 50));
      } catch {
        // ignore malformed frames
      }
    };

    return () => {
      ws.close();
    };
  }, [accessToken]);

  return { connected, events, clearEvents: () => setEvents([]) };
}
