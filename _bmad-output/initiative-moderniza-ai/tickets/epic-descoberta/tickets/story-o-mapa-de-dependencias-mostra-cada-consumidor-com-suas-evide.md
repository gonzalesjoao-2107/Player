---
id: 2
type: story
title: "O mapa de dependências mostra cada consumidor com suas evidências"
parent: epic-descoberta
covers: [E04-REQ-08, E04-REQ-09, E04-REQ-10, E04-REQ-11, E04-REQ-12]
okrs: [OKR-4]
invariants: [INV-13, INV-27]
context:
  - _bmad-output/initiative-moderniza-ai/arch-spine-moderniza-ai/arch-spine-moderniza-ai.md
  - docs/DECISIONS.md
after: [1]
refined: true
hitl: true
risk: high
---

# O mapa de dependências mostra cada consumidor com suas evidências

## Description

O Tech Lead informa os consumidores que conhece e envia o CSV do SQL Profiler. A plataforma resume e mascara a evidência e a Descoberta lista cada integração e cada aplicação que usa o banco em ARQUITETURA.md, cada uma marcada como confirmada ou suposição.

## Requirements

- **E04-REQ-08 (OKR-4) — Mapa de dependências:** O Agente de Descoberta shall listar no mapa cada integração e cada aplicação que usa o banco, marcada como confirmada ou suposição.
- **E04-REQ-08 — Marca do consumidor:** A plataforma shall marcar como confirmado o consumidor que o Tech Lead informou ou que aparece no código e na evidência.
- **E04-REQ-08 — Consumidor só na evidência:** A plataforma shall marcar como suposição o consumidor que aparece apenas na evidência ou apenas no código.
- **E04-REQ-08 (OKR-4) — Medida do mapa:** WHEN a Descoberta termina, a plataforma shall registrar o total de consumidores informados e quantos aparecem no mapa.
- **E04-REQ-09 — Consumidores informados:** WHEN o Tech Lead informa os consumidores que conhece, a Descoberta shall incluí-los no mapa como confirmados.
- **E04-REQ-10 — Evidência do SQL Profiler:** WHEN o Tech Lead envia o CSV do SQL Profiler, a plataforma shall resumi-lo por consumidor e acrescentar o resultado ao mapa.
- **E04-REQ-10 — Resumo por consumidor:** A plataforma shall agregar o CSV por aplicação, host, login e banco, com a contagem de execuções.
- **E04-REQ-10 — Período da captura:** WHERE o Tech Lead informa o período da captura, a plataforma shall mostrar esse período junto ao resumo do mapa.
- **E04-REQ-10 — Arquivo não guardado:** A plataforma shall descartar o CSV depois de resumi-lo e guardar só o resumo mascarado, com versão e hash.
- **E04-REQ-11 — Arquivo inválido:** IF o CSV não tem as colunas esperadas, THEN a plataforma shall recusá-lo com o motivo e não enviar nada ao modelo.
- **E04-REQ-11 — Arquivo grande:** IF o CSV passa do tamanho máximo, THEN a plataforma shall recusá-lo com o motivo e não enviar nada ao modelo.
- **E04-REQ-12 — Dado pessoal:** WHEN a plataforma resume uma evidência, ela shall mascarar valores pessoais antes de enviar o resumo ao modelo.
- **E04-REQ-12 — Valores do SQL:** A plataforma shall trocar por marcador os textos entre aspas e os números dentro do comando resumido.
- **E04-REQ-12 — Padrões pessoais:** A plataforma shall trocar por marcador e-mail, CPF, CNPJ e telefone em qualquer coluna do CSV.
- **E04-REQ-12 — Colunas mantidas:** A plataforma shall manter sem máscara os valores de aplicação, host, login e banco que não casam com os padrões pessoais.
- **INV-27 — Quem consome:** O Agente de Descoberta shall usar o resumo da evidência para apontar quem consome a API e o banco.

## Invariants & Boundaries

