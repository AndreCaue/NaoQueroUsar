# Phase 35: Salary Default Normalization - Discussion Log

> **Audit trail only.** Do not use as input to planning, research, or execution agents.
> Decisions are captured in CONTEXT.md — this log preserves the alternatives considered.

**Date:** 2026-11-29
**Phase:** 35-salary-default-normalization
**Areas discussed:** Semântica de update parcial, Revisar/aprovar sem edição, Legado não tocado na UI

---

## Semântica de update parcial

### Q1: Quando o PUT `/admin/jobs/{id}` omite o campo `salary`, o que deve acontecer?

| Option | Description | Selected |
|--------|-------------|----------|
| Não mutar (Recomendado) | Mantém o salário atual no banco; segue semântica `exclude_unset` já usada no `update_job`. | ✓ |
| Normalizar para A combinar | Mesmo omitido, força "A combinar" — muda semântica de partial update e pode sobrescrever dados sem intenção. | |

**User's choice:** Não mutar (Recomendado)
**Notes:** Alinha com flag do roadmap sobre `exclude_unset`.

### Q2: Quando `salary` é enviado explicitamente como `null`, `""` ou string só com espaços, qual resultado esperado?

| Option | Description | Selected |
|--------|-------------|----------|
| Virar "A combinar" (Recomendado) | Alinha com SALR-02 e com a flag do roadmap: blank/null/whitespace enviado normaliza para "A combinar". | ✓ |
| Persistir null/vazio | Permite salário ausente no banco, contrariando SALR-02 para registros tocados. | |

**User's choice:** Virar "A combinar" (Recomendado)
**Notes:** Nenhuma.

### Q3: O admin deve conseguir "limpar" o salário para deixar sem valor (null) em uma vaga tocada?

| Option | Description | Selected |
|--------|-------------|----------|
| Não, limpar vira "A combinar" (Recomendado) | Consistente com SALR-02: qualquer toque com salário ausente/vazio resulta em "A combinar"; não há estado "sem salário" para vagas tocadas. | ✓ |
| Sim, permitir null explícito | Exige exceção à SALR-02; cria estado ausente após toque admin. Não recomendado. | |

**User's choice:** Não, limpar vira "A combinar" (Recomendado)
**Notes:** Nenhuma.

### Q4: Para salário explícito não vazio com espaços nas bordas (ex.: "  R$ 3.000  "), como tratar?

| Option | Description | Selected |
|--------|-------------|----------|
| Trim e preservar (Recomendado) | Remove espaços externos, preserva o conteúdo significativo; evita lixo acidental sem alterar valor informado. | ✓ |
| Preservar exatamente | Mantém string exatamente como enviada, inclusive espaços; segue literal "preserved exactly" mas pode guardar whitespace sujo. | |

**User's choice:** Trim e preservar (Recomendado)
**Notes:** Usuário preferiu trim para evitar whitespace sujo; decisão registrada em CONTEXT.md.

---

## Revisar/aprovar sem edição

### Q1: Ao aprovar uma vaga (`PATCH /approve`) sem editar campos, se `salary` estiver null, vazio ou só espaços, o que deve acontecer?

| Option | Description | Selected |
|--------|-------------|----------|
| Normalizar para "A combinar" (Recomendado) | Approve é ação de revisão/toque; garante SALR-02 e evita publicar vaga com salário ausente. | ✓ |
| Não alterar no approve | Só normaliza quando houver PUT/edit explícito; vaga pode ser publicada com salário null se já estava assim. | |

**User's choice:** Normalizar para "A combinar" (Recomendado)
**Notes:** Nenhuma.

### Q2: Se a vaga tem salário explícito não vazio, o approve sem edição deve alterar esse valor?

| Option | Description | Selected |
|--------|-------------|----------|
| Preservar como está (Recomendado) | Não toca salário válido; evita mutação desnecessária em aprovações em lote/rápidas. | ✓ |
| Aplicar trim/normalização | Mesmo sem edição, normaliza espaços externos em salário não vazio quando a vaga é tocada pelo approve. | |

