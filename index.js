const corsHeaders = {
  "Access-Control-Allow-Origin": "*",
  "Access-Control-Allow-Methods": "POST, OPTIONS",
  "Access-Control-Allow-Headers": "Content-Type",
  "Content-Type": "application/json; charset=utf-8"
};

function json(data, status = 200) {
  return new Response(JSON.stringify(data), { status, headers: corsHeaders });
}

export default {
  async fetch(request, env) {
    const url = new URL(request.url);
    if (request.method === "OPTIONS") return new Response(null, { status: 204, headers: corsHeaders });
    if (url.pathname === "/") return new Response("ZERO BOOK ENGINE AI Worker is running.", { headers: { "Content-Type": "text/plain; charset=utf-8" } });
    if (url.pathname !== "/api/generate") return json({ error: "Not found" }, 404);
    if (request.method !== "POST") return json({ error: "Use POST" }, 405);
    if (!env.AI) return json({ error: "Workers AI binding named AI is missing. Add the AI binding in Cloudflare settings." }, 500);

    try {
      const body = await request.json();
      const topic = String(body.topic || "").trim().slice(0, 500);
      const title = String(body.title || "").trim().slice(0, 300);
      const language = ["ps", "fa", "en"].includes(body.language) ? body.language : "ps";
      const audience = String(body.audience || "general readers").slice(0, 500);
      const notes = String(body.notes || "").slice(0, 3000);
      if (!topic || !title) return json({ error: "topic and title are required" }, 400);

      const languageName = language === "ps" ? "Pashto" : language === "fa" ? "Dari Persian" : "English";
      const prompt = `You are a careful scholarly book research assistant. Write in ${languageName} only.
Book topic: ${topic}
Intended audience: ${audience}
Chapter title: ${title}
Additional instructions: ${notes || "None"}
Write a substantial, well-structured draft for this one chapter. Use clear headings and coherent paragraphs. Explain concepts, causes, evidence, counterarguments, practical implications, and limitations where relevant. Do not invent quotations, statistics, studies, page numbers, DOIs, or bibliographic references. If precise evidence or a source is not known, explicitly mark it as [source required] rather than fabricating it. Distinguish established facts from interpretation. Do not claim the chapter is fully verified. Aim for a useful long-form chapter draft, but do not pad with repetition.`;

      const result = await env.AI.run("@cf/meta/llama-3.1-8b-instruct", {
        messages: [
          { role: "system", content: "You produce careful, non-fabricated educational book drafts. Follow the requested language." },
          { role: "user", content: prompt }
        ],
        max_tokens: 3800,
        temperature: 0.45
      });
      const text = result?.response || result?.output_text || "";
      if (!text) return json({ error: "The AI model returned an empty response. Try again." }, 502);
      return json({ text });
    } catch (error) {
      return json({ error: "AI generation failed: " + (error?.message || "unknown error") }, 500);
    }
  }
};
