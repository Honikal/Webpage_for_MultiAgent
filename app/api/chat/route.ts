import { NextResponse } from "next/server";

const PYTHON_BACKEND_URL = process.env.PYTHON_BACKEND_URL || process.env.PYTHON || 'http://localhost:8000';

export async function POST(request: Request) {
  try {
    const { question, session_id } = await request.json();

    if (!question || question.trim() === '') {
      return NextResponse.json(
        { error: 'Se requiere una pregunta para que funcione el chat' },
        { status: 400 }
      );
    }

    const response = await fetch(`${PYTHON_BACKEND_URL}/ask`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({
        question,
        session_id: session_id || 'web-session',
        use_langfuse: true,
      }),
    });

    if (!response.ok) {
      const contentType = response.headers.get("content-type");

      let errorMessage = "Failed to get response from AI";

      if (contentType && contentType.includes("application/json")) {
        const error = await response.json();
        errorMessage = error.detail || errorMessage;
      } else {
        errorMessage = await response.text();
      }

      throw new Error(errorMessage);
    }

    const data = await response.json();

    return NextResponse.json({
      answer: data.answer,
      route: data.route,
      mode: data.route,
      sources: data.sources || [],
      retrieved_docs: data.retrieved_docs || [],
      traces: data.traces || [],
      tools_used: data.tools_used || [],
      memory_context: data.memory_context || [],
      mcp_results: data.mcp_results || null,
      session_id: data.session_id,
      success: true,
    });
  } catch (error) {
    console.error('Error in chat API:', error);
    return NextResponse.json(
      {
        error: 'Failed to process question',
        details: error instanceof Error ? error.message : 'Unknown error',
      },
      { status: 500 }
    );
  }
}
