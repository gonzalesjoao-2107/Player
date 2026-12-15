import { createHash, randomUUID } from "node:crypto";
import { execFileSync } from "node:child_process";
import { existsSync, mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { fileURLToPath } from "node:url";

const dir = fileURLToPath(new URL(".", import.meta.url));
const revision = "f3c52bc5ff4edf540c713a60744caac4bd2881c1";
const repo = "gonzalesjoao-2107/locadora";
const prefix = "Gerenciamento de Filmes de Locadora/";
const hashes = {
  "Program.cs": "f302575b798f4bfe359dce16ba3465547b32b1fad69282adc35177efa2f0157b",
  "Utils.cs": "915ffa12a8ff0cb570494fab2f608104c805e024043fcdf86d2942868dd8ebe1",
  "FilmeControlador.cs": "8dd50de6af7d4dd3705e0169a2230737fde04c8e5530c1c1f36747aa2ac0c576",
  "FilmeDAO.cs": "6a799b08fbb4b1b24a341021a720ac7bd4d381d308be06a605a6d4bf2bcfbe6d",
  "filmes.sql": "c74b71826031e436af2dcf5eafd899daea7969b0cd13c7ef62e58fc376908af9",
};
const local = process.argv.find(a => a.startsWith("--fonte="))?.slice(8);
const sql = "Comandos de criação do Banco de dados.txt";
const digest = buffer => createHash("sha256").update(buffer).digest("hex");
const target = join(dir, "fonte");
mkdirSync(target, {recursive:true});
let tree;
function getSource(name) {
  const original = name === "filmes.sql" ? sql : prefix + name;
  if (local) {
    const path = join(local, original);
    return readFileSync(existsSync(path) ? path : join(local, name));
  }
  const github = endpoint => JSON.parse(execFileSync("gh", ["api", "repos/" + repo + "/git/" + endpoint], {encoding:"utf8"}));
  tree ??= github("trees/" + revision + "?recursive=1").tree;
  const file = tree.find(entry => entry.path === original && entry.type === "blob");
  if (!file) throw Error("Arquivo ausente na revisão: " + name);
  return Buffer.from(github("blobs/" + file.sha).content, "base64");
}
for (const [name, hash] of Object.entries(hashes)) {
  const path = join(target, name);
  if (existsSync(path) && digest(readFileSync(path)) === hash) continue;
  const data = getSource(name);
  if (digest(data) !== hash) throw Error("Arquivo diferente da revisão do piloto: " + name);
  writeFileSync(path, data);
}
console.log("5 arquivos verificados na revisão " + revision);
const project = "locadora-" + randomUUID().slice(0, 8);
const env = {...process.env, LOCADORA_TEST_PASSWORD: randomUUID()};
function compose(...args) {
  execFileSync("docker", ["compose", "-f", "compose.yaml", "-p", project, ...args],
    {cwd:dir, env, stdio:"inherit", windowsHide:true});
}
compose("config", "--quiet");
if (!process.argv.includes("--preparar")) {
  compose("build", "console");
  try {
    compose("up", "-d", "--wait", "--wait-timeout", "140", "mysql");
    compose("run", "--rm", "-T", "--no-deps", "--entrypoint", "sh", "console", "teste.sh");
  } finally {
    // Somente o projeto efêmero desta execução, sem acesso aos volumes da plataforma.
    compose("down", "--timeout", "10");
  }
}