**User's choice:** Preservar como está (Recomendado)
**Notes:** Nenhuma.

### Q3: Além de PUT update e PATCH approve, há outro fluxo admin de "revisar/salvar" que deve normalizar salário no mesmo toque?

| Option | Description | Selected |
|--------|-------------|----------|
| Só update e approve (Recomendado) | Cobre os boundaries reais atuais; outros endpoints não editam salário. Se surgir novo endpoint de escrita, deve seguir a mesma regra. | ✓ |
| Incluir qualquer escrita admin no Job | Qualquer endpoint admin que persista o job normaliza salário; mais seguro contra esquecimentos futuros, mas mais amplo. | |
| Você decide | Deixe a implementação cobrir os boundaries corretos com base nos endpoints reais. | |

**User's choice:** Só update e approve (Recomendado)
**Notes:** Novos endpoints de escrita devem seguir a mesma regra.

---

## Legado não tocado na UI

### Q1: Em vagas legadas não tocadas com `salary` null/vazio no banco, a UI pública (cards, detalhe, chat) deve exibir o quê?

| Option | Description | Selected |
|--------|-------------|----------|
| Ocultar como hoje (Recomendado) | Mantém comportamento atual: sem salário armazenado, não mostra linha de salário. Sem backfill e sem inferência visual. | ✓ |
| Mostrar "A combinar" (fallback) | Só na apresentação, exibe "A combinar" quando salary for null/vazio. Não grava no banco. Pode mudar percepção de vagas antigas. | |

**User's choice:** Ocultar como hoje (Recomendado)
**Notes:** Nenhuma.

### Q2: Na UI admin (fila de revisão, detalhes/edição), vagas legadas com salary null/vazio devem mostrar o quê?

| Option | Description | Selected |
|--------|-------------|----------|
| Ocultar/vazio como hoje (Recomendado) | Reflete o estado real armazenado; admin vê que está ausente. Ao salvar/editar, SALR-02 normaliza para "A combinar". | ✓ |
| Mostrar "A combinar" (fallback) | Apresentação consistente com regra nova, mas pode mascarar que o dado legado está null no banco. | |

**User's choice:** Ocultar/vazio como hoje (Recomendado)
**Notes:** Nenhuma.

### Q3: Se for usado fallback visual "A combinar" em algum lugar, ele deve persistir no banco automaticamente?

| Option | Description | Selected |
|--------|-------------|----------|
| Não, só visual (Recomendado) | Fallback de exibição não escreve no banco; respeita "sem backfill em vagas existentes não tocadas". | ✓ |
| Sim, persistir ao exibir | Viraria backfill implícito ao renderizar/abrir; conflita com SALR-02 e pode gerar writes inesperados. | |

**User's choice:** Não, só visual (Recomendado)
**Notes:** Nenhuma.

### Q4: No diálogo de edição admin, ao abrir vaga legada com `salary` null, o campo deve vir como?

| Option | Description | Selected |
|--------|-------------|----------|
| Vazio (Recomendado) | Mostra estado real; se admin salvar sem preencher, SALR-02 normaliza para "A combinar" no write. Sem mutação ao apenas abrir. | ✓ |
| Pré-preenchido "A combinar" | Facilita consistência, mas ao salvar (mesmo sem intenção) grava "A combinar" e torna a vaga "tocada". | |

**User's choice:** Vazio (Recomendado)
**Notes:** Nenhuma.

---

## OpenCode's Discretion

- Forma exata de centralizar normalização (helper/schema/service/crud), desde que aplicada nos boundaries definidos.
- Estratégia de testes e organização de fixtures.
- Detalhes internos de implementação sem mudança de comportamento externo.

## Deferred Ideas

None — discussion stayed within phase scope.