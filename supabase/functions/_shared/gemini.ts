// Google Gemini (AI Studio) — umumiy yordamchi. Kalit faqat serverda: GEMINI_API_KEY (Supabase → Edge Functions → Secrets).
// Provayder: AI_PROVIDER=gemini|anthropic. Berilmasa: GEMINI_API_KEY bo'lsa Gemini, bo'lmasa eski yo'l (Anthropic/OpenAI).
// Model: <FUNKSIYA>_GEMINI_MODEL → GEMINI_MODEL → gemini-3.5-flash-lite → gemini-2.5-flash-lite
// (model topilmasa, limiti tugasa yoki band bo'lsa keyingisi sinaladi; bepul limit har model uchun alohida).

export type Provider = "gemini" | "anthropic";
export const NO_KEY_MSG = "AI kaliti sozlanmagan: Supabase → Edge Functions → Secrets bo‘limiga GEMINI_API_KEY qo‘shing.";
export const DEFAULT_MODELS = ["gemini-3.5-flash-lite", "gemini-2.5-flash-lite"];

export function aiProvider(): Provider {
  const p = (Deno.env.get("AI_PROVIDER") ?? "").trim().toLowerCase();
  if (p === "anthropic" || p === "claude" || p === "openai") return "anthropic";
  if (p === "gemini" || p === "google") return "gemini";
  return Deno.env.get("GEMINI_API_KEY") ? "gemini" : "anthropic";
}

export function geminiModels(...preferred: Array<string | undefined | null>): string[] {
  const all = [...preferred, Deno.env.get("GEMINI_MODEL"), ...DEFAULT_MODELS].map((m) => String(m ?? "").trim()).filter(Boolean);
  return [...new Set(all)];
}

export type GeminiKind = "rate" | "daily" | "conn" | "auth" | "bad" | "server";
export class GeminiError extends Error {
  constructor(public kind: GeminiKind, public status: number, message: string) { super(message); }
}

export type GeminiResult = { text: string; model: string; finish: string; blocked: string; tin: number | null; tout: number | null };

// JSON sxemasini Gemini uchun ixchamlashtirish ("additionalProperties" ba'zi modellarda rad etiladi — kerak emas)
function slim(s: unknown): unknown {
  if (Array.isArray(s)) return s.map(slim);
  if (!s || typeof s !== "object") return s;
  const o: Record<string, unknown> = {};
  for (const [k, v] of Object.entries(s as Record<string, unknown>)) if (k !== "additionalProperties") o[k] = slim(v);
  return o;
}

export async function geminiGenerate(o: {
  key: string; system: string; user?: string; contents?: unknown[]; schema?: unknown;
  maxTokens: number; temperature?: number; models: string[]; budgetMs?: number;
}): Promise<GeminiResult> {
  const base = (Deno.env.get("GEMINI_BASE_URL") || "https://generativelanguage.googleapis.com").replace(/\/+$/, "");
  const contents = o.contents ?? [{ role: "user", parts: [{ text: o.user ?? "" }] }];
  const deadline = Date.now() + (o.budgetMs ?? 120_000);
  let last: GeminiError | null = null;
  for (const model of o.models) {
    let schema = o.schema ? slim(o.schema) : undefined;
    for (let attempt = 0; attempt < 2; attempt++) {
      const left = deadline - Date.now();
      if (left < 5_000) throw last ?? new GeminiError("conn", 504, "vaqt tugadi");
      const system = schema || !o.schema ? o.system : `${o.system}\nReturn ONLY valid JSON matching this JSON schema: ${JSON.stringify(slim(o.schema))}`;
      const gen: Record<string, unknown> = { responseMimeType: "application/json", maxOutputTokens: o.maxTokens };
      if (o.temperature != null) gen.temperature = o.temperature;
      if (schema) gen.responseJsonSchema = schema;
      let res: Response;
      try {
        res = await fetch(`${base}/v1beta/models/${encodeURIComponent(model)}:generateContent`, {
          method: "POST",
          headers: { "x-goog-api-key": o.key, "content-type": "application/json" },
          body: JSON.stringify({ systemInstruction: { parts: [{ text: system }] }, contents, generationConfig: gen }),
          signal: AbortSignal.timeout(left),
        });
      } catch (e) {
        throw new GeminiError("conn", 502, `gemini ${model}: ${(e as Error).message}`);
      }
      if (res.ok) {
        const data = await res.json().catch(() => ({}));
        const c = data?.candidates?.[0];
        const parts: any[] = c?.content?.parts ?? [];
        const u = data?.usageMetadata ?? {};
        const tout = u.candidatesTokenCount == null && u.thoughtsTokenCount == null ? null : (u.candidatesTokenCount ?? 0) + (u.thoughtsTokenCount ?? 0);
        return {
          text: parts.filter((p) => !p?.thought).map((p) => p?.text ?? "").join(""),
          model: String(data?.modelVersion || model), finish: String(c?.finishReason ?? ""),
          blocked: String(data?.promptFeedback?.blockReason ?? ""), tin: u.promptTokenCount ?? null, tout,
        };
      }
      const raw = await res.text().catch(() => "");
      const msg = `gemini ${model} ${res.status}: ${raw.slice(0, 600)}`;
      console.error(msg);
      if (res.status === 400 && /API_KEY_INVALID|API key not valid|API key expired/i.test(raw)) throw new GeminiError("auth", 502, msg);
      if (res.status === 401 || res.status === 403) throw new GeminiError("auth", 502, msg);
      if (res.status === 400 && schema) { schema = undefined; continue; } // sxemasiz qayta urinish
      if (res.status === 404 || (res.status === 400 && /model/i.test(raw) && /not (found|supported)|unsupported/i.test(raw))) { last = new GeminiError("bad", 502, msg); break; }
      if (res.status === 429) { last = new GeminiError(/PerDay|per day/i.test(raw) ? "daily" : "rate", 429, msg); break; }
      if (res.status >= 500) { last = new GeminiError(res.status === 503 ? "rate" : "server", res.status, msg); break; }
      throw new GeminiError("bad", 502, msg);
    }
  }
  throw last ?? new GeminiError("bad", 502, "gemini: model yo'q");
}

