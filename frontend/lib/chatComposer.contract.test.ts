import { readFileSync } from "node:fs";
import path from "node:path";
import { describe, expect, it } from "vitest";

function readFrontendFile(...segments: string[]): string {
  return readFileSync(path.resolve(process.cwd(), ...segments), "utf8");
}

describe("Phase 34 ChatComposer city-contract guard (CITY-01)", () => {
  it("contains only the 4 supported city example strings and a generic placeholder", () => {
    const source = readFrontendFile("components", "board", "chat", "ChatComposer.tsx");

    expect(source).toContain("Dev pleno em Americana");
    expect(source).toContain("Frontend React em Nova Odessa");
    expect(source).toContain("Analista de dados em Sumaré");
    expect(source).toContain("Estágio em marketing digital em Santa Bárbara d'Oeste");
    expect(source).toContain("Descreva a vaga que você procura (ex.: cargo, cidade)...");
  });

  it("does not contain unsupported/stale city or modality examples", () => {
    const source = readFrontendFile("components", "board", "chat", "ChatComposer.tsx");

    expect(source).not.toMatch(/s[aAã]o paulo/i);
    expect(source).not.toMatch(/rio de janeiro/i);
    expect(source).not.toMatch(/belo horizonte/i);
    expect(source).not.toMatch(/\bBH\b/);
    expect(source).not.toMatch(/\bremoto\b/i);
    expect(source).not.toMatch(/home office/i);
  });
});
