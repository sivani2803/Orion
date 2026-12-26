import React, { useEffect, useRef, useState } from 'react';
import { Link } from 'react-router-dom';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { AnimatePresence, motion } from 'framer-motion';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import rehypeSanitize from 'rehype-sanitize';
import {
  Bot,
  Check,
  ChevronDown,
  Copy,
  Loader2,
  MessageSquarePlus,
  RotateCcw,
  Search,
  Send,
  Sparkles,
  Square,
  Table2,
  Trash2,
} from 'lucide-react';
import { toast } from 'sonner';
import { PageTransition } from '@/components/animations/MotionPrimitives';
import { Badge, EmptyState, PageHeader } from '@/components/ui/Primitives';
import { ReadAloudButton } from '@/components/voice/ReadAloudButton';
import { EditorialIllustration } from '@/components/ui/EditorialIllustrations';
import { OrionPlotlyChart } from '@/components/charts/OrionPlotlyChart';
import { useActiveDataset } from '@/hooks/useDatasets';
import { assistantService } from '@/services/intelligenceService';
import { extractApiError } from '@/services/apiClient';
import type { ConversationMessage } from '@/types/api';
import { formatRelativeTime, safeCellDisplay } from '@/utils/format';

const SUGGESTED_PROMPTS = [
  'Explain this dataset in simple language.',
  'Which category has the highest total value?',
  'What are the most significant trends over time?',
  'Which variables are strongly correlated?',
  'Identify unusual observations or anomalies.',
  'Compare performance across top groups.',
];

function extractTableRows(result?: Record<string, unknown> | null): Record<string, unknown>[] {
  if (!result) return [];
  for (const key of ['rows', 'records', 'top_groups', 'data', 'items']) {
    const val = result[key];
    if (Array.isArray(val) && val.length > 0 && typeof val[0] === 'object' && val[0] !== null) {
      return val as Record<string, unknown>[];
    }
  }
  return [];
}