// Gemini javobini Anthropic xabari ko'rinishiga keltiradi — funksiyalardagi qolgan kod o'zgarmaydi
export function asClaudeMessage(g: GeminiResult) {
  const bad = /SAFETY|PROHIBITED|BLOCKLIST|SPII|RECITATION|IMAGE_SAFETY/i;
  const stop = g.blocked || bad.test(g.finish) ? "refusal" : g.finish === "MAX_TOKENS" ? "max_tokens" : "end_turn";
  return { model: g.model, content: [{ type: "text", text: g.text }], stop_reason: stop, usage: { input_tokens: g.tin, output_tokens: g.tout } };
}

export function geminiFailure(e: unknown, generic = "AI vaqtincha ishlamadi."): { error: string; status: number } {
  if (e instanceof GeminiError) {
    if (e.kind === "daily") return { error: "Bepul Gemini AI kunlik limiti tugadi. Ertaga yana urinib ko‘ring.", status: 429 };
    if (e.kind === "rate") return { error: "AI xizmati hozir band. Bir daqiqadan keyin urinib ko‘ring.", status: 503 };
    if (e.kind === "conn") return { error: "AI xizmatiga ulanib bo‘lmadi.", status: 502 };
    if (e.kind === "auth") return { error: "Gemini kaliti (GEMINI_API_KEY) noto‘g‘ri yoki ruxsat yo‘q. Direktorga ayting.", status: 502 };
  }
  console.error("gemini", e instanceof Error ? e.message : e);
  return { error: generic, status: 502 };
}

// Shaxsiy ma'lumot: telefon raqamlarini matndan olib tashlash (sanalarga tegmaydi)
const PHONE = /(?:\+?998[\s-]?)?\(?\d{2}\)?[\s-]?\d{3}[\s-]?\d{2}[\s-]?\d{2}(?!\d)/g;
export const scrubPhones = (s: string) => String(s ?? "").replace(PHONE, "[tel]");

// Ismlarni kod bilan almashtirish ([X1] — xodim, [O1] — o'quvchi) va javobda qaytarish
export class Pseudonyms {
  private code = new Map<string, string>(); // ism → kod
  private name = new Map<string, string>(); // kod → ism
  private n = { X: 0, O: 0 };
  private rx: Array<[RegExp, string]> | null = null;
  add(full: unknown, kind: "X" | "O"): string {
    const s = String(full ?? "").trim();
    if (!s || s === "—" || s === "?") return s;
    let c = this.code.get(s);
    if (!c) { c = `[${kind}${++this.n[kind]}]`; this.code.set(s, c); this.name.set(c, s); this.rx = null; }
    return c;
  }
  private rules(): Array<[RegExp, string]> {
    if (this.rx) return this.rx;
    const esc = (s: string) => s.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
    const pairs: Array<[string, string]> = [...this.code.entries()];
    const parts = new Map<string, string | null>();
    pairs.forEach(([full, c]) => full.split(/\s+/).filter((w) => w.length >= 3).forEach((w) => {
      const k = w.toLowerCase(); parts.set(k, parts.has(k) && parts.get(k) !== c ? null : c);
    }));
    const all: Array<[string, string]> = [...pairs];
    parts.forEach((c, w) => { if (c) all.push([w, c]); });
    this.rx = all.sort((a, b) => b[0].length - a[0].length)
      .map(([w, c]) => [new RegExp(`(?<![\\p{L}\\p{N}])${esc(w)}(?![\\p{L}\\p{N}])`, "giu"), c] as [RegExp, string]);
    return this.rx;
  }
  // Erkin matnda: telefonlar, to'liq ism, so'ng (yagona bo'lsa) ism yoki familiyaning o'zi
  mask(text: unknown): string {
    let t = scrubPhones(String(text ?? ""));
    for (const [re, c] of this.rules()) t = t.replace(re, c);
    return t;
  }
  unmask(text: unknown): string {
    return String(text ?? "").replace(/\[?\b([XO])(\d{1,4})\b\]?/g, (m, k, d) => this.name.get(`[${k}${d}]`) ?? m);
  }
}
