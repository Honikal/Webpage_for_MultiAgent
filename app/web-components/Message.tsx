'use client';

import { useState } from "react";

interface Source {
  content: string;
  metadata: Record<string, any>;
}

interface RetrievedDoc {
  file_name: string;
  page: string | number;
  content_preview: string;
}

interface MessageProps {
  text: string;
  sender: 'user' | 'ai';
  index: number;
  timestamp?: Date;
  mode?: 'RAG' | 'DIRECT' | 'WEB' | 'TRANSACTION' | 'MEMORY' | 'SUMMARY';
  sources?: Source[];
  retrieved_docs?: RetrievedDoc[];
  traces?: Array<Record<string, any>>;
  tools_used?: string[];
  memory_context?: any[];
  mcp_results?: Record<string, any> | null;
}

function modeLabel(mode: string) {
  const labels: Record<string, string> = {
    RAG: 'Modo RAG',
    DIRECT: 'Modo Directo',
    WEB: 'Modo Web',
    TRANSACTION: 'Modo Transaccional',
    MEMORY: 'Modo Memoria',
    SUMMARY: 'Modo Resumidor',
  };
  return labels[mode] || mode;
}

function modeClass(mode: string) {
  if (mode === 'RAG') return 'bg-green-100 dark:bg-green-900/30 text-green-700 dark:text-green-300';
  if (mode === 'WEB') return 'bg-purple-100 dark:bg-purple-900/30 text-purple-700 dark:text-purple-300';
  if (mode === 'TRANSACTION') return 'bg-orange-100 dark:bg-orange-900/30 text-orange-700 dark:text-orange-300';
  if (mode === 'MEMORY' || mode === 'SUMMARY') return 'bg-yellow-100 dark:bg-yellow-900/30 text-yellow-700 dark:text-yellow-300';
  return 'bg-blue-100 dark:bg-blue-900/30 text-blue-700 dark:text-blue-300';
}

export const Message = ({
  text,
  sender,
  index,
  timestamp,
  mode,
  sources,
  retrieved_docs,
  traces,
  tools_used,
  memory_context,
  mcp_results,
}: MessageProps) => {
  const [showDebug, setShowDebug] = useState(false);

  const docs = retrieved_docs && retrieved_docs.length > 0
    ? retrieved_docs
    : (sources || []).map((source) => ({
        file_name: source.metadata?.file_name || source.metadata?.source || 'Fuente',
        page: source.metadata?.page || 'sin página',
        content_preview: source.content,
      }));

  return (
    <div className={`flex ${sender === 'user' ? 'justify-end' : 'justify-start'}`}>
      <div className={`
        max-w-3xl p-4 rounded-lg shadow-md transition-all duration-200
        ${sender === 'user'
          ? 'bg-blue-100 dark:bg-blue-900/50 text-right'
          : 'bg-gray-100 dark:bg-gray-800 text-left'
        }
        hover:scale-[1.01] hover:shadow-lg
      `}>
        <p className="text-gray-800 dark:text-gray-100 break-words text-left whitespace-pre-wrap overflow-wrap-anywhere">
          {text}
        </p>

        {sender === 'ai' && mode && (
          <div className="mt-3 pt-2 border-t border-gray-200 dark:border-gray-700">
            <div className="flex items-center justify-between gap-3">
              <div className="flex items-center gap-2 flex-wrap">
                <span className={`text-xs px-2 py-1 rounded-full ${modeClass(mode)}`}>
                  {modeLabel(mode)}
                </span>

                {tools_used && tools_used.length > 0 && (
                  <span className="text-xs px-2 py-1 rounded-full bg-gray-200 dark:bg-gray-700 text-gray-700 dark:text-gray-200">
                    Herramientas: {tools_used.length}
                  </span>
                )}

                <button
                  onClick={() => setShowDebug(!showDebug)}
                  className="text-xs text-gray-500 dark:text-gray-400 hover:text-gray-700 dark:hover:text-gray-300 underline"
                >
                  {showDebug ? 'Ocultar trazas' : 'Ver trazas / RAG'}
                </button>
              </div>

              {timestamp && (
                <span className="text-xs text-gray-400 dark:text-gray-500">
                  {timestamp.toLocaleTimeString()}
                </span>
              )}
            </div>

            {showDebug && (
              <div className="mt-3 space-y-3 text-xs text-gray-600 dark:text-gray-300">
                {tools_used && tools_used.length > 0 && (
                  <div className="bg-gray-50 dark:bg-gray-900/50 p-2 rounded">
                    <p className="font-semibold mb-1">Herramientas usadas:</p>
                    <pre className="whitespace-pre-wrap break-words">{JSON.stringify(tools_used, null, 2)}</pre>
                  </div>
                )}

                {traces && traces.length > 0 && (
                  <div className="bg-gray-50 dark:bg-gray-900/50 p-2 rounded">
                    <p className="font-semibold mb-1">Trazas del orquestador:</p>
                    <pre className="whitespace-pre-wrap break-words max-h-72 overflow-y-auto">{JSON.stringify(traces, null, 2)}</pre>
                  </div>
                )}

                {docs && docs.length > 0 && (
                  <div className="bg-gray-50 dark:bg-gray-900/50 p-2 rounded">
                    <p className="font-semibold mb-2">Documentos recuperados por RAG:</p>
                    <div className="space-y-2 max-h-72 overflow-y-auto">
                      {docs.map((doc, idx) => (
                        <div key={idx} className="border border-gray-200 dark:border-gray-700 rounded p-2">
                          <p className="font-mono text-xs">
                            {doc.file_name} | página: {String(doc.page)}
                          </p>
                          <p className="mt-1">{doc.content_preview}</p>
                        </div>
                      ))}
                    </div>
                  </div>
                )}

                {memory_context && memory_context.length > 0 && (
                  <div className="bg-gray-50 dark:bg-gray-900/50 p-2 rounded">
                    <p className="font-semibold mb-1">Memoria consultada:</p>
                    <pre className="whitespace-pre-wrap break-words max-h-60 overflow-y-auto">{JSON.stringify(memory_context, null, 2)}</pre>
                  </div>
                )}

                {mcp_results && Object.keys(mcp_results).length > 0 && (
                  <div className="bg-gray-50 dark:bg-gray-900/50 p-2 rounded">
                    <p className="font-semibold mb-1">Resultado MCP:</p>
                    <pre className="whitespace-pre-wrap break-words max-h-60 overflow-y-auto">{JSON.stringify(mcp_results, null, 2)}</pre>
                  </div>
                )}
              </div>
            )}
          </div>
        )}

        {sender === 'user' && timestamp && (
          <div className="mt-2 flex justify-end">
            <span className="text-xs text-gray-400 dark:text-gray-500">
              {timestamp.toLocaleTimeString()}
            </span>
          </div>
        )}
      </div>
    </div>
  );
};
