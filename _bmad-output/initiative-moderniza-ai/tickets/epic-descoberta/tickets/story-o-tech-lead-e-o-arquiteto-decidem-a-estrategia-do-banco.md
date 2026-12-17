---
id: 3
type: story
title: "O Tech Lead e o Arquiteto decidem a estratégia do banco"
parent: epic-descoberta
covers: [E04-REQ-13, E04-REQ-14, E04-REQ-15]
okrs: [OKR-4]
invariants: [INV-14, INV-21, INV-22, INV-23]
context:
  - _bmad-output/initiative-moderniza-ai/arch-spine-moderniza-ai/arch-spine-moderniza-ai.md
  - docs/DECISIONS.md
after: [2]
refined: true
hitl: true
risk: medium
---

# O Tech Lead e o Arquiteto decidem a estratégia do banco

## Description

Quando o mapa tem aplicações em número igual ou maior que o limite, a Descoberta apresenta a escolha entre manter o banco e migrá-lo. O Tech Lead ou o Arquiteto registra a escolha com a justificativa e os dois a confirmam. Manter registra cada aplicação e o banco que ela usa. Migrar acrescenta ao plano a adaptação e a prioridade das aplicações satélites. A aprovação em dupla da Descoberta é do E03; esta história só registra a escolha e as confirmações.

## Requirements

- **E04-REQ-13 (INV-21) — Escolha de estratégia:** WHEN o mapa tem tantas aplicações quanto o limite `shared_db_apps` ou mais, a Descoberta shall apresentar a escolha entre manter o banco e migrá-lo.
- **E04-REQ-13 — O que conta:** A plataforma shall contar como aplicação cada consumidor do mapa, confirmado ou suposição, e não contar integração.
- **E04-REQ-13 — Abaixo do limite:** IF o mapa tem menos aplicações que o limite, THEN a plataforma shall não apresentar a escolha de estratégia.
- **E04-REQ-13 — Registro da escolha:** WHEN o Tech Lead ou o Arquiteto escolhe manter ou migrar, a plataforma shall gravar a escolha, a justificativa, o autor e a data.
- **E04-REQ-13 (INV-22) — Confirmação:** WHEN o Tech Lead e o Arquiteto confirmam a escolha, a plataforma shall gravar a confirmação de cada um, com a data.
- **E04-REQ-13 (INV-22) — Mudança de escolha:** WHEN alguém muda a escolha registrada, a plataforma shall apagar as confirmações anteriores.
- **E04-REQ-13 — Escolha com o papel certo:** IF um usuário que não é Tech Lead nem Arquiteto tenta escolher ou confirmar, THEN a plataforma shall recusar a ação.
- **E04-REQ-15 (INV-23) — Registro do banco mantido:** WHERE a escolha é manter o banco, a plataforma shall registrar cada aplicação do mapa e o banco que ela usa.
- **E04-REQ-15 — Banco desconhecido:** IF o banco de uma aplicação não aparece na evidência, THEN a plataforma shall registrá-lo como "não informado".
- **E04-REQ-15 — Sem chamar o modelo:** WHERE a escolha é manter o banco, a plataforma shall gravar o registro sem chamar o modelo.
- **E04-REQ-14 (INV-14) — Plano das satélites:** WHERE a escolha é migrar o banco, a Descoberta shall acrescentar a ARQUITETURA.md a adaptação e a prioridade de cada aplicação satélite.
- **E04-REQ-14 — Nova rodada:** WHEN o usuário escolhe migrar o banco, a plataforma shall rodar a Descoberta de novo com a escolha e a justificativa. A rodada não conta nos ciclos de correção.
- **E04-REQ-14 — Satélite omitida:** IF o plano gerado não cita uma aplicação satélite, THEN a plataforma shall acrescentá-la ao plano, marcada como acrescentada pela plataforma.
- **E04-REQ-14 — Prioridade:** WHERE o Tech Lead informou o porte da aplicação, o modelo shall considerá-lo, junto com as execuções do CSV, na prioridade sugerida.
- **E04-REQ-14 — Porte informado:** WHEN o Tech Lead informa o porte de um consumidor (pequeno, médio ou grande), a plataforma shall guardá-lo junto ao consumidor.
- **E04-REQ-13 — Versões:** WHEN a plataforma grava o registro ou o plano, ela shall guardar uma nova versão do artefato e manter a anterior.

## Invariants & Boundaries

- Binding invariants: `INV-14` (plano para as satélites), `INV-21` (escolha a partir do limite), `INV-22` (decisão humana confirmada pelos dois), `INV-23` (registro dos bancos mantidos).
- Must not change: a ingestão, as versões, a rejeição, o teto de tokens e custo da 4.1; o mapa, o resumo da evidência e a máscara da 4.2.
- Fora do escopo: bloquear a aprovação sem as duas confirmações e a dupla aprovação em si (E03); feature toggle de migração do banco (E05, AD-13); a migração de dados.
- Todas as chamadas ao modelo passam por `ModelProvider` (AD-3); os artefatos passam por `ArtifactStore`, com versão e hash (AD-10).