export const OrionCopilot: React.FC = () => {
  const queryClient = useQueryClient();
  const { activeDatasetId, activeVersionId, activeDataset } = useActiveDataset();

  const [conversationId, setConversationId] = useState<number | null>(null);
  const [messages, setMessages] = useState<ConversationMessage[]>([]);
  const [question, setQuestion] = useState('');
  const [convSearch, setConvSearch] = useState('');
  const [isStreaming, setIsStreaming] = useState(false);
  const [copiedId, setCopiedId] = useState<number | null>(null);
  const [expandedTables, setExpandedTables] = useState<Record<number, boolean>>({});
  const abortRef = useRef<AbortController | null>(null);
  const endRef = useRef<HTMLDivElement | null>(null);

  const convsQuery = useQuery({
    queryKey: ['assistant-conversations'],
    queryFn: () => assistantService.listConversations(),
  });

  useEffect(() => {
    endRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages, isStreaming]);

  const loadConversation = async (id: number) => {
    try {
      const detail = await assistantService.getConversation(id);
      setConversationId(detail.id);
      setMessages(detail.messages);
    } catch (err) {
      toast.error(extractApiError(err, 'Could not load conversation.'));
    }
  };

  const deleteConvMutation = useMutation({
    mutationFn: (id: number) => assistantService.deleteConversation(id),
    onSuccess: (_, id) => {
      if (conversationId === id) {
        setConversationId(null);
        setMessages([]);
      }
      queryClient.invalidateQueries({ queryKey: ['assistant-conversations'] });
      toast.success('Conversation deleted.');
    },
    onError: (err) => toast.error(extractApiError(err)),
  });

  const handleSend = async (promptText?: string) => {
    const q = (promptText ?? question).trim();
    if (!q || !activeDatasetId || isStreaming) return;

    setQuestion('');
    const optimisticUserMsg: ConversationMessage = {
      id: Date.now(),
      role: 'user',
      content: q,
      used_fallback: false,
      created_at: new Date().toISOString(),
    };
    setMessages((prev) => [...prev, optimisticUserMsg]);
    setIsStreaming(true);

    const controller = new AbortController();
    abortRef.current = controller;

    try {
      const resp = await assistantService.chat(
        {
          dataset_id: activeDatasetId,
          version_id: activeVersionId,
          conversation_id: conversationId,
          question: q,
        },
        controller.signal
      );

      setConversationId(resp.conversation_id);
      setMessages((prev) => [
        ...prev,
        {
          id: resp.message_id,
          role: 'assistant',
          content: resp.narrative,
          intent: resp.intent,
          execution_plan_json: resp.execution_plan,
          computed_result_json: resp.computed_result,
          visualization_json: resp.recommended_visualization,
          used_fallback: resp.used_fallback,
          model_name: resp.model_name,
          created_at: resp.created_at,
        },
      ]);
      queryClient.invalidateQueries({ queryKey: ['assistant-conversations'] });
    } catch (err) {
      const msg = extractApiError(err, 'Failed to analyze your question.');
      if (msg !== 'Request cancelled.') {
        toast.error(msg);
        setMessages((prev) => [
          ...prev,
          {
            id: Date.now() + 1,
            role: 'assistant',
            content: `**Analysis interrupted:** ${msg}`,
            used_fallback: true,
            created_at: new Date().toISOString(),
          },
        ]);
      }
    } finally {
      setIsStreaming(false);
      abortRef.current = null;
    }
  };

  const handleCopy = async (id: number, content: string) => {
    await navigator.clipboard.writeText(content);
    setCopiedId(id);
    toast.success('Response copied.');
    setTimeout(() => setCopiedId(null), 1600);
  };

  const handleRetryLast = (msgIdx: number) => {
    const prevUser = [...messages].slice(0, msgIdx).reverse().find((m) => m.role === 'user');
    if (prevUser) {
      void handleSend(prevUser.content);
    }
  };

  const handleStop = () => {
    abortRef.current?.abort();
    setIsStreaming(false);
  };

  const handleNewChat = () => {
    setConversationId(null);
    setMessages([]);
    setQuestion('');
  };

  if (!activeDatasetId) {
    return (
      <PageTransition>
        <PageHeader title="ORION Copilot" />
        <EmptyState
          illustration="conversations"
          title="Select a dataset to begin conversing"
          description="ORION Copilot answers natural-language questions using validated Pandas execution, Plotly figures, and Groq LLM narratives."
          action={<Link to="/app/datasets" className="orion-btn-primary">Select Dataset</Link>}
        />
      </PageTransition>
    );
  }

  const filteredConvs = (convsQuery.data ?? []).filter((c) =>
    c.title.toLowerCase().includes(convSearch.trim().toLowerCase())
  );

  return (
    <PageTransition className="flex h-[calc(100vh-8rem)] min-h-[560px] flex-col">
      <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-3">
          <div className="relative flex h-11 w-11 items-center justify-center rounded-2xl bg-gradient-to-br from-indigo-cosmic to-teal-muted text-white shadow-soft">
            <Bot className="h-5 w-5" />
            {isStreaming && (
              <span className="absolute inset-0 rounded-2xl border-2 border-indigo-electric animate-pulse-ring" />
            )}
            <span className="absolute -bottom-0.5 -right-0.5 h-3 w-3 rounded-full border-2 border-surface bg-emerald-orion" />
          </div>
          <div>
            <h1 className="font-display text-xl font-bold text-ink sm:text-2xl">ORION Copilot</h1>
            <p className="text-xs text-ink-muted">
              Grounded analysis on <span className="font-medium text-ink">{activeDataset?.name}</span>
            </p>
          </div>
        </div>
        <button type="button" onClick={handleNewChat} className="orion-btn-secondary py-2 text-xs">
          <MessageSquarePlus className="h-4 w-4" />
          New Conversation
        </button>
      </div>

      <div className="grid min-h-0 flex-1 grid-cols-1 gap-4 lg:grid-cols-12">
        {/* Conversation History Sidebar */}
        <aside className="orion-card hidden min-h-0 flex-col p-3 lg:col-span-3 lg:flex">
          <div className="relative mb-2.5">
            <Search className="pointer-events-none absolute left-2.5 top-1/2 h-3.5 w-3.5 -translate-y-1/2 text-ink-muted" />
            <input
              type="search"
              value={convSearch}
              onChange={(e) => setConvSearch(e.target.value)}
              placeholder="Search threads…"
              className="orion-input py-1.5 pl-8 text-xs"
            />
          </div>
          <div className="flex-1 space-y-1 overflow-y-auto pr-1">
            {filteredConvs.length === 0 ? (
              <p className="px-2 py-6 text-center text-xs text-ink-muted">No conversations yet.</p>
            ) : (
              filteredConvs.map((c) => (
                <div
                  key={c.id}
                  onClick={() => loadConversation(c.id)}
                  className={`group flex cursor-pointer items-center justify-between gap-2 rounded-xl px-3 py-2 text-xs transition ${
                    conversationId === c.id
                      ? 'bg-indigo-50 text-indigo-cosmic dark:bg-indigo-950/60 dark:text-indigo-200'
                      : 'text-ink-secondary hover:bg-surface-muted'
                  }`}
                >
                  <div className="min-w-0">
                    <p className="truncate font-medium">{c.title}</p>
                    <p className="text-[10px] text-ink-muted">
                      {c.message_count} msgs • {formatRelativeTime(c.updated_at)}
                    </p>
                  </div>
                  <button
                    type="button"
                    onClick={(e) => {
                      e.stopPropagation();
                      deleteConvMutation.mutate(c.id);
                    }}
                    aria-label="Delete conversation"
                    className="rounded p-1 text-ink-muted opacity-0 transition group-hover:opacity-100 hover:text-rose-600"
                  >
                    <Trash2 className="h-3.5 w-3.5" />
                  </button>
                </div>
              ))
            )}
          </div>
        </aside>

        {/* Main Chat Pane */}
        <section className="orion-card flex min-h-0 flex-col lg:col-span-9">
          <div className="flex-1 space-y-5 overflow-y-auto p-4 sm:p-6">
            {messages.length === 0 ? (
              <div className="flex h-full flex-col items-center justify-center py-6 text-center">
                <EditorialIllustration kind="conversations" className="h-36 w-56" />
                <h2 className="mt-5 font-display text-xl font-bold text-ink">
                  What would you like to discover?
                </h2>
                <p className="mt-1.5 max-w-md text-xs text-ink-secondary">
                  Ask questions in plain language. Every answer is backed by validated Python computations and optional interactive visualizations.
                </p>
                <div className="mt-6 grid max-w-2xl grid-cols-1 gap-2 sm:grid-cols-2">
                  {SUGGESTED_PROMPTS.map((p) => (
                    <motion.button
                      key={p}
                      type="button"
                      whileHover={{ y: -2 }}
                      whileTap={{ scale: 0.98 }}
                      onClick={() => handleSend(p)}
                      className="rounded-xl border border-line bg-surface-muted/40 px-3.5 py-2.5 text-left text-xs text-ink-secondary transition hover:border-indigo-electric/45 hover:bg-indigo-50/50 hover:text-ink dark:hover:bg-indigo-950/30"
                    >
                      <Sparkles className="mr-1.5 inline h-3 w-3 text-indigo-cosmic dark:text-indigo-400" />
                      {p}
                    </motion.button>
                  ))}
                </div>
              </div>
            ) : (
              <AnimatePresence initial={false}>
                {messages.map((m, idx) => {
                  const tableRows = m.role !== 'user' ? extractTableRows(m.computed_result_json) : [];
                  const tableOpen = !!expandedTables[m.id];
                  return (
                    <motion.div
                      key={m.id}
                      initial={{ opacity: 0, y: 10 }}
                      animate={{ opacity: 1, y: 0 }}
                      transition={{ duration: 0.24, ease: [0.22, 1, 0.36, 1] }}
                      className={`flex gap-3 ${m.role === 'user' ? 'justify-end' : 'justify-start'}`}
                    >
                      {m.role !== 'user' && (
                        <div className="mt-0.5 flex h-8 w-8 shrink-0 items-center justify-center rounded-xl bg-gradient-to-br from-indigo-cosmic to-teal-muted text-white shadow-sm">
                          <Bot className="h-4 w-4" />
                        </div>
                      )}
                      <div
                        className={`max-w-[88%] rounded-2xl px-4 py-3 text-sm ${
                          m.role === 'user'
                            ? 'bg-gradient-to-br from-indigo-cosmic to-indigo-electric text-white shadow-soft'
                            : 'border border-line bg-surface-muted/40 text-ink'
                        }`}
                      >
                        {m.role === 'user' ? (
                          <p className="leading-relaxed">{m.content}</p>
                        ) : (
                          <div className="space-y-3">
                            <div className="editorial-prose text-sm">
                              <ReactMarkdown remarkPlugins={[remarkGfm]} rehypePlugins={[rehypeSanitize]}>
                                {m.content}
                              </ReactMarkdown>
                            </div>

                            {m.visualization_json &&
                              Array.isArray((m.visualization_json as { data?: unknown[] }).data) && (
                                <div className="rounded-xl border border-line bg-surface p-2">
                                  <OrionPlotlyChart
                                    figure={m.visualization_json as Record<string, unknown>}
                                    height={300}
                                  />
                                </div>
                              )}

                            {tableRows.length > 0 && (
                              <div className="rounded-xl border border-line bg-surface/80">
                                <button
                                  type="button"
                                  onClick={() =>
                                    setExpandedTables((prev) => ({ ...prev, [m.id]: !prev[m.id] }))
                                  }
                                  className="flex w-full items-center justify-between px-3 py-2 text-xs font-medium text-ink-secondary hover:text-ink"
                                >
                                  <span className="inline-flex items-center gap-1.5">
                                    <Table2 className="h-3.5 w-3.5 text-teal-muted" />
                                    Computed Data Table ({tableRows.length} rows)
                                  </span>
                                  <ChevronDown
                                    className={`h-3.5 w-3.5 transition-transform ${tableOpen ? 'rotate-180' : ''}`}
                                  />
                                </button>
                                {tableOpen && (
                                  <div className="overflow-x-auto border-t border-line">
                                    <table className="w-full text-left text-[11px]">
                                      <thead className="bg-surface-muted/60">
                                        <tr>
                                          {Object.keys(tableRows[0]).slice(0, 6).map((col) => (
                                            <th key={col} className="px-2.5 py-1.5 font-mono font-medium">
                                              {col}
                                            </th>
                                          ))}
                                        </tr>
                                      </thead>
                                      <tbody className="divide-y divide-line">
                                        {tableRows.slice(0, 10).map((row, rIdx) => (
                                          <tr key={rIdx}>
                                            {Object.keys(tableRows[0]).slice(0, 6).map((col) => (
                                              <td key={col} className="whitespace-nowrap px-2.5 py-1.5 font-mono text-ink-secondary">
                                                {safeCellDisplay(row[col])}
                                              </td>
                                            ))}
                                          </tr>
                                        ))}
                                      </tbody>
                                    </table>
                                  </div>
                                )}
                              </div>
                            )}

                            <div className="flex flex-wrap items-center justify-between gap-2 pt-1 text-[10px]">
                              <div className="flex flex-wrap items-center gap-1.5">
                                {m.intent && <Badge variant="indigo">{m.intent}</Badge>}
                                {m.model_name && (
                                  <Badge variant={m.used_fallback ? 'amber' : 'teal'}>
                                    {m.used_fallback ? `Fallback • ${m.model_name}` : `Groq • ${m.model_name}`}
                                  </Badge>
                                )}
                              </div>
                              <div className="flex items-center gap-1.5">
                                <ReadAloudButton
                                  variant="compact"
                                  title={`Copilot response (${m.intent || 'analysis'})`}
                                  text={m.content}
                                  datasetId={activeDatasetId}
                                  datasetName={activeDataset?.name}
                                  sourceKey={`copilot-msg-${m.id}`}
                                />
                                <button
                                  type="button"
                                  onClick={() => handleCopy(m.id, m.content)}
                                  className="inline-flex items-center gap-1 rounded-lg px-2 py-1 text-xs text-ink-muted hover:bg-surface hover:text-ink"
                                >
                                  {copiedId === m.id ? (
                                    <Check className="h-3 w-3 text-emerald-orion" />
                                  ) : (
                                    <Copy className="h-3 w-3" />
                                  )}
                                  {copiedId === m.id ? 'Copied' : 'Copy'}
                                </button>
                                <button
                                  type="button"
                                  onClick={() => handleRetryLast(idx)}
                                  disabled={isStreaming}
                                  className="inline-flex items-center gap-1 rounded-lg px-2 py-1 text-xs text-ink-muted hover:bg-surface hover:text-ink disabled:opacity-40"
                                >
                                  <RotateCcw className="h-3 w-3" />
                                  Retry
                                </button>
                              </div>
                            </div>
                          </div>
                        )}
                      </div>
                    </motion.div>
                  );
                })}
              </AnimatePresence>
            )}

            {isStreaming && (
              <motion.div
                initial={{ opacity: 0 }}
                animate={{ opacity: 1 }}
                className="flex items-center gap-3 text-xs text-ink-muted"
              >
                <Loader2 className="h-4 w-4 animate-spin text-indigo-cosmic" />
                Planning query, executing Pandas computation, and drafting explanation…
              </motion.div>
            )}
            <div ref={endRef} />
          </div>

          {/* Composer */}
          <form
            onSubmit={(e) => {
              e.preventDefault();
              handleSend();
            }}
            className="border-t border-line bg-surface/80 p-3 sm:p-4"
          >
            <div className="flex items-end gap-2">
              <textarea
                rows={1}
                value={question}
                onChange={(e) => setQuestion(e.target.value)}
                onKeyDown={(e) => {
                  if (e.key === 'Enter' && !e.shiftKey) {
                    e.preventDefault();
                    handleSend();
                  }
                }}
                placeholder="Ask about trends, correlations, top segments, anomalies, or forecasts…"
                className="orion-input min-h-[44px] max-h-28 resize-none py-2.5 text-sm"
              />
              {isStreaming ? (
                <button
                  type="button"
                  onClick={handleStop}
                  aria-label="Stop request"
                  className="inline-flex h-11 w-11 shrink-0 items-center justify-center rounded-xl bg-rose-600 text-white hover:bg-rose-700"
                >
                  <Square className="h-4 w-4 fill-current" />
                </button>
              ) : (
                <button
                  type="submit"
                  disabled={!question.trim()}
                  aria-label="Send question"
                  className="orion-btn-primary h-11 w-11 shrink-0 p-0"
                >
                  <Send className="h-4 w-4" />
                </button>
              )}
            </div>
          </form>
        </section>
      </div>
    </PageTransition>
  );
};
