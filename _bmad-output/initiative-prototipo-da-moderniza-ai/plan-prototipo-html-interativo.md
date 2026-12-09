---
title: "Protótipo HTML interativo Moderniza.AI"
type: feature
ticket: ""
created: "2026-12-09"
status: done
baseline_revision: "ca04bc9342a4a7682de4b9138d767737c48a3b89"
route: full
route_source: auto
risk: low
review: ""
review_source: ""
lenses_ran: []
review_loop_iteration: 0
followup_review_recommended: false
context:
  - "_bmad-output/initiative-prototipo-da-moderniza-ai/prototype-plan-prototipo-da-moderniza-ai/prototype-plan-prototipo-da-moderniza-ai.md"
  - "Instruções"
warnings: []
deferred: []
---

<intent-contract>

## Intent

**Problem:** O usuário esperava um protótipo visual para entender o produto, mas o trabalho anterior entregou apenas um plano, sem interface demonstrável.

**Approach:** Criar uma única página HTML, sem dependências externas, que simule o fluxo da Moderniza.AI com conteúdo de exemplo, navegação e ações clicáveis.

## Boundaries & Constraints

**Always:** A interface será em português do Brasil, com alternância para inglês (EN/PT) e tema claro/escuro. Aprovações, falhas e deploy simulado precisam ficar explícitos. Nenhuma integração real com AWS, repositórios ou execução de código será feita.

**Never:** Não criar backend, persistência de servidor, autenticação real, chamada Bedrock, infraestrutura ou deploy real. Não apresentar simulações como operações executadas.

## I/O & Edge-Case Matrix

| ID | Scenario | Input / State | Expected Output / Behavior | Error Handling |
|----|----------|--------------|---------------------------|----------------|
| P-01 | Abrir demonstração | Abrir `prototipo/index.html` localmente | Quadro kanban (3 estágios) e painel da execução aparecem sem rede ou servidor | Mostrar estado inicial funcional sem dependências externas |
| P-02 | Criar projeto | Nome, repositório de exemplo e stack | Nova execução aparece como cartão na coluna Descoberta e abre no painel lateral | Validar campos obrigatórios junto ao formulário |
| P-03 | Revisar descoberta | Artefatos de exemplo gerados | Usuário pode visualizar arquitetura, histórias e plano De → Para | Marcar conteúdo e agente como demonstração simulada |
| P-04 | Aprovar etapa | Projeto aguardando aprovação | Avança para a etapa seguinte e atualiza timeline | Não avançar quando rejeitado; solicitar comentário |
| P-05 | Falha de teste | Acionar demonstração de falha | Pipeline pausa e mostra alerta e ciclo de correção simulado | Não exibir conclusão enquanto a falha estiver pendente |
| P-06 | Confirmar deploy | Solicitar deploy simulado | Exibir confirmação explícita, URL fictícia e aviso de simulação | Cancelar não inicia deploy nem muda estado |
| P-07 | Atualizar a página | Estado alterado na sessão local | Restaurar projeto e estado salvos no navegador | Se armazenamento estiver indisponível, manter sessão funcional em memória |

</intent-contract>

## Code Map

- `README.md` -- repositório atualmente sem implementação; não substituir o README.
- `prototipo/index.html` -- nova página standalone com estrutura, estilos e interações locais.
- `_bmad-output/initiative-prototipo-da-moderniza-ai/prototype-plan-prototipo-da-moderniza-ai/prototype-plan-prototipo-da-moderniza-ai.md` -- escopo visual e comportamento aprovado.
- `Instruções` -- contexto do MVP e das três etapas; usar como fonte, sem editar.

## Tasks & Acceptance

**Execution:**
- [x] `prototipo/index.html` -- criar painel Moderniza.AI responsivo com dashboard, detalhe de projeto, timeline de três etapas e estados visualmente distintos -- entregar uma demonstração que abra diretamente em navegador.
- [x] `prototipo/index.html` -- implementar formulário de projeto, visualização/edição simples de artefatos, aprovar/rejeitar, falha simulada, confirmação de deploy e persistência local -- deixar a jornada clicável sem fingir integrações reais.

