import type { Metadata } from "next";
import Link from "next/link";
import { CookiePreferencesButton } from "@/components/privacy/CookiePreferencesModal";

export const metadata: Metadata = {
  title: "Política de Privacidade — EmpregaNoix",
  description:
    "Saiba como o EmpregaNoix trata dados das vagas e da integração com Facebook e Instagram e como solicitar acesso, correção ou exclusão.",
  alternates: {
    canonical: "/privacidade",
  },
  openGraph: {
    title: "Política de Privacidade — EmpregaNoix",
    description:
      "Saiba como o EmpregaNoix trata dados das vagas e da integração com Facebook e Instagram e como solicitar acesso, correção ou exclusão.",
    url: "/privacidade",
    locale: "pt_BR",
    type: "website",
  },
};

export default function PrivacidadePage() {
  return (
    <article className="mx-auto w-full max-w-3xl py-4">
      <h1 className="text-[28px] font-semibold leading-tight [text-wrap:balance]">
        Política de Privacidade
      </h1>
      <p className="mt-2 text-sm text-fg-muted">
        Última atualização: 8 de dezembro de 2026
      </p>

      <div className="mt-8 text-base leading-relaxed text-fg">
        <h2 className="mt-8 text-xl font-semibold text-fg">1. Quem somos</h2>
        <p className="mt-2">
          O site <strong>EmpregaNoix</strong> é operado por{" "}
          <strong>André Cauê G.C</strong>, pessoa física, com o objetivo de
          divulgar oportunidades de emprego e facilitar o contato entre
          candidatos e recrutadores/empresas.
        </p>

        <h2 className="mt-8 text-xl font-semibold text-fg">
          2. Quais dados tratamos
        </h2>
        <p className="mt-2">
          Você pode consultar vagas sem cadastro e sem conectar uma conta do
          Facebook ou do Instagram. A candidatura é feita diretamente com o
          recrutador, pelo contato indicado na vaga.
        </p>
        <p className="mt-2">Os dados tratados são:</p>
        <ul className="mt-2 list-disc space-y-1 pl-5">
          <li>
            <strong>Dados de navegação (técnicos)</strong>: endereço IP, tipo
            de navegador, páginas acessadas e informações de segurança, quando
            necessários para o funcionamento e proteção do site.
          </li>
          <li>
            <strong>Dados contidos nas vagas</strong>: título da vaga,
            descrição, cidade, benefícios e informações de contato (telefone
            e/ou e-mail) do recrutador ou empresa responsável.
          </li>
          <li>
            <strong>Cookies e tecnologias similares</strong>: caso o Google
            Analytics seja utilizado, serão coletados dados de navegação de
            forma agregada para análise de tráfego.
          </li>
        </ul>

        <h2 className="mt-8 text-xl font-semibold text-fg">
          3. Origem dos dados das vagas
        </h2>
        <p className="mt-2">
          As vagas publicadas no EmpregaNoix são obtidas a partir de grupos públicos
          ou semi-públicos de WhatsApp. Os textos são processados e reescritos
          antes da publicação. Apenas a versão elaborada fica armazenada no
          site. As vagas não são cópia integral das mensagens originais.
        </p>

        <h2 className="mt-8 text-xl font-semibold text-fg">
          4. Finalidade do tratamento
        </h2>
        <p className="mt-2">Os dados são tratados exclusivamente para:</p>
        <ul className="mt-2 list-disc space-y-1 pl-5">
          <li>Divulgar oportunidades de emprego;</li>
          <li>
            Permitir que candidatos visualizem as vagas e, mediante validação
            anti-bot, acessem o contato do recrutador/empresa;
          </li>
          <li>Garantir a segurança e o bom funcionamento do site;</li>
          <li>
            Analisar o uso do site de forma agregada (caso o Google Analytics
            seja utilizado);
          </li>
          <li>Cumprir obrigações legais.</li>
        </ul>

        <h2 className="mt-8 text-xl font-semibold text-fg">5. Base legal</h2>
        <p className="mt-2">
          O tratamento dos dados se fundamenta principalmente no{" "}
          <strong>legítimo interesse</strong> (divulgação de oportunidades de
          emprego e funcionamento do site) e, quando aplicável, no
          consentimento (ex.: cookies não essenciais).
        </p>

        <h2 className="mt-8 text-xl font-semibold text-fg">
          6. Compartilhamento de dados
        </h2>
        <ul className="mt-2 list-disc space-y-1 pl-5">
          <li>
            Os dados de contato das vagas ficam disponíveis publicamente no
            site após o usuário passar pela validação anti-bot.
          </li>
          <li>Não vendemos, alugamos ou comercializamos dados pessoais.</li>
          <li>
            Dados técnicos podem ser processados por prestadores de serviço
            necessários ao funcionamento do site (hospedagem e banco de
            dados).
          </li>
        </ul>

        <h2 className="mt-8 text-xl font-semibold text-fg">
          Como usamos Facebook e Instagram
        </h2>
        <p className="mt-2">
          Somente o administrador conecta as redes sociais do EmpregaNoix.
          Ele autoriza o acesso na Meta e escolhe uma Página do Facebook.
          Usamos as permissões para listar as Páginas que ele administra,
          consultar informações da Página selecionada, identificar a conta
          profissional do Instagram vinculada e publicar vagas nesses canais.
        </p>
        <p className="mt-2">
          Recebemos da Meta o nome e o identificador da Página, o identificador
          e o nome de usuário da conta do Instagram vinculada, quando disponíveis,
          e uma credencial de acesso (token). Guardamos o token da Página
          criptografado no servidor. Registramos o estado da conexão e, para
          acompanhar cada envio, o status e os identificadores da publicação.
        </p>
        <p className="mt-2">
          Para divulgar uma vaga no Facebook, enviamos à Meta o texto preparado
          para a Página e o link da vaga. No Instagram, enviamos a legenda e um
          endereço público de onde a Meta pode carregar a imagem do card.
          A divulgação usa as contas administradas pelo EmpregaNoix. O uso de
          dados pela própria Meta está descrito em sua{" "}
          <a href="https://www.facebook.com/privacy/policy/" className="text-accent-soft underline">
            Política de Privacidade
          </a>.
        </p>

        <h2 className="mt-8 text-xl font-semibold text-fg">
          7. Transferência internacional de dados
        </h2>
        <p className="mt-2">
          O site utiliza serviços de infraestrutura localizados fora do Brasil
          (atualmente Vercel e Neon). Dessa forma, dados técnicos de navegação
          e os dados das vagas podem ser processados em servidores localizados
          no exterior. Adotamos medidas para que esse tratamento ocorra de
          forma segura.
        </p>

        <h2 className="mt-8 text-xl font-semibold text-fg">
          8. Cookies e Google Analytics (Consent Mode v2)
        </h2>
        <p className="mt-2">
          O EmpregaNoix utiliza o <strong>Google Tag Manager (GTM)</strong> e o{" "}
          <strong>Google Analytics 4 (GA4)</strong> configurados estritamente sob
          o modelo <strong>Google Consent Mode v2 (Basic)</strong>. Antes da sua
          decisão explícita, nenhum script de rastreamento é carregado e todos os
          sinais de armazenamento (<code>analytics_storage</code>,{" "}
          <code>ad_storage</code>, <code>ad_user_data</code> e{" "}
          <code>ad_personalization</code>) permanecem bloqueados como{" "}
          <code>denied</code>.
        </p>
        <p className="mt-2">
          Mesmo após o aceite, os sinais publicitários permanecem permanentemente
          desativados. A medição é puramente agregada para entendermos o uso da
          plataforma — não coletamos dados pessoais identificáveis (PII), não
          exibimos anúncios e não realizamos rastreamento comportamental entre
          sites.
        </p>
        <p className="mt-2">
          Caso você rejeite ou revogue o consentimento, todas as funcionalidades do
          EmpregaNoix (busca de vagas, filtros, listagem, visualização do contato
          com validação anti-bot e assistente/chatbot) continuam funcionando 100%
          normalmente, sem qualquer limitação ou degradação.
        </p>

        <div className="mt-4 rounded-md border border-line bg-surface p-4">
          <h3 className="text-base font-semibold text-fg">
            Configurações de Consentimento e Cookies
          </h3>
          <p className="mt-1 text-sm text-fg-muted">
            Você pode revisar ou revogar sua escolha de cookies de analytics a
            qualquer momento:
          </p>
          <CookiePreferencesButton
            label="Gerenciar preferências de cookies"
            className="mt-4 inline-flex min-h-11 items-center justify-center rounded-md border border-line-strong bg-surface px-4 py-2 text-sm font-semibold text-fg hover:border-accent-soft hover:bg-line transition-colors cursor-pointer"
          />
        </div>

        <h2 className="mt-8 text-xl font-semibold text-fg">
          9. Retenção dos dados
        </h2>
        <ul className="mt-2 list-disc space-y-1 pl-5">
          <li>
            <strong>Vagas no site</strong>: permanecem publicadas por 14 dias contados
            da data de publicação. Após esse período, são excluídas de forma
            definitiva (hard delete).
          </li>
          <li>
            Ao desconectar a integração no painel, o EmpregaNoix exclui o
            registro da conta conectada, o token da Página e as seleções de
            Página pendentes. O administrador também pode revogar a autorização
            nas configurações da Meta. Publicações já enviadas podem continuar
            visíveis nas redes após a desconexão ou a expiração da vaga no site.
          </li>
          <li>
            <strong>Dados de navegação e logs técnicos</strong>: mantidos pelo
            tempo necessário para segurança e funcionamento do site.
          </li>
          <li>
            Não armazenamos dados de candidatura, pois essa funcionalidade
            ainda não existe.
          </li>
        </ul>

        <h2 className="mt-8 text-xl font-semibold text-fg">
          10. Direitos do titular
        </h2>
        <p className="mt-2">
          Nos termos da Lei Geral de Proteção de Dados (LGPD), você pode
          solicitar:
        </p>
        <ul className="mt-2 list-disc space-y-1 pl-5">
          <li>Confirmação da existência de tratamento;</li>
          <li>Acesso aos dados;</li>
          <li>Correção de dados incompletos ou desatualizados;</li>
          <li>Eliminação dos dados;</li>
          <li>Portabilidade (quando aplicável);</li>
          <li>Informação sobre compartilhamento;</li>
          <li>Revogação de consentimento;</li>
          <li>Oposição ao tratamento.</li>
        </ul>
        <p className="mt-2">
          Para exercer esses direitos, envie um e-mail para:{" "}
          <strong>empreganoix@outlook.com</strong>
        </p>

        <h3 id="exclusao-de-dados" className="mt-6 scroll-mt-20 text-lg font-semibold">
          Como solicitar a exclusão de dados do Facebook ou Instagram
        </h3>
        <p className="mt-2">
          Escreva para{" "}
          <a href="mailto:empreganoix@outlook.com" className="text-accent-soft underline">
            empreganoix@outlook.com
          </a>{" "}
          com o assunto “Exclusão de dados Meta”. Indique a Página, o perfil
          ou o link da publicação e quais dados deseja excluir. Basta informar
          o necessário para localizar o registro, sem enviar senhas ou tokens.
          Se seus dados aparecem em uma vaga divulgada nas redes, você também
          pode usar esse canal para pedir a remoção da postagem. A administração
          poderá confirmar sua relação com os dados e responderá por e-mail.
        </p>

        <h2 className="mt-8 text-xl font-semibold text-fg">11. Segurança</h2>
        <p className="mt-2">
          Adotamos medidas técnicas e organizacionais razoáveis para proteger
          os dados contra acessos não autorizados, perda, alteração ou
          qualquer forma de tratamento inadequado.
        </p>

        <h2 className="mt-8 text-xl font-semibold text-fg">
          12. Alterações desta Política
        </h2>
        <p className="mt-2">
          Esta Política de Privacidade poderá ser atualizada periodicamente. A
          versão mais recente estará sempre disponível nesta página, com a
          data da última atualização.
        </p>

        <h2 className="mt-8 text-xl font-semibold text-fg">13. Contato</h2>
        <p className="mt-2">
          Dúvidas sobre esta Política ou sobre o tratamento de dados pessoais
          podem ser enviadas para: <strong>empreganoix@outlook.com</strong>
        </p>

        <div className="mt-12 rounded-md border border-line bg-surface p-4 text-sm leading-relaxed text-fg-muted">
          <p>
            Somos apenas meio de divulgação. As vagas são obtidas de grupos
            públicos de WhatsApp e o contato é disponibilizado após validação
            anti-bot. Não armazenamos dados de candidatura e não nos
            responsabilizamos por interações entre candidatos e empresas.
          </p>
        </div>
        <p className="mt-4">
          <Link href="/termos-de-uso" className="text-accent-soft underline">Termos de Uso</Link>
        </p>
        <p className="mt-3 text-xs text-fg-muted/80">
          <Link
            href="/admin/login"
            className="transition-colors hover:text-fg-muted"
          >
            Acesso administrativo
          </Link>
        </p>
      </div>
    </article>
  );
}
