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
  stale: ["A configuração mudou. Recarregue a página antes de continuar.", "Settings changed. Reload this page before continuing."],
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
};

export function errorMessage(error: unknown, tr: Translate) {
  if (error instanceof ApiError) {
    if (error.status === 401) return tr("A sessão expirou. Entre novamente.", "Session expired. Sign in again.");
    const text = errors[error.code];
    if (text) return tr(...text) + (error.field ? " (" + error.field + ")" : "");
  }
  return tr("Não foi possível concluir a operação.", "Could not complete the operation.");
}
