# Exclusão de Tráfego Interno (GA4 e Frontend)

Este documento descreve como o **EmpregaNoix** garante que acessos administrativos, de desenvolvimento, preview e testes automatizados não contaminem as métricas de produção no Google Analytics 4 (GA4).

---

## 1. Bloqueio Programático no Frontend (`isInternalTraffic`)

Antes mesmo de carregar o Google Tag Manager (GTM) ou enviar qualquer evento ao `window.dataLayer`, a função `isInternalTraffic()` (localizada em `frontend/lib/analytics/internalTraffic.ts`) atua como barreira primária e silencia 100% da telemetria quando qualquer uma das condições abaixo é verdadeira:

1. **Flag global desativada:** `isAnalyticsEnabled()` retorna `false` (quando `NEXT_PUBLIC_ANALYTICS_ENABLED=false`).
2. **Rotas Administrativas:** Qualquer rota cujo `pathname` inicia com `/admin` (ex: `/admin/login`, `/admin/vagas`).
3. **Sessão Administrativa Autenticada:** Presença do token de sessão admin (`nqu_admin_token`) no `localStorage`, mesmo quando o administrador navega pelas páginas públicas (`/`, `/vagas`, `/privacidade`).
4. **Ambiente de Desenvolvimento Local:** Hostnames `localhost` ou `127.0.0.1`.
5. **Previews da Vercel:** Ambientes com `NEXT_PUBLIC_VERCEL_ENV === 'preview'` ou subdomínios de preview `*.vercel.app` fora do domínio principal de produção.
6. **Testes Automatizados e Headless:** Navegadores controlados por automação (`navigator.webdriver === true`, como Playwright/Puppeteer).

Em modo de desenvolvimento (`NODE_ENV === 'development'`), os eventos continuam sendo logados no console com o prefixo `[Analytics]` para depuração local, porém nunca são enviados para a rede ou para o `dataLayer`.

---

## 2. Configuração Complementar no Google Analytics 4 (Filtro de IP)

Como camada de defesa em profundidade (caso um membro da equipe acesse o domínio público em produção sem estar logado no `/admin`), recomenda-se configurar a exclusão nativa por IP no console do GA4:

### Passo 1: Definir Regras de Tráfego Interno
1. Acesse o painel do **Google Analytics 4** da propriedade EmpregaNoix.
2. No menu inferior esquerdo, clique em **Administrador (Admin)**.
3. Na coluna *Propriedade*, acesse **Coleta e modificação de dados > Fluxos de dados** e selecione o fluxo da Web (EmpregaNoix).
4. Role até **Configurações do Google Tag** > **Configurar parâmetros da tag** > clique em **Mostrar tudo** e selecione **Definir tráfego interno**.
5. Clique em **Criar**:
   - **Nome da regra:** `Equipe EmpregaNoix / Admin`
   - **Valor de `traffic_type`:** `internal` (padrão)
   - **Endereços IP:** Selecione o tipo de correspondência (ex: *O endereço IP é igual a* ou *CIDR*) e adicione os IPs fixos dos desenvolvedores e administradores.
6. Salve a regra.

### Passo 2: Ativar o Filtro de Dados
1. Volte para **Administrador > Coleta e modificação de dados > Filtros de dados**.
2. Localize o filtro padrão **Internal Traffic** (`traffic_type = internal`).
3. Por padrão, o filtro vem no estado *Em teste (Testing)*. Clique no menu de ações (três pontos) e altere o estado do filtro para **Ativo (Active)**.
4. Confirme a ativação. A partir deste momento, sessões originadas dos IPs cadastrados serão descartadas no processamento do GA4.

---

## 3. Verificação e Testes (DebugView & Tag Assistant)

Para validar que o bloqueio e o Consent Mode v2 estão operando corretamente:

1. **Google Tag Assistant (`tagassistant.google.com`):**
   - Ao acessar a aplicação em `localhost` ou estando logado como admin (`nqu_admin_token` no `localStorage`), o Tag Assistant **não** deve detectar a tag do GTM carregada (`gtm.js` não é injetado no DOM).
   - Ao acessar a versão de produção como visitante comum sem aceitar cookies, o Tag Assistant deve registrar apenas o estado inicial `consent default` com os 4 sinais (`ad_storage`, `ad_user_data`, `ad_personalization`, `analytics_storage`) em `denied`.
   - Somente após clicar em **Aceitar** no banner de cookies, o `consent update` com `analytics_storage: granted` é disparado e a tag do GTM passa a carregar.
2. **GA4 DebugView:**
   - Em **Administrador > DebugView**, valide que sessões marcadas com `traffic_type = internal` ou bloqueadas pelo filtro não entram nos relatórios padrão após a ativação do filtro.
