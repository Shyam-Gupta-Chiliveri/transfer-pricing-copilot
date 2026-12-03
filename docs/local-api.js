/* Browser stand-in for the transfer-pricing desk's Python API. */
const TP = window.TP_DATA

function tokens(text, stop) {
  const found = String(text).toLowerCase().match(/[\p{L}\p{N}_]{2,}/gu) || []
  const words = stop ? found.filter((word) => !stop.has(word)) : found
  const grams = words.slice()
  for (let i = 0; i < words.length - 1; i += 1) grams.push(`${words[i]} ${words[i + 1]}`)
  return grams
}

function vector(text, model) {
  const stop = model.stop ? new Set(model.stop) : null
  const counts = new Map()
  for (const term of tokens(text, stop)) {
    if (model.vocab[term] !== undefined) counts.set(term, (counts.get(term) || 0) + 1)
  }
  const values = new Float64Array(model.idf.length)
  for (const [term, count] of counts) {
    const index = model.vocab[term]
    values[index] = count * model.idf[index]
  }
  let norm = 0
  for (const value of values) norm += value * value
  norm = Math.sqrt(norm) || 1
  for (let i = 0; i < values.length; i += 1) values[i] /= norm
  return values
}

function dotSparse(query, pairs) {
  let score = 0
  for (const [index, value] of pairs) score += query[index] * value
  return score
}

const INTENT = [
  [["tnmm", "cost plus"], "oecd-tnmm-vs-costplus", 1.8],
  [["profit split", "one-sided"], "oecd-2.119", 1.2],
  [["profit split", "routine"], "oecd-2.119", 1.2],
  [["interquartile", "outside"], "astg-1-3a", 0.8],
  [["transfer package", "only"], "astg-1-3b", 0.9],
  [["transferpaket"], "astg-1-3b", 0.6],
]

function search(query, k = 4, extra = []) {
  const question = String(query || "")
  if (!question.trim()) return []
  const qv = vector(question, TP.search)
  const lower = question.toLowerCase()
  const hits = TP.search.chunks.map((chunk, index) => {
    let score = dotSparse(qv, TP.search.matrix[index])
    const paragraph = String(chunk.paragraph || "").toLowerCase()
    if (paragraph && lower.includes(paragraph)) score += 1.25
    for (const keyword of chunk.keywords || []) {
      if (String(keyword).toLowerCase() && lower.includes(String(keyword).toLowerCase())) score += 0.55
    }
    if (chunk.source_id === "astg" && lower.includes("astg")) score += 0.2
    if (chunk.source_id === "oecd" && lower.includes("oecd")) score += 0.12
    if (chunk.source_id === "ao" && (lower.includes("transaktionsmatrix") || lower.includes("§ 90") || lower.includes("ao"))) score += 0.25
    if (chunk.source_id === "vwg" && lower.includes("verwaltungsgrund")) score += 0.35
    for (const [needles, noteId, boost] of INTENT) {
      if (chunk.id === noteId && needles.every((needle) => lower.includes(needle))) score += boost
    }
    return { ...chunk, score }
  })
  for (const chunk of extra) {
    const hay = `${chunk.title} ${chunk.paragraph} ${chunk.text_en} ${chunk.text_de}`.toLowerCase()
    let score = 0
    for (const word of new Set(tokens(question, null))) if (hay.includes(word)) score += 0.4
    if (score > 0) hits.push({ ...chunk, score })
  }
  return hits.filter((hit) => hit.score > 0).sort((a, b) => b.score - a.score).slice(0, k).map((hit) => ({
    ...hit,
    score: Math.round(hit.score * 10000) / 10000,
  }))
}

function isGerman(question, lang) {
  if (lang === "de" || lang === "en") return lang === "de"
  const padded = ` ${question.toLowerCase()} `
  const markers = [" und ", " der ", " die ", " das ", " ist ", " wie ", " welche ", " warum ", " wann ", " nicht ", " nach ", " bei ", " eine ", " einem ", "§"]
  return markers.filter((token) => padded.includes(token)).length >= 2
}

function answerQuestion(question, lang, extra) {
  const german = isGerman(question, lang)
  const hits = search(question, 4, extra)
  if (!hits.length) {
    return { answer: german ? "Keine passende Stelle gefunden." : "No matching passage found.", citations: [], hits: [], language: german ? "de" : "en" }
  }
  const primary = hits[0]
  const body = german ? primary.text_de : primary.text_en
  const lines = [body.trim(), "", german ? "Belege:" : "Sources:"]
  const citations = hits.map((hit) => ({ source: hit.source, paragraph: hit.paragraph, title: hit.title, score: hit.score }))
  for (const hit of hits) lines.push(`- ${hit.source} ${hit.paragraph} — ${hit.title}`)
  const other = hits.slice(1).find((hit) => hit.source_id !== primary.source_id)
  if (other) {
    lines.push("", german ? "Abgrenzung zu einer anderen Quelle:" : "Contrast with another source:", (german ? other.text_de : other.text_en).trim())
  }
  lines.push("", german ? "Dies ist eine Studienantwort für ein Portfolio, keine steuerliche Beratung." : "This is a portfolio study answer, not tax advice.")
  return { answer: lines.join("\n"), citations, hits, language: german ? "de" : "en" }
}

function critique(citations, hits) {
  const retrieved = new Set(hits.map((hit) => hit.paragraph))
  const missing = citations.filter((item) => !retrieved.has(item.paragraph)).map((item) => item.paragraph)
  if (missing.length) {
    const joined = missing.join(", ")
    return { notes: [`Zitat ohne abgerufene Textstelle: ${joined}`], notes_en: [`Citation with no retrieved passage: ${joined}`] }
  }
  return { notes: ["Jedes genannte Zitat stammt aus dem abgerufenen Kontext."], notes_en: ["Every citation comes from a retrieved passage."] }
}