## Verification

| Case / ID | Input / Condition | Expected Observable Output | Check Method |
| --- | --- | --- | --- |
| E04-REQ-13 | Mapa com 2 aplicações e limite 2 | A escolha manter ou migrar aparece | Teste automatizado |
| E04-REQ-13 | Mapa com 1 aplicação e 3 integrações | A escolha não aparece | Teste automatizado |
| E04-REQ-13 | Mapa com 3 aplicações e limite 3 vindo do E01 | A escolha aparece; com limite 4, não aparece | Teste automatizado |
| E04-REQ-13 | Escolha migrar com justificativa pelo Arquiteto | Escolha, justificativa, autor e data gravados | Teste automatizado |
| INV-22 | Confirmação do Tech Lead e do Arquiteto; depois mudança da escolha | As duas confirmações gravadas; depois da mudança, nenhuma | Teste automatizado |
| E04-REQ-13 | Gestor tenta escolher e confirmar | Recusa em ambas | Teste automatizado |
| INV-23 | Escolha manter, 2 aplicações, uma só com banco na evidência | Registro com as duas; a outra com "não informado"; modelo não chamado | Teste automatizado, modelo simulado |
| INV-14 | Escolha migrar, 2 satélites, modelo simulado que cita só uma | Nova rodada com a escolha no prompt; a omitida acrescentada ao plano | Teste automatizado, modelo simulado |
| E04-REQ-14 | Satélite grande com poucas execuções e outra pequena com muitas | Porte e execuções chegam ao prompt; ciclos de correção não mudam | Teste automatizado sobre o prompt |

Verify: Com o `locadora` e o CSV de exemplo (5 consumidores), a escolha aparece; manter grava o registro sem chamar o modelo, e migrar roda uma nova rodada cujo ARQUITETURA.md lista cada satélite com adaptação e prioridade.

## References

- parent — _bmad-output/initiative-moderniza-ai/tickets/epic-descoberta/epic-descoberta.md, section Requirements
- prd — _bmad-output/initiative-moderniza-ai/prd-moderniza-ai/prd-moderniza-ai.md, section Epic map (E04) e INV-14, INV-21, INV-22, INV-23
- architecture — _bmad-output/initiative-moderniza-ai/arch-spine-moderniza-ai/arch-spine-moderniza-ai.md (AD-3, AD-10)
- decisions — docs/DECISIONS.md

## Notes

- Decision: 2026-12-17, só aplicação conta para o limite, confirmada ou suposição; integração não conta (decisão do dono do produto).
- Decision: 2026-12-17, um (Tech Lead ou Arquiteto) propõe a escolha com justificativa e os dois confirmam; mudar a escolha apaga as confirmações. O bloqueio da aprovação sem as duas confirmações é do E03 (decisão do dono do produto).
- Decision: 2026-12-17, a prioridade das satélites é sugerida pelo modelo com as execuções do CSV e o porte que o Tech Lead informar, e a pessoa edita no ARQUITETURA.md (decisão do dono do produto).
- Decision: 2026-12-17, escolher migrar dispara uma nova rodada do modelo com a escolha; manter grava o registro sem modelo (decisão do dono do produto).
- Assumption: 2026-12-17, a tabela de consumidores da 4.2 (informados e vindos da evidência) contém só aplicações, então a contagem sai dela; integrações do código ficam só no mapa escrito pelo modelo.
- Assumption: 2026-12-17, o porte se informa na mesma linha do consumidor (`nome | porte | nota`), com porte opcional entre pequeno, médio e grande; se o segundo campo não for um porte, ele continua sendo a nota, e as linhas da 4.2 seguem válidas.
- Assumption: 2026-12-17, o registro do banco mantido é um artefato próprio e somente leitura (versão e hash), gerado pela plataforma, como o EVIDENCIAS.md, e a escolha e as confirmações ficam em campos do projeto.
- Assumption: 2026-12-17, a escolha só pode mudar enquanto a Descoberta está concluída e não aprovada; depois da aprovação o E03 a trava.
- Assumption: 2026-12-17, o banco de cada aplicação vem da coluna de banco do CSV; consumidor informado sem evidência fica com banco "não informado".
- Open question: o legado pode usar mais de um banco; o registro lista um banco por aplicação, com vários bancos por aplicação listados juntos (dono: produto; antes do primeiro legado real com vários bancos).
- Risk: médio, porque a escolha errada vira um plano de migração. Sem dado pessoal novo.
