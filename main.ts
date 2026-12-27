// Sandbox entrypoint for predicted-perps-week-01 (program/v1, Node 22, standard library only).
// Copies PREDICTED.json from /bot to /output so the make.fun house scorer can read the
// bind receipt. Runs offline with env_secrets: false: no network, no keys, no third-party
// packages, no randomness.
//
// Environment:
//   MAKEFUN_BOT_DIR    source folder that holds PREDICTED.json (default /bot)
//   MAKEFUN_OUTPUT_DIR destination folder for /output/PREDICTED.json (default /output)
//
// The entrypoint is the only file the sandbox executes. Everything else in this repository
// (live bot, bind helper, README) runs on the entrant's own infrastructure during the race.

import { copyFile, mkdir, stat } from 'node:fs/promises';
import { join } from 'node:path';

const BOT_DIR = process.env.MAKEFUN_BOT_DIR ?? '/bot';
const OUTPUT_DIR = process.env.MAKEFUN_OUTPUT_DIR ?? '/output';

async function copyPredictedJson(botDir: string, outputDir: string): Promise<number> {
  const src = join(botDir, 'PREDICTED.json');

  // Distinguish "file not found" from other OS errors.
  try {
    await stat(src);
  } catch (err: any) {
    if (err?.code === 'ENOENT') {
      console.error(`PREDICTED.json not found at ${src}`);
      return 1;
    }
    throw err;
  }

  await mkdir(outputDir, { recursive: true });
  const dst = join(outputDir, 'PREDICTED.json');

  try {
    await copyFile(src, dst);
  } catch (err: any) {
    console.error(`Failed to write ${dst}: ${err?.message ?? err}`);
    return 1;
  }

  return 0;
}

(async () => {
  const exitCode = await copyPredictedJson(BOT_DIR, OUTPUT_DIR);
  process.exit(exitCode);
})().catch((err) => {
  console.error(`Unexpected error: ${err}`);
  process.exit(1);
});
