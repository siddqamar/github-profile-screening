import { readFile } from "node:fs/promises";

export async function readRawInputs(
  positionals: string[],
  inputFiles: string[],
  stdin: NodeJS.ReadableStream & { isTTY?: boolean },
): Promise<string> {
  const values = [...positionals];
  let stdinConsumed = false;

  for (const file of inputFiles) {
    if (file === "-") {
      if (stdinConsumed) {
        throw new Error("Standard input can only be read once.");
      }
      values.push(await readStream(stdin));
      stdinConsumed = true;
    } else {
      values.push(await readFile(file, "utf8"));
    }
  }

  if (values.length === 0 && !stdin.isTTY) {
    values.push(await readStream(stdin));
  }
  return values.join("\n");
}

async function readStream(stream: NodeJS.ReadableStream): Promise<string> {
  let result = "";
  stream.setEncoding("utf8");
  for await (const chunk of stream) {
    result += String(chunk);
  }
  return result;
}
