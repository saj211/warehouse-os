import { useState } from "react";
import { useMutation } from "@tanstack/react-query";
import { Send } from "lucide-react";
import { api } from "../api/client";
import { useOrganization } from "../hooks/useOrganization";

interface Message {
  from: "you" | "assistant";
  text: string;
  source?: string;
}

const examples = [
  "What should I restock first?",
  "Which purchase orders are still open?",
  "Summarize stock by warehouse",
];

export default function AIAssistant() {
  const { organizationId } = useOrganization();
  const [messages, setMessages] = useState<Message[]>([]);
  const [question, setQuestion] = useState("");

  const ask = useMutation({
    mutationFn: async (text: string) =>
      (await api.post<{ answer: string; source: string }>(
        `/organizations/${organizationId}/assistant/chat`,
        { question: text }
      )).data,
    onSuccess: (data) =>
      setMessages((m) => [...m, { from: "assistant", text: data.answer, source: data.source }]),
  });

  function send(text: string) {
    if (!text.trim() || ask.isPending) return;
    setMessages((m) => [...m, { from: "you", text }]);
    setQuestion("");
    ask.mutate(text);
  }

  return (
    <div className="mx-auto flex max-w-3xl flex-col gap-4">
      <div>
        <h1 className="text-2xl font-semibold">Assistant</h1>
        <p className="mt-1 text-sm text-slate-500">
          Ask about your stock. It reads your data and cannot change it.
        </p>
      </div>

      {messages.length === 0 && (
        <div className="flex flex-wrap gap-2">
          {examples.map((e) => (
            <button key={e} onClick={() => send(e)}
              className="rounded-md border border-slate-300 bg-white px-3 py-2 text-sm">
              {e}
            </button>
          ))}
        </div>
      )}

      <div className="space-y-3" aria-live="polite">
        {messages.map((m, i) => (
          <div key={i} dir="auto"
            className={`w-fit max-w-[85%] whitespace-pre-wrap rounded-lg p-4 text-sm ${
              m.from === "you" ? "ml-auto bg-ink text-white" : "border border-slate-200 bg-white"
            }`}>
            {m.text}
            {m.source === "rules" && (
              <p className="mt-2 text-xs text-slate-500">
                Rule-based answer. Set LLM_BASE_URL and LLM_MODEL to use an AI model.
              </p>
            )}
          </div>
        ))}
        {ask.isPending && <p className="text-sm text-slate-500">Reading your stock…</p>}
        {ask.isError && <p role="alert" className="text-sm text-red-700">{ask.error.message}</p>}
      </div>

      <form className="sticky bottom-4 flex gap-2"
        onSubmit={(e) => { e.preventDefault(); send(question); }}>
        <input dir="auto" value={question} maxLength={1000}
          onChange={(e) => setQuestion(e.target.value)}
          placeholder="Ask about your inventory" aria-label="Your question"
          className="flex-1 rounded-md border border-slate-300 bg-white p-3" />
        <button aria-label="Send" disabled={ask.isPending}
          className="rounded-md bg-blue-600 px-4 text-white">
          <Send size={18} />
        </button>
      </form>
    </div>
  );
}
