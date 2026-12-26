import React, { useEffect, useRef, useState } from 'react';
import { Link } from 'react-router-dom';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import rehypeSanitize from 'rehype-sanitize';
import {
  Loader2,
  MessageSquarePlus,
  Search,
  Send,
  Sparkles,
  Square,
  Trash2,
} from 'lucide-react';
import { toast } from 'sonner';
import { PageTransition } from '@/components/animations/MotionPrimitives';
import { Badge, EmptyState, PageHeader } from '@/components/ui/Primitives';
import { OrionPlotlyChart } from '@/components/charts/OrionPlotlyChart';
import { useActiveDataset } from '@/hooks/useDatasets';
import { assistantService } from '@/services/intelligenceService';
import { extractApiError } from '@/services/apiClient';
import type { ConversationMessage } from '@/types/api';
import { formatRelativeTime } from '@/utils/format';
import copilotOrb from '@/assets/images/copilot-orb.jpg';

const SUGGESTED_PROMPTS = [
  'Explain this dataset in simple language.',
  'Which category has the highest total value?',
  'What are the most significant trends over time?',
  'Which variables are strongly correlated?',
  'Identify unusual observations or anomalies.',
  'Compare performance across top groups.',
];

export const OrionCopilot: React.FC = () => {
  const queryClient = useQueryClient();
  const { activeDatasetId, activeVersionId, activeDataset } = useActiveDataset();

  const [conversationId, setConversationId] = useState<number | null>(null);
  const [messages, setMessages] = useState<ConversationMessage[]>([]);
  const [question, setQuestion] = useState('');
  const [convSearch, setConvSearch] = useState('');
  const [isStreaming, setIsStreaming] = useState(false);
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
          imageSrc={copilotOrb}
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
          <div className="relative">
            <img
              src={copilotOrb}
              alt="ORION Copilot orb avatar"
              className={`h-11 w-11 rounded-2xl border border-indigo-200/70 object-cover shadow-soft ${
                isStreaming ? 'animate-pulse ring-2 ring-indigo-electric/50' : ''
              }`}
            />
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
                    className="opacity-0 group-hover:opacity-100 rounded p-1 text-ink-muted hover:text-rose-600"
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
          <div className="flex-1 overflow-y-auto p-4 sm:p-6 space-y-5">
            {messages.length === 0 ? (
              <div className="flex h-full flex-col items-center justify-center text-center py-6">
                <img
                  src={copilotOrb}
                  alt=""
                  className="h-24 w-24 rounded-3xl object-cover shadow-orb animate-float-slow"
                />
                <h2 className="mt-5 font-display text-xl font-bold text-ink">
                  What would you like to discover?
                </h2>
                <p className="mt-1.5 max-w-md text-xs text-ink-secondary">
                  Ask questions in plain language. Every answer is backed by validated Python computations and optional interactive visualizations.
                </p>
                <div className="mt-6 grid max-w-2xl grid-cols-1 gap-2 sm:grid-cols-2">
                  {SUGGESTED_PROMPTS.map((p) => (
                    <button
                      key={p}
                      type="button"
                      onClick={() => handleSend(p)}
                      className="rounded-xl border border-line bg-surface-muted/40 px-3.5 py-2.5 text-left text-xs text-ink-secondary transition hover:border-indigo-electric/45 hover:bg-indigo-50/50 hover:text-ink dark:hover:bg-indigo-950/30"
                    >
                      <Sparkles className="mr-1.5 inline h-3 w-3 text-indigo-cosmic dark:text-indigo-400" />
                      {p}
                    </button>
                  ))}
                </div>
              </div>
            ) : (
              messages.map((m) => (
                <div
                  key={m.id}
                  className={`flex gap-3 ${m.role === 'user' ? 'justify-end' : 'justify-start'}`}
                >
                  {m.role !== 'user' && (
                    <img
                      src={copilotOrb}
                      alt="ORION"
                      className="mt-0.5 h-8 w-8 shrink-0 rounded-xl object-cover border border-indigo-200/60"
                    />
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
                        <div className="flex flex-wrap items-center gap-2 pt-1 text-[10px]">
                          {m.intent && <Badge variant="indigo">{m.intent}</Badge>}
                          {m.model_name && (
                            <Badge variant={m.used_fallback ? 'amber' : 'emerald'}>
                              {m.used_fallback ? `Fallback • ${m.model_name}` : `Groq • ${m.model_name}`}
                            </Badge>
                          )}
                        </div>
                      </div>
                    )}
                  </div>
                </div>
              ))
            )}

            {isStreaming && (
              <div className="flex items-center gap-3 text-xs text-ink-muted">
                <Loader2 className="h-4 w-4 animate-spin text-indigo-cosmic" />
                Planning query, executing Pandas computation, and drafting explanation…
              </div>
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
