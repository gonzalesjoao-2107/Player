---
id: 3
type: story
title: "O Tech Lead e o Gestor ajustam metas, limites e preço do token"
parent: epic-fundacao-configuracoes-parametros
covers: [E01-REQ-15, E01-REQ-16, E01-REQ-17, E01-REQ-18, E01-REQ-19]
okrs: [OKR-1, OKR-2, OKR-3]
invariants: [INV-16]
context:
  - _bmad-output/initiative-moderniza-ai/arch-spine-moderniza-ai/arch-spine-moderniza-ai.md
  - docs/DECISIONS.md
  - docs/diagnostico-aws-e01.md
  - prototipo/index.html
after: [1]
refined: true
hitl: false
risk: low
---

# O Tech Lead e o Gestor ajustam metas, limites e preço do token

## Description

O Tech Lead e o Gestor alteram os limites de cobertura, as metas, os valores de custo e o preço do token pela tela Metas e limites. Cada mudança fica no histórico com autor, data, valor anterior e valor novo.

## Requirements

- **E01-REQ-15 (OKR-1) (OKR-2) (OKR-3) — Metas e limites:** WHEN o Tech Lead ou o Gestor salva um limite de cobertura ou uma meta, a plataforma shall guardar o valor como vigente.
- **E01-REQ-15 — Ordem das faixas:** IF o mínimo, o bom e o excelente de uma meta não crescem, THEN a plataforma shall recusar o valor.
- **E01-REQ-16 — Outros parâmetros:** WHEN o Tech Lead ou o Gestor salva o limite de aplicações por banco ou o valor do relatório, a plataforma shall guardá-lo.
- **E01-REQ-16 — Mínimo de aplicações:** IF o limite de aplicações por banco é menor que 2, THEN a plataforma shall recusar o valor.
- **E01-REQ-17 — Histórico de parâmetros:** WHEN um parâmetro muda, a plataforma shall registrar quem mudou, quando, o valor anterior e o novo.
- **E01-REQ-17 — Sem mudança:** IF o valor enviado é igual ao vigente, THEN a plataforma shall manter a versão atual sem novo registro.
- **E01-REQ-18 — Valor inválido:** IF o valor de um parâmetro é inválido, THEN a plataforma shall recusá-lo e manter o valor vigente.
- **E01-REQ-18 — Versão desatualizada:** IF a versão enviada não é a vigente, THEN a plataforma shall responder 409 e manter o valor vigente.
- **E01-REQ-19 — Custo da IA:** WHEN o Tech Lead ou o Gestor salva o preço por mil tokens ou o câmbio, a plataforma shall guardar o valor.
- **E01-REQ-19 — Câmbio exigido:** IF há preço de modelo e não há câmbio, THEN a plataforma shall recusar o salvamento.
- **E01-REQ-19 — Modelo repetido:** IF a tabela de preços repete um modelo, THEN a plataforma shall recusar o salvamento.

## Invariants & Boundaries

- Binding invariants: `INV-16` (parâmetros editados só pelo Tech Lead e pelo Gestor)
- Must not change: os agentes e a AWS da 1.2; o login da 1.1.
- Fora do escopo: aplicar os limites e os preços numa execução, e registrar o consumo por execução, são do E02. Aqui a plataforma só guarda e expõe o valor vigente. O Arquiteto não edita.

## Verification

| Case / ID | Input / Condition | Expected Observable Output | Check Method |
| --- | --- | --- | --- |
| E01-REQ-15 | Gestor muda o mínimo das regras de 95 para 96 | Valor vigente 96, nova versão | Teste automatizado da API |
| E01-REQ-15 | Mínimo 100, com bom 98 | 422 e o valor vigente fica | Teste automatizado da API |
| E01-REQ-16 | Aplicações por banco 1 | 422 e o valor vigente fica | Teste automatizado da API |
| E01-REQ-17 | Duas mudanças por autores diferentes | Histórico com autor, data, anterior e novo, da mais recente à mais antiga | Teste automatizado da API |
| E01-REQ-17 | Salvar o mesmo valor | Mesma versão, sem registro novo | Teste automatizado da API |
| E01-REQ-18 | Versão antiga; valor fora da faixa | 409; 422; valor vigente intacto | Teste automatizado da API |
| E01-REQ-19 | Preço sem câmbio; modelo repetido; preço com câmbio | 422; 422; salvo | Teste automatizado da API |
| INV-16 | Arquiteto tenta editar ou ler o histórico | 403 e nada muda | Teste automatizado da API |

Verify: O Gestor muda o limite de cobertura das regras de 95% para 96% pela tela; o histórico mostra o Gestor, a data, 95 como anterior e 96 como novo; um valor inválido é recusado; o Arquiteto não consegue editar.

## References

- parent — _bmad-output/initiative-moderniza-ai/tickets/epic-fundacao-configuracoes-parametros/epic-fundacao-configuracoes-parametros.md, section Requirements
- architecture — _bmad-output/initiative-moderniza-ai/arch-spine-moderniza-ai/arch-spine-moderniza-ai.md (AD-8, AD-11)
- decisions — docs/DECISIONS.md, seções Concorrência, Revisão e Valores iniciais
- ux — prototipo/index.html, tela Metas e limites

## Notes

- Decision: 2026-12-15, o E01 guarda e expõe o valor vigente; o E02 aplica os limites e os preços numa execução (docs/DECISIONS.md).
- Assumption: os valores iniciais seguem o PRD: regras 95/98/100, unitários 90/93/95, ponta a ponta 90/95/100, relatório em R$ 200. Confirmar com o dono do produto.
- Assumption: o preço é em USD por mil tokens, com entrada e saída separadas, convertido pelo câmbio em R$.
- Assumption: o código já implementado vale como ponto de partida; a revisão do build valida cada linha acima contra ele.
