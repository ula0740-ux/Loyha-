// Eshakvoy's lines: approved character voice (Callum, eleven_v4 + uz, prepareUzbek, context sentences).
// Run from studio/:  npx tsx ../video/karikatura/eshak/build/lines.mts <out_dir> "Line 1" "Line 2" ...
// Afterwards trim and pitch each line (see ../README.md, "Ovoz"):
//   ffmpeg -i N.mp3 -af "silenceremove=start_periods=1:start_threshold=-45dB,areverse,silenceremove=start_periods=1:start_threshold=-45dB,areverse,aresample=48000,rubberband=pitch=1.30:formant=shifted" -ac 1 N_p.wav
import '../../../../studio/server/net.ts';
import { writeFileSync, mkdirSync } from 'node:fs';
import { synth } from '../../../../studio/server/uz/eleven.ts';
import { prepareUzbek } from '../../../../studio/server/uz/prepare.ts';

export const ESHAK_VOICE = 'N2lVS1w4EtoT3dr4eOWO'; // ElevenLabs "Callum", chosen by ear on 2026-12-13

const [out, ...lines] = process.argv.slice(2);
if (!out || !lines.length) throw new Error('usage: lines.mts <out_dir> "line 1" "line 2" ...');
mkdirSync(out, { recursive: true });
const prep = lines.map((l) => prepareUzbek(l).tts);
for (let i = 0; i < prep.length; i++) {
  const r = await synth(prep[i], { voice: ESHAK_VOICE, previousText: prep[i - 1], nextText: prep[i + 1], seed: 7 });
  writeFileSync(`${out}/${i + 1}.mp3`, r.mp3);
  console.log(`${i + 1}. ${prep[i]}`);
}
