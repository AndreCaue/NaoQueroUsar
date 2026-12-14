import { describe, expect, it } from "vitest";

import { parseSalaryForJobPosting } from "@/lib/seo/salaryParser";

describe("parseSalaryForJobPosting", () => {
  it("returns null for empty, null, undefined, or non-numeric strings", () => {
    expect(parseSalaryForJobPosting(null)).toBeNull();
    expect(parseSalaryForJobPosting(undefined)).toBeNull();
    expect(parseSalaryForJobPosting("")).toBeNull();
    expect(parseSalaryForJobPosting("   ")).toBeNull();
    expect(parseSalaryForJobPosting("A combinar")).toBeNull();
    expect(parseSalaryForJobPosting("Salário compatível com o mercado")).toBeNull();
  });

  it("returns null for ambiguous, non-monthly, foreign currency, or benefit strings", () => {
    expect(parseSalaryForJobPosting("Comissão 10%")).toBeNull();
    expect(parseSalaryForJobPosting("USD 1000")).toBeNull();
    expect(parseSalaryForJobPosting("Vale alimentação R$ 500")).toBeNull();
    expect(parseSalaryForJobPosting("R$ 15/hora")).toBeNull();
    expect(parseSalaryForJobPosting("R$ 120 por dia")).toBeNull();
    expect(parseSalaryForJobPosting("Até R$ 3.000")).toBeNull();
    expect(parseSalaryForJobPosting("R$ 50")).toBeNull();
    expect(parseSalaryForJobPosting("2.500,50")).toBeNull();
  });

  it("extracts a single monthly BRL salary with R$ prefix", () => {
    expect(parseSalaryForJobPosting("R$ 2.500")).toEqual({
      currency: "BRL",
      value: 2500,
      unitText: "MONTH",
    });
    expect(parseSalaryForJobPosting("R$ 2.500,00")).toEqual({
      currency: "BRL",
      value: 2500,
      unitText: "MONTH",
    });
    expect(parseSalaryForJobPosting("R$2500")).toEqual({
      currency: "BRL",
      value: 2500,
      unitText: "MONTH",
    });
    expect(parseSalaryForJobPosting("R$ 2.500,50")).toEqual({
      currency: "BRL",
      value: 2500.5,
      unitText: "MONTH",
    });
  });

  it("extracts a monthly BRL salary range", () => {
    expect(parseSalaryForJobPosting("R$ 2.000 a R$ 3.000")).toEqual({
      currency: "BRL",
      minValue: 2000,
      maxValue: 3000,
      unitText: "MONTH",
    });
    expect(parseSalaryForJobPosting("R$ 2.000,00 - R$ 3.500,00")).toEqual({
      currency: "BRL",
      minValue: 2000,
      maxValue: 3500,
      unitText: "MONTH",
    });
  });
});
