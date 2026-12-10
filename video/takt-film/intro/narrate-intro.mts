// Intro line for the Takt Time film -> intro/audio/intro_<n>.mp3 (+ intro/audio/takes.json with STT scores).
// Same rules as ../narrate.mts: {English} terms read in English, the rest through prepareUzbek (x→kh), eleven_v4 + uz,
// the film's first line as next_text.  run from studio/: npx tsx ../video/takt-film/intro/narrate-intro.mts
import '../../../studio/server/net.ts';
import { prepareUzbek, spokenReference } from '../../../studio/server/uz/prepare.ts';
import { synth, transcribe, score } from '../../../studio/server/uz/eleven.ts';
import { mkdir, readFile, writeFile } from 'node:fs/promises';
import { fileURLToPath } from 'node:url';

const HERE = fileURLToPath(new URL('.', import.meta.url));
const film = JSON.parse(await readFile(HERE + '../narration.json', 'utf8'));
const TEXT = process.env.TEXT || 'Assalomu alaykum, hammaga! Bugungi mavzumiz: {Takt Time}, {Uptime} va {Actual Takt Time}.';
const plain = (t: string) => t.replace(/[{}]/g, '');
function prepMixed(t: string) {
  return t.split(/(\{[^}]*\})/).filter(Boolean).map((p) => {
    if (p.startsWith('{')) return p.slice(1, -1);
    const lead = /^\s/.test(p) ? ' ' : '', tail = /\s$/.test(p) ? ' ' : '';
    let tts = prepareUzbek(p, 'latin').tts;
    if (/^\s*[a-zʻ]/.test(p)) tts = tts.charAt(0).toLowerCase() + tts.slice(1);
    if (!/[.!?…:;,]\s*$/.test(p)) tts = tts.replace(/[.]$/, '');
    return lead + tts + tail;
  }).join('').replace(/\s+/g, ' ').trim();
}
await mkdir(HERE + 'audio', { recursive: true });
const tts = prepMixed(TEXT);
console.log('TTS:', tts);
const nextText = prepareUzbek(plain(film.lines[0].text), 'latin').tts;
const takes: any[] = [];
const N = Number(process.env.TAKES || 4);
for (let k = 1; k <= N; k++) {
  const s = await synth(tts, { voice: film.voice, model: film.model, nextText });
  const sc = score(spokenReference(plain(TEXT)), await transcribe(s.mp3));
  await writeFile(`${HERE}audio/intro_${k}.mp3`, s.mp3);
  takes.push({ take: k, similarity: sc.similarity, problems: sc.problems, words: s.words });
  console.log(`#${k}: STT ${(sc.similarity * 100).toFixed(1)}%${sc.problems.map((p) => `  ✗ ${p.expected}->${p.heard}`).join('')}`);
}
await writeFile(HERE + 'audio/takes.json', JSON.stringify({ text: TEXT, tts, takes }, null, 1));
