import { call, ApiError } from "./api";
import type { Lang } from "./i18n";

export const agentKeys = ["discovery", "coding", "testing", "infra"] as const;
export type AgentKey = typeof agentKeys[number];
export type Section = AgentKey | "aws" | "parameters";
export type Revision<T> = { value: T; version: number; author?: string; created_at?: string };
export type Aws = {
  profile: string; role_arn: string; region: string; account_id: string;
  max_cycles: number; human_approvals: boolean;
};
export type Agent = {
  name: string; description: string; model_id: string; region: string | null; system_prompt: string;
  temperature: number | null; top_p: number | null; max_tokens: number;
  token_limit: number; cost_limit_brl: string; tools: string[];
  guardrail_id: string; guardrail_version: string; knowledge_base_id: string;
};
export type AgentRevision = Revision<Agent | null> & {
  defaults: Pick<Agent, "name" | "description" | "system_prompt" | "tools">;
};
export type Price = { model_id: string; input_usd: string; output_usd: string };
export type Target = { minimum: number; good: number; excellent: number };
export type Parameters = {
  rules: Target; unit: Target; e2e: Target; shared_db_apps: number;
  report_brl: string; usd_brl: string | null; prices: Price[];
};
export type Change = Revision<Parameters> & { previous: Parameters };
export type Configuration = {
  aws?: Revision<Aws | null>; agents?: Record<AgentKey, AgentRevision>; parameters: Revision<Parameters>;
};
type Option = { id: string; name: string };
export type Catalog = { models: (Option & {direct: boolean})[]; profiles: Option[] };
export type Probe = { response: string; latency_ms: number; input_tokens: number | null; output_tokens: number | null };

export const settings = {
  get: () => call<Configuration>("/settings"),
  put: <T,>(section: Section, version: number, value: T, csrf: string) => {
    const path = section === "aws" || section === "parameters" ? section : "agents/" + section;
    return call<Revision<T>>(`/settings/${path}?version=${version}`, {method:"PUT", body:JSON.stringify(value)}, csrf);
  },
  models: (version: number, region: string) => call<Catalog>(
    `/settings/models?aws_version=${version}` + (region ? "&region=" + encodeURIComponent(region) : "")),
  probe: (key: AgentKey, version: number, aws: number, csrf: string) =>
    call<Probe>(`/settings/agents/${key}/test?version=${version}&aws_version=${aws}`, {method:"POST"}, csrf),
  history: (before?: number) => call<Change[]>("/settings/parameters/history" + (before ? "?before=" + before : "")),
};

export const labels = {
  aws: ["Conexão AWS", "AWS connection"], parameters: ["Metas e limites", "Targets and limits"],
  discovery: ["Descoberta", "Discovery"], coding: ["Codificação", "Coding"],
  testing: ["Testes", "Testing"], infra: ["Infraestrutura", "Infrastructure"],
  rules: ["Regras de negócio", "Business rules"], unit: ["Testes unitários", "Unit tests"],
  e2e: ["Jornadas E2E", "E2E journeys"], minimum: ["Piso", "Floor"], good: ["Bom", "Good"],
  excellent: ["Excelente", "Excellent"], shared_db_apps: ["Aplicações por banco", "Apps per database"],
  report_brl: ["Relatório de custo (R$)", "Cost report (BRL)"], usd_brl: ["Câmbio USD/BRL", "USD/BRL rate"],
  read_source: ["Ler código", "Read code"], read_evidence: ["Ler evidências", "Read evidence"],
  write_code: ["Escrever código", "Write code"], sandbox: ["Comandos isolados", "Sandbox commands"],
  write_tests: ["Escrever testes", "Write tests"], run_tests: ["Executar testes", "Run tests"],
  write_iac: ["Gerar Terraform", "Generate Terraform"],
} satisfies Record<string, [string, string]>;

export type Translate = (pt: string, en: string) => string;
export function translate(lang: Lang): Translate {
  return (pt, en) => lang === "pt" ? pt : en;
}