function graph(question, lang) {
  const text = question.toLowerCase()
  const nodes = []
  const aliases = Object.entries(TP.graph.aliases).sort((a, b) => b[0].length - a[0].length)
  for (const [alias, node] of aliases) {
    if (text.includes(alias) && !nodes.includes(node)) nodes.push(node)
  }
  const edges = []
  const seen = new Set()
  for (const node of nodes) {
    for (const edge of TP.graph.index[node.toLowerCase()] || []) {
      const key = `${edge.src}|${edge.relation}|${edge.dst}`
      if (seen.has(key)) continue
      seen.add(key)
      edges.push(edge)
      if (edges.length >= 8) break
    }
    if (edges.length >= 8) break
  }
  const labels = TP.graph.relations[lang] || TP.graph.relations.en
  return edges.map((edge) => ({
    src: edge.src,
    dst: edge.dst,
    label: labels[edge.relation] || edge.relation.replaceAll("_", " "),
    note: lang === "de" ? edge.note_de : edge.note_en,
  }))
}

function chunksFromText(text, source) {
  const paragraphs = [...String(text).matchAll(/(?:^|\n)\s*(\d{1,2}\.\d{1,3})\.\s+/g)]
  const sections = [...String(text).matchAll(/(?:^|\n)\s*§\s*(\d+[a-z]?)/g)]
  const matches = paragraphs.length ? paragraphs : sections
  const chunks = []
  matches.forEach((match, index) => {
    const start = match.index + match[0].length
    const end = matches[index + 1] ? matches[index + 1].index : text.length
    const body = text.slice(start, end).trim()
    if (body.length < 40) return
    const paragraph = paragraphs.length ? match[1] : `§ ${match[1]}`
    chunks.push({
      id: `file-${source}-${paragraph}`,
      source,
      source_id: paragraphs.length ? "oecd-file" : "statute-file",
      paragraph,
      title: `${source} ${paragraph}`,
      keywords: [paragraph, source],
      text_en: body.slice(0, 1800),
      text_de: body.slice(0, 1800),
    })
  })
  return chunks
}

function uploads(files) {
  const chunks = []
  const notes = []
  for (const file of files || []) {
    const name = String(file.name || "upload")
    let raw = ""
    try { raw = atob(file.content || "") } catch { notes.push({ name, sections: 0, status: "empty" }); continue }
    if (raw.startsWith("%PDF")) { notes.push({ name, sections: 0, status: "empty" }); continue }
    const parsed = chunksFromText(raw, name.replace(/\.[^.]+$/, ""))
    if (!parsed.length) { notes.push({ name, sections: 0, status: "empty" }); continue }
    chunks.push(...parsed)
    notes.push({ name, sections: parsed.length, status: "ok" })
  }
  return { chunks, notes }
}

function sigmoid(value) {
  return 1 / (1 + Math.exp(-value))
}

function classify(description) {
  const text = String(description || "").trim()
  if (!text) return { error: "empty" }
  const model = TP.screenModel
  const values = vector(text, model)
  let decision = model.intercept
  const weighted = []
  for (let i = 0; i < values.length; i += 1) {
    const weight = values[i] * model.coef[i]
    decision += weight
    if (weight !== 0) weighted.push({ term: model.terms[i], weight })
  }
  weighted.sort((a, b) => b.weight - a.weight)
  const probability = Math.round(sigmoid(decision) * 1000) / 1000
  return {
    comparable: probability >= 0.5,
    probability,
    reasons_for: weighted.filter((item) => item.weight > 0).slice(0, 5).map((item) => item.term),
    reasons_against: weighted.filter((item) => item.weight < 0).slice(-5).reverse().map((item) => item.term),
    profile: model.profile,
  }
}

function json(data, status = 200) {
  return new Response(JSON.stringify(data), { status, headers: { "content-type": "application/json" } })
}

const original = window.fetch.bind(window)
window.fetch = async (input, init = {}) => {
  const url = typeof input === "string" ? input : input.url
  const path = url.startsWith("http") ? new URL(url).pathname : url.split("?")[0]
  if (!path.startsWith("/api/")) return original(input, init)
  if (path === "/api/case") {
    const year = new URL(url, location.origin).searchParams.get("year") || "2025"
    return json(TP.cases[year] || TP.cases["2025"])
  }
  if (path === "/api/eval") return json(TP.eval)
  if (path === "/api/screen") return json(TP.screen)
  if (path === "/api/ask") {
    const body = init.body ? JSON.parse(init.body) : {}
    const question = String(body.question || "").trim()
    if (!question) return json({ error: "empty" })
    const lang = body.lang === "de" || body.lang === "en" ? body.lang : "en"
    const extra = uploads(body.files)
    const rag = answerQuestion(question, lang, extra.chunks)
    const critic = critique(rag.citations, rag.hits)
    return json({
      answer: rag.answer,
      citations: rag.citations.map((item) => ({ source: item.source, paragraph: item.paragraph, title: item.title })),
      edges: graph(question, lang),
      critic: lang === "de" ? critic.notes : critic.notes_en,
      uploads: extra.notes,
    })
  }
  if (path === "/api/classify") {
    const body = init.body ? JSON.parse(init.body) : {}
    return json(classify(body.description))
  }
  return json({ error: "missing" }, 404)
}