- Binding invariants: `INV-13` (mapa com marca confirmado ou suposição), `INV-27` (evidências de uso).
- Must not change: a ingestão do legado, as versões dos artefatos, a rejeição e o teto simples de tokens e custo da 4.1.
- Fora do escopo: estratégia de banco e aplicações satélites (4.3); conexão direta ao Datadog e formato dos logs de acesso (fora do MVP); retomada e fila completa (E02).
- O modelo nunca recebe o arquivo bruto: só o resumo agregado e mascarado (AD-12), e a leitura do CSV é em fluxo, sem carregá-lo inteiro na memória.
- Todas as chamadas ao modelo passam pela interface `ModelProvider` (AD-3); os artefatos passam pela interface `ArtifactStore`, com versão e hash (AD-10).

## Verification

| Case / ID | Input / Condition | Expected Observable Output | Check Method |
| --- | --- | --- | --- |
| E04-REQ-08 | Legado de exemplo com uma integração no código e uma só na evidência | Cada uma no mapa; a do código e da evidência confirmada; a de um só lado suposição | Teste automatizado, modelo simulado |
| E04-REQ-08 (OKR-4) | 3 consumidores informados, um ausente do texto do modelo | Medida registra 3 informados e 2 no mapa | Teste automatizado |
| E04-REQ-09 | Consumidor informado que não está no código | Aparece no mapa como confirmado | Teste automatizado |
| E04-REQ-10 | CSV de exemplo com 2 aplicações e 3 logins | Resumo por aplicação, host, login e banco com contagens; período mostrado quando informado | Teste automatizado |
| E04-REQ-10 | CSV enviado | Nenhum arquivo bruto fica no armazenamento; fica o resumo, com versão e hash | Teste automatizado |
| E04-REQ-11 | CSV sem a coluna `QtdExecucoes`; CSV acima do tamanho máximo | Recusa com o motivo; modelo não chamado | Teste automatizado, modelo simulado |
| E04-REQ-12 | CSV com e-mail, CPF, telefone e `WHERE nome = 'Maria'` | Resumo enviado ao modelo só com marcadores no lugar desses valores | Teste automatizado sobre o prompt |
| INV-27 | CSV com um login de serviço | Login aparece no resumo e no mapa | Teste automatizado |

Verify: Com o CSV de exemplo do `locadora`, cada consumidor do CSV aparece no mapa com a marca certa, um CSV sem coluna é recusado com o motivo, e o prompt gravado de um CSV com e-mail e CPF não contém esses valores.

## References

- parent — _bmad-output/initiative-moderniza-ai/tickets/epic-descoberta/epic-descoberta.md, section Requirements
- architecture — _bmad-output/initiative-moderniza-ai/arch-spine-moderniza-ai/arch-spine-moderniza-ai.md (AD-3, AD-10, AD-12)
- decisions — docs/DECISIONS.md

## Notes

- Decision: 2026-12-16, a máscara cobre valores no SQL (textos entre aspas e números) e e-mail, CPF, CNPJ e telefone; aplicação, host, login e banco ficam legíveis para identificar o consumidor (decisão do dono do produto).
- Decision: 2026-12-16, o CSV bruto não é guardado; fica só o resumo mascarado (decisão do dono do produto).
- Decision: 2026-12-16, o período da captura é um campo opcional de texto livre na tela de envio; o formato do AD-12 não muda (decisão do dono do produto).
- Assumption: 2026-12-16, o tamanho máximo e a quantidade máxima de consumidores no resumo são configurações da plataforma com padrão de 20 MB e 200 consumidores, sem mudar os parâmetros do E01.
- Assumption: 2026-12-16, o CSV aceita UTF-8 (com ou sem BOM) e UTF-16, que é o que o SQL Server costuma exportar.
- Assumption: 2026-12-16, a evidência e os consumidores informados entram na próxima rodada da Descoberta, que o Tech Lead roda de novo; enviar o CSV não chama o modelo sozinho.
- Assumption: 2026-12-16, só o Tech Lead informa consumidores e envia o CSV; o Arquiteto e o Gestor veem.
- Risk: alto, porque dado pessoal pode chegar a um modelo externo se a máscara falhar. Check além dos critérios: teste com dados pessoais plantados em todas as colunas, lendo o prompt realmente enviado.
- Note: o AD-12 pede "contagem e período", mas o CSV definido não tem coluna de data. A Decision do período acima resolve; vale uma linha no AD-12 depois.
