import { Bot, Sparkles } from "lucide-react";

export default function AIAssistant() {

  return (

    <div className="space-y-6">

      <div>
        <h1 className="text-2xl font-bold">
          AI assistant
        </h1>

        <p className="mt-1 text-sm text-slate-500">
          Your intelligent inventory assistant.
        </p>
      </div>

      <div className="mx-auto max-w-2xl rounded-2xl border bg-white p-8 text-center">

        <div className="mx-auto flex h-16 w-16 items-center justify-center rounded-2xl bg-blue-100 text-blue-700">
          <Bot size={32} />
        </div>

        <h2 className="mt-5 text-xl font-semibold">
          Meet your inventory assistant
        </h2>

        <p className="mt-3 text-sm leading-7 text-slate-500">
          Ask questions about stock levels, purchase
          orders, supplier performance and warehouse
          operations.
        </p>

        <div className="mt-6 flex items-center justify-center gap-2 text-sm text-blue-600">
          <Sparkles size={17} />
          AI capabilities coming in the next development phase.
        </div>

      </div>

    </div>

  );
}
