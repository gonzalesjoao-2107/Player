---
title: "Plano do protótipo — Moderniza.AI"
template: prototype-plan
version: 1.3.0
status: final
created: "2026-12-08"
updated: "2026-12-08"
sources:
  - "C:/Source/Player_/regras de modernização"
  - "C:/Source/Player_/Instruções"
---

# Plano do protótipo — Moderniza.AI

## Ask and goal

Construir um protótipo executável antes do MVP para provar que um usuário consegue iniciar a modernização de uma aplicação legada e acompanhar um fluxo demonstrável das três etapas.

O protótipo deve responder:

- O usuário entende como enviar o legado e revisar a Descoberta?
- Uma execução das três etapas parece coerente, rastreável e útil?
- Os pontos de aprovação humana impedem avanço indevido?

O indicador de encerramento será positivo se o usuário concluir o fluxo de demonstração, visualizar arquitetura e histórias geradas, revisar um resultado de testes e reconhecer o plano de deploy como uma etapa controlada por aprovação.

Resultado que faria abandonar o conceito: o usuário não consegue distinguir valor entre as etapas, não entende o plano de modernização ou considera o fluxo excessivamente técnico sem controle claro.

## Timebox

Uma iteração curta de implementação é suficiente para validar valor e UX.

O protótipo pode parar quando os fluxos centrais estiverem utilizáveis localmente.
Se o timebox terminar antes da integração real com AWS ou sandbox Docker, manter os pontos técnicos como serviços simulados claramente identificados.

## Where to build

No repositório existente em `C:\Source\Player_`.

[ASSUMPTION: a branch para desenvolvimento será decidida antes da execução; o plano não cria ou muda branch.]

## Platform and technology

Usar uma stack web local próxima da proposta do MVP:

- Frontend: Next.js, React, TypeScript e Tailwind.
- Backend: FastAPI em Python.
- Banco: PostgreSQL para o protótipo.
- Integrações AWS: inicialmente simuladas por uma implementação substituível.
- Infra local: Docker Compose.

O protótipo deve usar uma amostra de legado incluída no repositório.

## Existing ground truth

O repositório atual é um workspace vazio, com as regras de produto em dois arquivos:

- [regras de modernização](../../../regras de modernização)
- [Instruções do MVP](../../../Instruções)

Pontos que devem permanecer verdadeiros:

- O produto tem três etapas: Descoberta, Construção e Testes, e Infraestrutura e Deploy.
- A Descoberta produz documentação de arquitetura e histórias rastreáveis.
- A passagem entre etapas exige aprovação humana.
- A modernização pode escolher PostgreSQL ou DynamoDB de acordo com os padrões de acesso e o volume.
- Nenhuma credencial AWS pode ser armazenada em texto puro ou exposta.
- Deploy real exige confirmação explícita do usuário.

## Options to compare

| Opção | O que demonstra | Quando escolher |
|---|---|---|
| Fluxo horizontal completo com serviços simulados | Navegação, estados, aprovação, artefatos e feedback em tempo real | Preferida para validar a experiência antes de integrar agentes e AWS |
| Integração real da Etapa 1 com Bedrock | Qualidade da descoberta e geração dos documentos | Só após validar o fluxo básico e confirmar credenciais AWS |
| Construção automática completa no protótipo | Viabilidade técnica de geração e testes | Não usar como primeiro corte; aumenta custo e risco antes da validação |

[DECISION: iniciar com um fluxo horizontal completo e simulações substituíveis, em vez de implementar os quatro agentes e o deploy AWS no mesmo corte.]

## Look and feel

A interface deve permitir compreender o pipeline em uma tela única:

- Dashboard com projetos e estado atual.
- Formulário de novo projeto com repositório, volumetria e opções básicas.
- Linha do tempo das três etapas com estados claros.
- Visualizador de arquitetura em Mermaid.
- Editor Markdown para revisar os documentos da Descoberta.
- Botões de aprovar, rejeitar e retornar ao usuário.
- Painel de resultados de testes e custo acumulado.

O protótipo deve mostrar logs em tempo real simulados.

## Validation

Criar uma jornada demonstrável com dados fictícios:

1. O usuário cria um projeto a partir da amostra legada.
2. O usuário inicia a Descoberta.
3. O protótipo mostra progresso e gera arquitetura, histórias e plano de migração.
4. O usuário edita e aprova os artefatos.
5. O protótipo avança pela Construção, Testes e preparação de IaC.
6. O usuário confirma o ponto de deploy.
7. O protótipo apresenta URL simulada, relatório de testes e opção de destruir ambiente.

Critérios de aceite do protótipo:

- A jornada completa pode ser executada por uma pessoa sem editar código.
- Os estados persistem ao atualizar a página.
- Um artefato pode ser aprovado ou rejeitado com comentário.
- Falha proposital de teste suspende o fluxo até intervenção humana.
- Nenhum deploy real é executado.

[ASSUMPTION: Playwright pode validar a jornada principal e os estados críticos.]

## Decisions

- **D-01 — Corte do protótipo:** implementar o fluxo da interface e o orquestrador visual antes dos agentes reais.
- **D-02 — AWS:** não usar recursos AWS no protótipo inicial.
- **D-03 — Banco:** usar PostgreSQL como persistência da plataforma.
- **D-04 — Aprovação:** manter aprovação humana entre Descoberta e etapas seguintes.
- **D-05 — Amostra legada:** adicionar `samples/` com uma aplicação CRUD simples para demonstração.

## Build

Este documento descreve um protótipo, não a implementação definitiva do MVP.

O trabalho pode ser executado autonomamente por `bmad-build-auto` após confirmação do usuário.

O protótipo pode falsificar ou omitir:

- respostas reais dos agentes Bedrock;
- análise real de repositórios externos;
- geração real da aplicação moderna;
- execução real de Docker e testes da aplicação gerada;
- síntese, deploy e destruição reais na AWS.

Essas partes devem ter interfaces substituíveis e estados visíveis, não serem chamadas fora do ambiente local.

Profundidade de revisão sugerida: `quick`, pois o protótipo não é software de produção.

## Outcome

Será preenchido após executar o protótipo.

O resultado deve registrar se o fluxo foi provado, reprovado ou condicionado, além da decisão de manter, descartar ou elevar o protótipo ao MVP.

## Assumptions

- A implementação inicial pode usar dados simulados em vez de Bedrock, Docker, AWS ou agentes reais.
- O protótipo pode usar PostgreSQL como banco da plataforma sem decidir o banco da aplicação legada.
- A amostra legada pode ser criada no repositório como uma aplicação CRUD simples.
