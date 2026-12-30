export interface User {
  id: string;
  email: string;
  full_name: string;
  role: string;
  is_active: boolean;
  created_at: string;
}

export interface TokenResponse {
  access_token: string;
  refresh_token: string;
  token_type: string;
  expires_in: number;
  user: User;
}

export interface UserSettings {
  preferred_llm_provider: string;
  preferred_model: string;
  temperature: string;
  theme: "dark" | "light";
  enable_memory: boolean;
  require_tool_approval: boolean;
  max_workflow_steps: number;
}

export interface SourceRef {
  title: string;
  url: string;
  score?: number;
}

export interface ChatMessage {
  id: string;
  conversation_id: string;
  role: "user" | "assistant" | "system" | "tool";
  content: string;
  sources?: SourceRef[] | null;
  tool_calls?: Array<Record<string, unknown>> | null;
  agent_status?: string | null;
  created_at: string;
}

export interface Conversation {
  id: string;
  title: string;
  model: string;
  created_at: string;
  updated_at: string;
  messages?: ChatMessage[];
}

export interface PlanStep {
  step_index: number;
  title: string;
  agent: string;
  status: string;
  depends_on?: number[];
  output_summary?: string;
}

export interface TaskItem {
  id: string;
  title: string;
  goal: string;
  status: string;
  execution_plan?: PlanStep[] | null;
  final_output?: string | null;
  sources?: SourceRef[] | null;
  error_message?: string | null;
  requires_approval: boolean;
  approval_status?: string | null;
  thread_id: string;
  created_at: string;
  updated_at: string;
  completed_at?: string | null;
}

export interface AgentItem {
  id: string;
  name: string;
  role: string;
  description: string;
  allowed_tools: string[];
  is_active: boolean;
  config: Record<string, unknown>;
}

export interface WorkflowItem {
  id: string;
  name: string;
  description: string;
  graph_definition: Record<string, unknown>;
  is_template: boolean;
  created_at: string;
}

export interface DocumentItem {
  id: string;
  filename: string;
  original_filename: string;
  file_type: string;
  file_size_bytes: number;
  status: string;
  chunk_count: number;
  extracted_preview?: string | null;
  error_message?: string | null;
  created_at: string;
}

export interface MemoryItem {
  id: string;
  category: "preference" | "fact" | "interaction";
  content: string;
  source: string;
  importance: number;
  created_at: string;
  updated_at: string;
}

export interface ReportItem {
  id: string;
  task_id?: string | null;
  title: string;
  executive_summary: string;
  content_json: Record<string, unknown>;
  sources?: SourceRef[] | null;
  created_at: string;
}

export interface AnalyticsOverview {
  tasks_total: number;
  tasks_completed: number;
  tasks_failed: number;
  conversations: number;
  documents: number;
  memories: number;
  reports: number;
}

export interface LiveExecutionEvent {
  type: string;
  task_id?: string;
  agent?: string;
  next_agent?: string;
  tool?: string;
  message?: string;
  status?: string;
  timestamp: string;
}
