import { useEffect, useRef } from 'react';
import { analyze, evidencePool, type Analysis } from './analysis';
type Tool = {
  name: string;
  description: string;
  inputSchema: object;
  annotations: object;
  execute: (value: unknown) => unknown;
};
type ModelContext = {
  registerTool: (
    tool: Tool,
    options: { signal: AbortSignal },
  ) => void | Promise<void>;
};
/** Optional browser tools act only on the explicitly illustrative demo. */
export function useDemoTools(
  analysis: Analysis | null,
  onAnalyze: (analysis: Analysis, text: string, question: string) => void,
) {
  const current = useRef({ analysis, onAnalyze });
  useEffect(() => {
    current.current = { analysis, onAnalyze };
  }, [analysis, onAnalyze]);
  useEffect(() => {
    const context = (document as Document & { modelContext?: ModelContext })
      .modelContext;
    if (!context) return;
    const lifecycle = new AbortController();
    const register = (tool: Tool) => {
      try {
        void Promise.resolve(
          context.registerTool(tool, { signal: lifecycle.signal }),
        ).catch(() => {});
      } catch {
        /* Optional API; the application does not require WebMCP. */
      }
    };
    register({
      name: 'analyze_demo_discussion',
      description:
        'Analyze illustrative fixtures. No live verification. Replaces the current demo analysis.',
      inputSchema: {
        type: 'object',
        properties: {
          text: { type: 'string', minLength: 1, maxLength: 15000 },
          question: { type: 'string', maxLength: 500 },
        },
        required: ['text'],
        additionalProperties: false,
      },
      annotations: { readOnlyHint: false, untrustedContentHint: true },
      execute(input) {
        const p = input as { text?: unknown; question?: unknown };
        if (
          !p ||
          typeof p.text !== 'string' ||
          (p.question !== undefined && typeof p.question !== 'string') ||
          (typeof p.question === 'string' && p.question.length > 500)
        )
          throw new Error('Provide text and an optional question.');
        const question = typeof p.question === 'string' ? p.question : '';
        const next = analyze(p.text, question);
        current.current.onAnalyze(next, p.text, question);
        return {
          mode: next.mode,
          claimCount: next.claims.length,
          claims: next.claims.map((c) => ({ id: c.id, verdict: c.verdict })),
        };
      },
    });
    register({
      name: 'read_demo_analysis',
      description:
        'Read the current illustrative claim analysis and shared evidence IDs.',
      inputSchema: {
        type: 'object',
        properties: {},
        additionalProperties: false,
      },
      annotations: { readOnlyHint: true, untrustedContentHint: true },
      execute() {
        const a = current.current.analysis;
        return a
          ? {
              mode: a.mode,
              claims: a.claims,
              sharedEvidenceIds: evidencePool(a).map((e) => e.id),
            }
          : { status: 'no_analysis' };
      },
    });
    return () => lifecycle.abort();
  }, []);
}
