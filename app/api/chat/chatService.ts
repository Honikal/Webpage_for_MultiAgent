export interface Source {
  content: string;
  metadata: Record<string, any>;
}

export interface RetrievedDoc {
  file_name: string;
  page: string | number;
  content_preview: string;
}

export interface TraceItem {
  step?: string;
  message?: string;
  decision?: string;
  [key: string]: any;
}

export interface ChatResponse {
  answer: string;
  route: 'RAG' | 'DIRECT' | 'WEB' | 'TRANSACTION' | 'MEMORY' | 'SUMMARY';
  mode: 'RAG' | 'DIRECT' | 'WEB' | 'TRANSACTION' | 'MEMORY' | 'SUMMARY';
  sources: Source[];
  retrieved_docs: RetrievedDoc[];
  traces: TraceItem[];
  tools_used: string[];
  memory_context: any[];
  mcp_results?: Record<string, any> | null;
  session_id?: string;
  success: boolean;
}

export async function sendMessageToAgent(question: string): Promise<ChatResponse> {
  const response = await fetch('/api/chat', {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify({
      question,
      session_id: 'web-session',
    }),
  });

  if (!response.ok) {
    const errorData = await response.json();
    throw new Error(errorData.error || 'Error al obtener respuesta');
  }

  const data = await response.json();
  const route = data.route || data.mode || (data.sources?.length ? 'RAG' : 'DIRECT');

  return {
    answer: data.answer,
    route,
    mode: route,
    sources: data.sources || [],
    retrieved_docs: data.retrieved_docs || [],
    traces: data.traces || [],
    tools_used: data.tools_used || [],
    memory_context: data.memory_context || [],
    mcp_results: data.mcp_results || null,
    session_id: data.session_id,
    success: data.success ?? true,
  };
}
