// Google Gemini (AI Studio) — umumiy yordamchi. Kalit faqat serverda: GEMINI_API_KEY (Supabase → Edge Functions → Secrets).
// Provayder: AI_PROVIDER=gemini|anthropic. Berilmasa: GEMINI_API_KEY bo'lsa Gemini, bo'lmasa eski yo'l (Anthropic/OpenAI).
// O'quvchi funksiyalari (ai-writing-check, ai-evaluate) faqat STUDENT_AI_PROVIDER=gemini bo'lsa Gemini'ga o'tadi:
// Gemini API shartlari 18 yoshgacha foydalanuvchilar uchun xizmatlarni cheklaydi — qarorni egasi qiladi.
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

export function studentAiProvider(): Provider {
  const p = (Deno.env.get("STUDENT_AI_PROVIDER") ?? "").trim().toLowerCase();
  return p === "gemini" || p === "google" ? "gemini" : "anthropic";
}

// Kalit yo'q bo'lsa xabar (bor bo'lsa null). Eski yo'l aniq tanlangan bo'lsa — eski kalit nomi, aks holda GEMINI_API_KEY
export function missingKeyMsg(provider: Provider, oldKey: string | undefined, oldName: string, oldChosen = !!(Deno.env.get("AI_PROVIDER") ?? "").trim()): string | null {
  if (provider === "gemini") return Deno.env.get("GEMINI_API_KEY") ? null : NO_KEY_MSG;
  if (oldKey) return null;
  return oldChosen ? `${oldName} server sirlarida sozlanmagan.` : NO_KEY_MSG;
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
      // Gemini 3+: Google temperature'ni standart (1.0) qoldirishni tavsiya qiladi — past qiymat takrorlanib qolishga olib kelishi mumkin
      if (o.temperature != null && !/^gemini-([3-9]|\d{2})/.test(model)) gen.temperature = o.temperature;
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

// O'zbekcha qo'shimchalar: Nodiraning, Karimovaga, Akmaljonga, o'quvchilarning …
const HON = ["", "xon", "jon", "opa", "aka"], PL = ["", "lar"], POS = ["", "i", "si", "im", "ing", "imiz", "ingiz"];
const CASE = ["", "ning", "ni", "ga", "ka", "qa", "da", "dan", "dagi", "niki", "cha", "dek", "day", "mi", "chi", "ku", "dir", "ham"];
const SUFFIXES = [...new Set(HON.flatMap((h) => PL.flatMap((l) => POS.flatMap((p) => CASE.map((c) => h + l + p + c)))))]
  .filter(Boolean).sort((a, b) => b.length - a.length);
// Ism bo'lishi mumkin bo'lgan oddiy so'zlar: alohida kelganda kodlanmaydi (to'liq ism baribir kodlanadi)
const STOP = new Set(["umid", "bahor", "nur", "gul", "lola", "shirin", "baxt", "oydin", "erkin", "sabr", "ozod", "olim", "tolib", "shodlik", "quvonch", "iqbol", "zafar", "ilhom", "orzu", "sevgi", "hayot", "dildora", "bek", "ali", "oy", "kun", "yulduz", "tong", "nodir", "omad", "barno", "lochin", "sardor", "jahon", "dunyo", "olmos", "zumrad", "marjon", "durdona", "gulbahor", "dilshod", "shahzoda", "ustoz", "opa", "aka", "xon", "jon"]);
const norm = (s: string) => String(s ?? "").toLowerCase().replace(/[‘’ʻʼ`´]/g, "'").replace(/\s+/g, " ").trim();
const WORD = /[\p{L}\p{N}'‘’ʻʼ`´]+/gu;

// Ismlarni kod bilan almashtirish ([X1] — xodim/ustoz, [O1] — o'quvchi/lid) va javobda qaytarish.
// Matnda: to'liq ism (qo'shimchasi bilan) → kod; yolg'iz ism yoki familiya — bitta odamga tegishli bo'lsa kod,
// bir nechta odamda bo'lsa [ism] (kimligi yuborilmaydi).
export class Pseudonyms {
  private kind = new Map<string, "X" | "O">(); // normallangan to'liq ism → tur
  private orig = new Map<string, string>(); // normallangan → asl yozilishi
  private code = new Map<string, string>(); // normallangan → kod
  private name = new Map<string, string>(); // kod → asl ism
  private alias: Map<string, string | null> | null = null; // ism qismi → to'liq ism (null — noaniq)
  private maxWords = 1;
  private n = { X: 0, O: 0 };
  // Faqat ro'yxatga olish (kod matnda uchrasagina beriladi)
  known(full: unknown, kind: "X" | "O"): void {
    const k = norm(String(full ?? ""));
    if (k.replace(/[^\p{L}]/gu, "").length < 3) return;
    if (this.kind.get(k) === "X") return; // xodim ustun
    if (!this.kind.has(k)) this.orig.set(k, String(full).trim());
    this.kind.set(k, kind); this.alias = null;
    this.maxWords = Math.max(this.maxWords, k.split(" ").length);
  }
  private codeOf(k: string): string {
    let c = this.code.get(k);
    if (!c) { const t = this.kind.get(k) ?? "O"; c = `[${t}${++this.n[t]}]`; this.code.set(k, c); this.name.set(c, this.orig.get(k) ?? k); }
    return c;
  }
  // Ma'lumotdagi ism maydoni: butunlay kodga
  add(full: unknown, kind: "X" | "O"): string {
    const s = String(full ?? "").trim();
    if (!s || s === "—" || s === "?") return s;
    const k = norm(s);
    if (!this.kind.has(k)) { this.known(s, kind); if (!this.kind.has(k)) { this.kind.set(k, kind); this.orig.set(k, s); this.alias = null; } }
    return this.codeOf(k);
  }
  private aliases(): Map<string, string | null> {
    if (this.alias) return this.alias;
    const by = new Map<string, { X: Set<string>; O: Set<string> }>();
    this.kind.forEach((t, full) => full.split(" ").forEach((w) => {
      if (w.replace(/[^\p{L}]/gu, "").length < 3 || STOP.has(w)) return;
      const e = by.get(w) ?? { X: new Set(), O: new Set() }; e[t].add(full); by.set(w, e);
    }));
    const a = new Map<string, string | null>();
    by.forEach((e, w) => a.set(w, e.X.size === 1 ? [...e.X][0] : e.X.size > 1 ? null : e.O.size === 1 ? [...e.O][0] : null));
    return (this.alias = a);
  }
  // so'z (qo'shimchasi bilan) → [asosiy qism uzunligi, kalit]
  private split(w: string, test: (k: string) => boolean): [number, string] | null {
    if (test(w)) return [w.length, w];
    for (const suf of SUFFIXES) {
      if (w.length - suf.length >= 3 && w.endsWith(suf)) { const b = w.slice(0, -suf.length).replace(/'$/, ""); if (test(b)) return [b.length, b]; }
    }
    return null;
  }
  mask(text: unknown): string {
    const t = scrubPhones(String(text ?? ""));
    if (!this.kind.size) return t;
    const words = [...t.matchAll(WORD)].map((m) => ({ s: m.index!, e: m.index! + m[0].length, w: m[0] }));
    const al = this.aliases();
    let out = "", pos = 0;
    for (let i = 0; i < words.length; i++) {
      let hit: { end: number; rep: string; next: number } | null = null;
      for (let n = Math.min(this.maxWords, words.length - i); n >= 1 && !hit; n--) {
        const ws = words.slice(i, i + n);
        if (ws.some((x, j) => j > 0 && !/^\s+$/.test(t.slice(ws[j - 1].e, x.s)))) continue;
        const head = ws.slice(0, -1).map((x) => norm(x.w)).join(" "), last = norm(ws[n - 1].w);
        const r = this.split(last, (b) => this.kind.has(head ? `${head} ${b}` : b));
        if (r) hit = { end: ws[n - 1].s + r[0], rep: this.codeOf(head ? `${head} ${r[1]}` : r[1]), next: i + n - 1 };
        else if (n === 1) {
          const a = this.split(last, (b) => al.has(b));
          if (a) hit = { end: ws[0].s + a[0], rep: al.get(a[1]) ? this.codeOf(al.get(a[1])!) : "[ism]", next: i };
        }
      }
      if (hit) { out += t.slice(pos, words[i].s) + hit.rep; pos = hit.end; i = hit.next; }
    }
    return out + t.slice(pos);
  }
  unmask(text: unknown): string {
    return String(text ?? "").replace(/\[?\b([XO])(\d{1,5})\b\]?/g, (m, k, d) => this.name.get(`[${k}${d}]`) ?? m);
  }
}