**Acceptance Criteria:**
- P-01: WHEN o usuário abre o arquivo local, o navegador shall renderizar a demonstração sem solicitar recursos externos.
- P-02: WHEN o usuário cria projeto com os campos obrigatórios, a interface shall mostrar o novo projeto e seus detalhes.
- P-03: WHEN o usuário abre Descoberta, a interface shall mostrar arquitetura Mermaid em SVG embutido, histórias e uma amostra De → Para editáveis.
- P-04: WHEN o usuário aprova Descoberta, a interface shall avançar a timeline; WHEN rejeita, shall manter o estado e registrar o comentário.
- P-05: WHEN o usuário aciona falha demonstrativa, a interface shall pausar o pipeline e mostrar alerta, causa fictícia e ação de retomar.
- P-06: WHEN o usuário confirma deploy demonstrativo, a interface shall exibir resultado fictício com aviso persistente de simulação; WHEN cancela, shall preservar o estado anterior.
- P-07: WHEN o usuário recarrega a página, a interface shall restaurar os dados locais disponíveis e manter a jornada utilizável.

## Implementation Notes

- 2026-12-09: Protótipo finalizado em `prototipo/index.html`. Corrigidos erro de sintaxe JS (linha solta e `)` faltando no handler da tabela De → Para), cinco typos de CSS, navegação "Projetos" sem handler, perda da aba ativa a cada ação, botão de falha demonstrativa invisível na etapa de Construção, pausa marcada na etapa errada da timeline, contagem de etapas concluídas e URL fictícia fixa.
- Verificação automática executada: sintaxe JS (`new Function`) e parser HTML OK.
- 2026-12-09: Reescrita para o layout kanban de tela única (ver Plan Change Log). Verificação automática: sintaxe JS OK, HTML parse OK, e todas as chaves de tradução usadas existem no dicionário EN.
- **Pendente:** checagens manuais em navegador (desktop/mobile, fluxo completo, ausência de requisições externas) ainda não foram executadas.

## Plan Change Log

- 2026-12-09: **Mudança de layout (pedido do usuário, a partir de duas telas de referência).** O dashboard + detalhe com abas foi substituído por uma tela única em kanban: colunas = estágios (Descoberta, Reconstrução, Deploy), cada uma com os agentes e artefatos no cabeçalho; execuções = cartões que mudam de coluna ao aprovar; painel lateral com as três etapas empilhadas (aprovar/rejeitar, falha, deploy) e log. Adicionados: alternância EN/PT, tema claro/escuro (ambos persistidos localmente), botão "Abrir →" nos cartões e bloco "Regras do pipeline". Critérios P-01..P-07 mantidos; "dashboard/timeline/abas" devem ser lidos como "quadro/painel lateral". Chave de persistência: `moderniza_ai_prototype_v3`.
- 2026-12-09: **Segunda revisão de layout.** (1) Nova tela inicial "Projetos modernizados" (lista com filtros Concluídos/Em andamento/Com falha, padrão Concluídos); cada linha abre a execução. (2) Tela da execução: quadro de 4 colunas — Descoberta, Reconstrução, Deploy (com estado de cada agente) e FIG 2.2 apenas com financeiro (custo por estágio, ciclos, estimativa AWS) e resumo de falhas. (3) Detalhes (arquitetura, histórias, De → Para, testes, deploy, log) movidos para uma área de largura total abaixo das 4 colunas. Chave de persistência: `moderniza_ai_prototype_v4`.

## Review Triage Log

## Design Notes

- Manter o protótipo em um único HTML, com CSS e JavaScript embutidos, para permitir abrir o arquivo por duplo clique e demonstrar sem servidor.
- Usar localStorage para persistência da demonstração; tratar conteúdo local como fictício e permitir restaurar dados iniciais.
- Usar Mermaid como SVG estático embutido ou diagrama SVG manual; não depender de CDN.

## Verification

**Commands:**
- `python -c "from html.parser import HTMLParser; from pathlib import Path; p=Path('prototipo/index.html'); assert p.is_file(); HTMLParser().feed(p.read_text(encoding='utf-8')); print('HTML parse OK')"` -- expected: parser completes without error.

**Manual checks:**
- Open `prototipo/index.html` directly in a browser at desktop and mobile widths.
- Walk through create project, discovery review/edit, approval and rejection, test failure and resume, simulated deploy confirmation/cancel, page reload, and reset demo.
- Confirm no external network requests and all simulated actions are labeled as demonstrations.
