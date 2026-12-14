export type ParsedBaseSalary =
  | {
      currency: "BRL";
      value: number;
      unitText: "MONTH";
    }
  | {
      currency: "BRL";
      minValue: number;
      maxValue: number;
      unitText: "MONTH";
    };

const MIN_PLAUSIBLE_MONTHLY_BRL = 100;

const REJECT_PATTERNS: readonly RegExp[] = [
  /a\s*combinar/i,
  /compat[ií]vel/i,
  /negoci[aá]vel/i,
  /comiss[aã]o/i,
  /%/,
  /\b(?:usd|eur|d[oó]lar(?:es)?|euro(?:s)?)\b/i,
  /(?:us\$|€)/i,
  /(?:\/h\b|por\s+hora|\bhora\b)/i,
  /(?:\/d\b|por\s+dia|\bdi[aá]ria\b|\bdia\b)/i,
  /(?:por\s+semana|\bsemanal\b)/i,
  /\b(?:vale|vr|va|vt|benef[ií]cio|aux[ií]lio|ajuda\s+de\s+custo|pr[eê]mio|b[oô]nus)\b/i,
  /^\s*at[eé]\b/i,
  /\ba\s+partir\b/i,
];

const RANGE_PATTERN =
  /^(?:sal[aá]rio\s*:?\s*)?(?:de\s+)?r\$\s*(\d[\d.,]*)\s*(?:a|at[eé]|-|–)\s*(?:r\$\s*)?(\d[\d.,]*)(?:\s*(?:por\s+m[eê]s|\/?\s*m[eê]s|mensal|clt|bruto))?\.?$/i;

const SINGLE_PATTERN =
  /^(?:sal[aá]rio\s*:?\s*)?r\$\s*(\d[\d.,]*)(?:\s*(?:por\s+m[eê]s|\/?\s*m[eê]s|mensal|clt|bruto))?\.?$/i;

function parseBrazilianNumber(raw: string): number | null {
  const cleaned = raw.trim();
  if (!cleaned) return null;

  let normalized: string;
  if (cleaned.includes(",")) {
    // Format like "2.500,00" or "2500,50": dots are thousands separators, comma is decimal.
    if (!/^\d{1,3}(?:\.\d{3})*(?:,\d{1,2})?$|^\d+(?:,\d{1,2})?$/.test(cleaned)) {
      return null;
    }
    normalized = cleaned.replace(/\./g, "").replace(",", ".");
  } else if (cleaned.includes(".")) {
    // Either thousands grouping ("2.500") or decimal ("2500.50").
    if (/^\d{1,3}(?:\.\d{3})+$/.test(cleaned)) {
      normalized = cleaned.replace(/\./g, "");
    } else if (/^\d+\.\d{1,2}$/.test(cleaned)) {
      normalized = cleaned;
    } else {
      return null;
    }
  } else {
    if (!/^\d+$/.test(cleaned)) {
      return null;
    }
    normalized = cleaned;
  }

  const parsed = Number(normalized);
  if (!Number.isFinite(parsed) || parsed < MIN_PLAUSIBLE_MONTHLY_BRL) {
    return null;
  }

  return parsed;
}

export function parseSalaryForJobPosting(
  salary: string | null | undefined,
): ParsedBaseSalary | null {
  const trimmed = salary?.trim();
  if (!trimmed) return null;

  for (const pattern of REJECT_PATTERNS) {
    if (pattern.test(trimmed)) {
      return null;
    }
  }

  const rangeMatch = RANGE_PATTERN.exec(trimmed);
  if (rangeMatch) {
    const minValue = parseBrazilianNumber(rangeMatch[1] ?? "");
    const maxValue = parseBrazilianNumber(rangeMatch[2] ?? "");
    if (minValue === null || maxValue === null || minValue > maxValue) {
      return null;
    }
    if (minValue === maxValue) {
      return {
        currency: "BRL",
        value: minValue,
        unitText: "MONTH",
      };
    }
    return {
      currency: "BRL",
      minValue,
      maxValue,
      unitText: "MONTH",
    };
  }

  const singleMatch = SINGLE_PATTERN.exec(trimmed);
  if (singleMatch) {
    const value = parseBrazilianNumber(singleMatch[1] ?? "");
    if (value === null) return null;
    return {
      currency: "BRL",
      value,
      unitText: "MONTH",
    };
  }

  return null;
}