const errors: Record<string, [string, string]> = {
  credentials: ["Verifique o perfil e renove o login AWS do servidor.", "Check the profile and renew the server AWS login."],
  region: ["Região indisponível para o Bedrock.", "Bedrock is unavailable in this region."],
  account: ["A conta configurada difere da identidade AWS ativa.", "Configured account differs from the active AWS identity."],
  access: ["Sem permissão para o papel ou catálogo AWS.", "Access denied to the AWS role or catalog."],
  model_access: ["Acesso negado ao modelo. Verifique as permissões de inferência.", "Model access denied. Check inference permissions."],
  model: ["Verifique o modelo, perfil de inferência e guardrail nesta região.", "Check the model, inference profile and guardrail for this region."],
  quota: ["Cota da AWS atingida. Tente mais tarde.", "AWS quota reached. Try later."],
  connection: ["Falha de conexão com a AWS. Confira a rede e a região.", "AWS connection failed. Check the network and region."],
  empty_response: ["O modelo não devolveu texto.", "The model returned no text."],
  blocked: ["Resposta bloqueada pelos controles de conteúdo.", "Content controls blocked the response."],
  stale: ["Os dados mudaram. Recarregue a página antes de continuar.", "The data changed. Reload this page before continuing."],
  configure_aws: ["Salve a conexão AWS primeiro.", "Save your AWS connection first."],
  aws_error: ["A AWS recusou ou não concluiu o pedido. Tente novamente ou verifique o console.", "AWS refused or could not complete the request. Try again or check the console."],
  role_account_mismatch: ["O papel IAM pertence a outra conta AWS.", "The IAM role belongs to a different AWS account."],
  token_limit: ["A saída por chamada não pode passar dos tokens por execução.", "Output per call cannot exceed tokens per run."],
  guardrail_pair: ["Informe o ID e a versão do guardrail, ou deixe os dois em branco.", "Provide both guardrail ID and version, or leave both empty."],
  threshold_order: ["Os níveis precisam crescer: piso, bom, excelente.", "Levels must increase: floor, good, excellent."],
  missing_exchange: ["Informe o câmbio USD/BRL para usar a tabela de preços.", "Enter the USD/BRL rate to use the price table."],
  duplicate_model: ["Há modelos repetidos na tabela de preços.", "The price table has duplicate models."],
  tools: ["Ferramenta não permitida para este agente.", "Tool not allowed for this agent."],
  invalid: ["Confira os campos, limites e valores informados.", "Check fields, limits and values."],
  configure_agent: ["Salve a configuração do agente de Descoberta primeiro.", "Save the Discovery agent configuration first."],
  no_source: ["Leia o legado antes de rodar a Descoberta.", "Read the legacy source before running Discovery."],
  not_allowed: ["Esta ação não vale para o estado atual do projeto.", "This action does not apply to the project's current state."],
  running: ["A Descoberta está em andamento.", "Discovery is running."],
  zip_corrupt: ["O arquivo .zip está corrompido ou não é um .zip.", "The .zip file is corrupt or not a .zip."],
  zip_unsafe: ["O .zip tem caminhos ou links inseguros.", "The .zip has unsafe paths or links."],
  zip_too_large: ["O .zip passa do tamanho máximo.", "The .zip exceeds the maximum size."],
  git_auth: ["O repositório recusou a credencial.", "The repository rejected the credential."],
  git_not_found: ["Repositório não encontrado.", "Repository not found."],
  git_branch: ["Branch não encontrada.", "Branch not found."],
  git_failed: ["Não foi possível clonar o repositório.", "Could not clone the repository."],
  git_unavailable: ["O git não respondeu a tempo ou não está disponível no servidor.", "Git did not respond in time or is unavailable on the server."],
  repo_url_invalid: ["Use uma URL https de repositório.", "Use an https repository URL."],
  secret_key_missing: ["O servidor não tem MODERNIZA_SECRET_KEY para cifrar o token.", "The server has no MODERNIZA_SECRET_KEY to encrypt the token."],
  secret_key_invalid: ["A chave de cifra do servidor é inválida.", "The server encryption key is invalid."],
  limit_tokens: ["Interrompida: o limite de tokens do agente foi atingido.", "Stopped: the agent token limit was reached."],
  limit_cost: ["Interrompida: o limite de custo do agente foi atingido.", "Stopped: the agent cost limit was reached."],
  output_truncated: ["A resposta do modelo foi cortada; aumente o máximo de tokens por chamada.", "The model output was cut off; raise max tokens per call."],
  no_source_files: ["Nenhum arquivo do legado coube no contexto; aumente o limite de tokens do agente.", "No legacy file fit the context; raise the agent token limit."],
  empty_output: ["O modelo devolveu um documento vazio.", "The model returned an empty document."],
  queue_unavailable: ["A fila de tarefas está indisponível. Tente de novo em instantes.", "The task queue is unavailable. Try again shortly."],
  internal: ["Falha interna na Descoberta.", "Internal Discovery failure."],
  evidence_columns: ["O CSV não tem as colunas esperadas", "The CSV does not have the expected columns"],
  evidence_too_large: ["O CSV passa do tamanho máximo.", "The CSV exceeds the maximum size."],
  evidence_empty: ["O CSV não tem linhas de dados.", "The CSV has no data rows."],
  evidence_count: ["QtdExecucoes precisa ser um inteiro, a partir de zero, na linha", "QtdExecucoes must be a whole number, zero or more, on line"],
  evidence_encoding: ["O CSV não está em UTF-8 nem em UTF-16.", "The CSV is not UTF-8 or UTF-16."],
  strategy_not_offered: ["O mapa tem menos aplicações que o limite; a escolha do banco não se aplica.", "The map has fewer applications than the limit; the database choice does not apply."],
  strategy_unchanged: ["A escolha e a justificativa são as mesmas já registradas. Mude uma delas ou rejeite a Descoberta com um comentário.", "The choice and reason are the ones already recorded. Change one, or reject Discovery with a comment."],
  no_strategy: ["Registre a escolha antes de confirmar.", "Record the choice before confirming."],
  evidence_format: ["O CSV está malformado ou tem uma célula grande demais na linha", "The CSV is malformed or has a cell that is too large on line"],
};

export function errorMessage(error: unknown, tr: Translate) {
  if (error instanceof ApiError) {
    if (error.status === 401) return tr("A sessão expirou. Entre novamente.", "Session expired. Sign in again.");
    const text = errors[error.code];
    if (text) return tr(...text) + (error.detail ? ": " + error.detail : error.field ? " (" + error.field + ")" : "");
  }
  return tr("Não foi possível concluir a operação.", "Could not complete the operation.");
}
