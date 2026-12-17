import { call, upload } from "./api";

export type DiscoveryRound = {
  id: number; round: number; status: string; comment: string; stop_reason: string;
  detail: { over_limit?: boolean; consumed?: { tokens: number; cost_brl: string | null }; limits?: { tokens: number; cost_brl: string } } | null;
  rules_total: number | null; rules_linked: number | null; skipped_files: string[];
  consumers_total: number | null; consumers_in_map: number | null; evidence_version: number | null;
  usage: { calls: number; input_tokens: number; output_tokens: number; cost_brl: string | null };
};
export type Project = {
  id: number; name: string; source_kind: "git" | "zip"; repo_url: string; branch: string; has_token: boolean;
  status: string; source_ready: boolean; correction_cycles: number; created_by: string;
  consumers: Consumer[]; evidence_period: string;
  evidence: { version: number; rows: number; executions: number; consumers: number; omitted: number } | null;
  discovery: DiscoveryRound | null; artifacts: { name: string; version: number; author: string }[];
  strategy: Strategy;
};
export type Strategy = {
  offered: boolean; limit: number; apps: number; choice: "keep" | "migrate" | null; reason: string;
  author: string | null; at: string | null; registry_version: number | null;
  confirmations: Partial<Record<"tech_lead" | "architect", { by: string; at: string }>>;
};
export type Size = "pequeno" | "medio" | "grande";
export type Consumer = { name: string; note: string; size?: Size };
export type ArtifactName = "ARQUITETURA.md" | "HISTORIAS.md" | "EVIDENCIAS.md" | "BANCOS-MANTIDOS.md";
export type Artifact = { name: ArtifactName; version: number; author: string; content: string };
export type NewProject = {
  name: string; source_kind: "git" | "zip"; repo_url: string; branch: string; token?: string;
  volumetry?: { transactions_per_second?: number; records: string; growth: string; query_patterns: string };
};

const base = (id: number) => `/projects/${id}`;

export const discovery = {
  list: () => call<Project[]>("/projects"),
  get: (id: number) => call<Project>(base(id)),
  create: (body: NewProject, csrf: string) =>
    call<Project>("/projects", { method: "POST", body: JSON.stringify(body) }, csrf),
  source: (project: Project, file: File | undefined, csrf: string) => project.source_kind === "zip" && file
    ? upload<Project>(`${base(project.id)}/source`, file, csrf)
    : call<Project>(`${base(project.id)}/source`, { method: "POST" }, csrf),
  inputs: (id: number, consumers: Consumer[], period: string, csrf: string) =>
    call<Project>(`${base(id)}/inputs`, { method: "PUT", body: JSON.stringify({ consumers, period }) }, csrf),
  evidence: (id: number, file: File, csrf: string) =>
    upload<Project>(`${base(id)}/evidence`, file, csrf, "text/csv"),
  strategy: (id: number, choice: "keep" | "migrate", reason: string, csrf: string) =>
    call<Project>(`${base(id)}/strategy`, { method: "PUT", body: JSON.stringify({ choice, reason }) }, csrf),
  confirm: (id: number, csrf: string) => call<Project>(`${base(id)}/strategy/confirm`, { method: "POST" }, csrf),
  run: (id: number, csrf: string) => call<Project>(`${base(id)}/discover`, { method: "POST" }, csrf),
  reject: (id: number, comment: string, csrf: string) =>
    call<Project>(`${base(id)}/reject`, { method: "POST", body: JSON.stringify({ comment }) }, csrf),
  artifact: (id: number, name: ArtifactName, version?: number) =>
    call<Artifact>(`${base(id)}/artifacts/${name}` + (version ? `?version=${version}` : "")),
  versions: (id: number, name: ArtifactName) =>
    call<{ version: number; author: string }[]>(`${base(id)}/artifacts/${name}/versions`),
  edit: (id: number, name: ArtifactName, content: string, baseVersion: number, csrf: string) =>
    call<{ version: number }>(`${base(id)}/artifacts/${name}`,
      { method: "PUT", body: JSON.stringify({ content, base_version: baseVersion }) }, csrf),
};

export const statusLabels: Record<string, [string, string]> = {
  created: ["Criado", "Created"], discovering: ["Descobrindo", "Discovering"],
  discovered: ["Descoberta pronta", "Discovery ready"], stopped: ["Interrompido", "Stopped"],
  failed: ["Falhou", "Failed"],
};
