import type { JobPublic } from "@/lib/api";
import { cityLabel } from "@/lib/cities";
import { parseSalaryForJobPosting } from "@/lib/seo/salaryParser";

export interface BuildJobPostingOptions {
  url?: string;
}

function buildDescription(job: JobPublic, localizedCity: string): string {
  const sections: string[] = [];

  const activities = job.activities?.trim();
  if (activities) {
    sections.push(`Atividades:\n${activities}`);
  }

  const requirements = job.requirements?.trim();
  if (requirements) {
    sections.push(`Requisitos:\n${requirements}`);
  }

  const benefits = job.benefits?.trim();
  if (benefits) {
    sections.push(`Benefícios:\n${benefits}`);
  }

  const salary = job.salary?.trim();
  if (salary) {
    sections.push(`Salário: ${salary}`);
  }

  if (sections.length === 0) {
    return `${job.title} — ${localizedCity}`;
  }

  return sections.join("\n\n");
}

export function buildJobPostingJsonLd(
  job: JobPublic,
  options?: BuildJobPostingOptions,
): Record<string, unknown> {
  const localizedCity = cityLabel(job.city) || job.city;
  const companyName = job.company?.trim();
  const parsedSalary = parseSalaryForJobPosting(job.salary);

  const jsonLd: Record<string, unknown> = {
    "@context": "https://schema.org",
    "@type": "JobPosting",
    title: job.title,
    description: buildDescription(job, localizedCity),
    datePosted: job.created_at,
    validThrough: job.expires_at,
    jobLocation: {
      "@type": "Place",
      address: {
        "@type": "PostalAddress",
        addressLocality: localizedCity,
        addressRegion: "SP",
        addressCountry: "BR",
      },
    },
  };

  if (options?.url) {
    jsonLd.url = options.url;
  }

  if (companyName) {
    jsonLd.hiringOrganization = {
      "@type": "Organization",
      name: companyName,
    };
  }

  if (parsedSalary) {
    const valueNode =
      "value" in parsedSalary
        ? {
            "@type": "QuantitativeValue",
            value: parsedSalary.value,
            unitText: parsedSalary.unitText,
          }
        : {
            "@type": "QuantitativeValue",
            minValue: parsedSalary.minValue,
            maxValue: parsedSalary.maxValue,
            unitText: parsedSalary.unitText,
          };

    jsonLd.baseSalary = {
      "@type": "MonetaryAmount",
      currency: parsedSalary.currency,
      value: valueNode,
    };
  }

  return jsonLd;
}

export function serializeJsonLd(data: Record<string, unknown>): string {
  return JSON.stringify(data).replace(/</g, "\\u003c");
}
