# Configuração de Analytics, GTM e Campanhas (EmpregaNoix)

Este guia centraliza a configuração de métricas, infraestrutura GTM/GA4 e taxonomia oficial de campanhas do **EmpregaNoix**.

> [!NOTE]
> Este documento será expandido na Fase 52 com o guia completo de importação do container GTM, variáveis e especificação do Looker Studio.

---

## Taxonomia de Campanhas e Parâmetros UTM

Para garantir relatórios limpos e atribuíveis no Google Analytics 4 (GA4) sem fragmentação por maiúsculas/minúsculas ou caracteres especiais, toda divulgação externa (redes sociais, grupos, anúncios e links compartilhados) deve seguir rigorosamente os padrões abaixo.

### 1. Regras de Padronização e Arquitetura

- **Formato obrigatório (kebab-case):** Utilize apenas letras minúsculas, números e hífens (`a-z`, `0-9`, `-`). Nunca use espaços, acentos, underscores (`_`) ou letras maiúsculas.
- **Normalização e Proteção contra PII:** O cliente (`frontend/lib/analytics/utm.ts`) normaliza automaticamente todos os parâmetros recebidos via `.toLowerCase()`, remove valores vazios/suspeitos de dados pessoais (e-mails, telefones ou textos que não correspondam ao padrão seguro) e impõe o limite máximo de **100 caracteres** por parâmetro.
- **Persistência (Last-Touch por aba):** Quando um usuário acessa a plataforma com UTMs válidas na URL, os parâmetros são salvos em `sessionStorage` na chave `nqu_utm_params` (escopo da aba). Se o usuário retornar na mesma aba através de um novo link com UTMs, ocorre sobrescrita (**last-touch**). Os eventos subsequentes (`job_view`, `job_apply_click`, `chatbot_job_click`, etc.) herdam automaticamente essa atribuição sem expor dados sensíveis.
- **Links Internos 100% Limpos:** Navegações internas no app, filtros do board (`buildBoardHref`), paginação e sincronização de query string (`?vaga=`) nunca anexaram nem propagam parâmetros `utm_*` nas URLs internas.

---

### 2. Tabela de Referência dos Parâmetros

| Parâmetro | Obrigatório? | Descrição e Propósito | Exemplos Válidos |
|-----------|--------------|-----------------------|------------------|
| `utm_source` | Sim | Origem do tráfego (plataforma ou canal específico). | `instagram`, `facebook`, `whatsapp`, `google` |
| `utm_medium` | Sim | Meio ou formato do canal de aquisição. | `social-bio`, `social-post`, `social-stories`, `social-page`, `chat-group`, `broadcast-list`, `cpc`, `organic` |
| `utm_campaign` | Sim | Nome da campanha, ação ou agrupamento temático. | `link-bio`, `vagas-sp`, `vagas-rj`, `vagas-semana`, `divulgacao-board`, `grupo-vagas-sp`, `resumo-semanal`, `busca-empregos`, `perfil-empresa` |
| `utm_content` | Opcional | Diferenciação de criativos, botões ou variações A/B dentro da mesma campanha. | `cta-azul`, `card-vaga-destaque`, `link-rodape` |
| `utm_term` | Opcional | Palavra-chave paga (CPC) ou segmento específico da audiência. | `vagas-sp`, `emprego-sem-experiencia`, `auxiliar-administrativo` |

---

### 3. Exemplos Prontos de URLs por Canal

Base URL de produção: `https://empreganoix.com.br/`

#### Instagram
- **Link na Bio:**
  `https://empreganoix.com.br/?utm_source=instagram&utm_medium=social-bio&utm_campaign=link-bio`
- **Post no Feed:**
  `https://empreganoix.com.br/?utm_source=instagram&utm_medium=social-post&utm_campaign=vagas-sp`
- **Stories:**
  `https://empreganoix.com.br/?utm_source=instagram&utm_medium=social-stories&utm_campaign=vagas-semana`

#### Facebook
- **Post em Página / Feed:**
  `https://empreganoix.com.br/?utm_source=facebook&utm_medium=social-post&utm_campaign=vagas-rj`
- **Link Fixo da Página:**
  `https://empreganoix.com.br/?utm_source=facebook&utm_medium=social-page&utm_campaign=divulgacao-board`

#### WhatsApp
- **Grupos de Vagas:**
  `https://empreganoix.com.br/?utm_source=whatsapp&utm_medium=chat-group&utm_campaign=grupo-vagas-sp`
- **Listas de Transmissão:**
  `https://empreganoix.com.br/?utm_source=whatsapp&utm_medium=broadcast-list&utm_campaign=resumo-semanal`

#### Google
- **Anúncios Pagos (Google Ads / CPC):**
  `https://empreganoix.com.br/?utm_source=google&utm_medium=cpc&utm_campaign=busca-empregos&utm_term=vagas-sp`
- **Perfil da Empresa / Orgânico (quando aplicável):**
  `https://empreganoix.com.br/?utm_source=google&utm_medium=organic&utm_campaign=perfil-empresa`

---

## Google Search Console e SEO Técnico

O EmpregaNoix expõe `/robots.txt`, `/sitemap.xml` dinâmico, metadados canônicos e páginas individuais de vaga (`/vagas/[id]`) com dados estruturados `Schema.org JobPosting`.

### 1. Verificação de Propriedade do Domínio

Você pode verificar a propriedade de `https://empreganoix.com.br` no Google Search Console por **Meta Tag HTML** ou por **registro DNS TXT**:

#### Opção A — Meta Tag HTML (`NEXT_PUBLIC_GOOGLE_SITE_VERIFICATION`)
1. No [Google Search Console](https://search.google.com/search-console), adicione a propriedade e escolha o método **Tag HTML**.
2. Copie apenas o valor do atributo `content` (sem as aspas nem a tag inteira).
3. Configure `NEXT_PUBLIC_GOOGLE_SITE_VERIFICATION=<token>` nas variáveis de ambiente da Vercel (escopo Production).
4. **Importante:** como variáveis `NEXT_PUBLIC_*` são embutidas no build do Next.js, é obrigatório executar um **rebuild/redeploy** após definir ou alterar o token.
5. Após o deploy, confirme que `<meta name="google-site-verification" content="...">` aparece no código-fonte HTML de `https://empreganoix.com.br/` e clique em **Verificar** no painel do Search Console.

#### Opção B — Registro DNS TXT (alternativa sem rebuild)
1. No Google Search Console, escolha verificação de **Domínio** (ou método DNS TXT).
2. Adicione o registro `TXT` fornecido pelo Google no painel DNS do seu provedor de domínio.
3. Aguarde a propagação do DNS e clique em **Verificar** (não exige redeploy na Vercel).

### 2. Envio do Sitemap e Validação de Dados Estruturados

1. Após verificar o domínio, acesse **Sitemaps** no menu lateral do Google Search Console e envie:
   `https://empreganoix.com.br/sitemap.xml`
2. Confirme em `https://empreganoix.com.br/robots.txt` que `/`, `/vagas/`, `/doacoes`, `/privacidade` e `/termos-de-uso` estão liberados e que `/admin` e `/admin/` estão bloqueados.
3. Para validar uma vaga publicada em `/vagas/[id]`, use a ferramenta **Inspeção de URL** no Search Console ou o **Teste de Pesquisa Aprimorada (Rich Results Test)** do Google para confirmar a leitura do JSON-LD `JobPosting`.
