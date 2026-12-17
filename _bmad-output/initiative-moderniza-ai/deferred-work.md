
- source_plan: `_bmad-output/initiative-moderniza-ai/tickets/epic-fundacao-configuracoes-parametros/tickets/story-a-equipe-sobe-a-plataforma-e-entra-com-o-seu-papel-plan.md`
  summary: Login sem limite de tentativas contra força bruta.
  evidence: `POST /api/auth/login` aceita tentativas ilimitadas; AD-11 não exige limite na S1.

- source_plan: `_bmad-output/initiative-moderniza-ai/tickets/epic-descoberta/tickets/story-o-tech-lead-recebe-arquitetura-md-e-historias-md-de-um-legado-plan.md`
  summary: Restringir os hosts aceitos na ingestão por Git (hoje qualquer https, inclusive localhost e IPs internos, e o token vai ao host informado).
  evidence: `ingest.REPO_URL` só exige https; o git roda no servidor com a entrada do Tech Lead, o que abre SSRF e envio do token a um host arbitrário. Decidir com a arquitetura uma lista de hosts permitidos (github.com, dev.azure.com, etc.) antes de abrir a plataforma além do time.

- source_plan: `_bmad-output/initiative-moderniza-ai/tickets/epic-descoberta/tickets/story-o-tech-lead-recebe-arquitetura-md-e-historias-md-de-um-legado-plan.md`
  summary: O teto de tokens e custo da Descoberta confere antes de cada chamada, então a segunda chamada pode passar do limite (o excesso fica registrado em `over_limit`).
  evidence: Estimar o tamanho da segunda chamada antes de fazê-la cortaria execuções que caberiam; o E02 generaliza o teto e pode adotar uma estimativa por chamada.

- source_plan: `_bmad-output/initiative-moderniza-ai/tickets/epic-descoberta/tickets/story-o-tech-lead-recebe-arquitetura-md-e-historias-md-de-um-legado-plan.md`
  summary: A garantia do .NET 10 no ARQUITETURA.md testa a presença do texto ".NET 10", não o sentido.
  evidence: Um documento que diga "não migrar para .NET 10" suprimiria a seção de plataforma alvo; baixa probabilidade, mas seria preciso conferir o sentido com o modelo ou uma regra mais estrita.

- source_plan: story-o-mapa-de-dependencias-mostra-cada-consumidor-com-suas-evide-plan.md
  summary: AD-12 pede "contagem e período", mas o CSV do SQL Profiler definido não tem coluna de data; o período é um campo livre da tela.
  evidence: Decision de 2026-12-16 na história 4.2; vale uma linha no AD-12 quando o arch spine for revisado.
- source_plan: story-o-mapa-de-dependencias-mostra-cada-consumidor-com-suas-evide-plan.md
  summary: A marca "no código" usa busca de texto pelo nome da aplicação; nomes curtos e comuns podem marcar por acaso.
  evidence: Limite aceito no MVP para não depender de análise de código; revisar com os legados de referência.

- source_plan: story-o-mapa-de-dependencias-mostra-cada-consumidor-com-suas-evide-plan.md
  summary: A máscara não pega nomes sem aspas no SQL (por exemplo `@nome = Maria`), nem quando o parâmetro é um nome próprio.
  evidence: Revisão da 4.2; não há padrão confiável para detectar; medir nos legados de referência antes de decidir por outra técnica.
- source_plan: story-o-mapa-de-dependencias-mostra-cada-consumidor-com-suas-evide-plan.md
  summary: Se o processo morrer no meio do envio do CSV, o arquivo bruto fica em `data/tmp` sem limpeza na partida.
  evidence: O `finally` do envio cobre erros normais, mas não a morte do processo; limpar `data/tmp` ao iniciar a API e o worker.

- source_plan: story-o-tech-lead-e-o-arquiteto-decidem-a-estrategia-do-banco-plan.md
  summary: Se a escolha muda de "migrar" para "manter", a seção de satélites continua em ARQUITETURA.md até alguém editá-la.
  evidence: Trocar para "manter" não chama o modelo (decisão da 4.3); a plataforma não reescreve o documento. Avaliar remover a seção ou avisar o editor.
- source_plan: story-o-tech-lead-e-o-arquiteto-decidem-a-estrategia-do-banco-plan.md
  summary: O registro lista os bancos de cada aplicação juntos, num campo só; legado com vários bancos por aplicação não tem uma linha por banco.
  evidence: Open question da 4.3 (dono: produto), antes do primeiro legado real com vários bancos.
- source_plan: story-o-tech-lead-e-o-arquiteto-decidem-a-estrategia-do-banco-plan.md
  summary: Execuções e bancos por aplicação vêm do resumo do CSV, que corta em 200 consumidores; aplicações só nos cortados ficam com 0 execuções e "não informado".
  evidence: Limite da 4.2 (consumidores omitidos); o resumo já informa quantos ficaram de fora.
- source_plan: story-o-tech-lead-e-o-arquiteto-decidem-a-estrategia-do-banco-plan.md
  summary: A confirmação da estratégia não guarda qual escolha, justificativa ou rodada o aprovador viu; uma tela desatualizada pode confirmar a escolha nova sem tê-la visto.
  evidence: Revisão da 4.3; exige duas pessoas ao mesmo tempo e o E03 amarra a aprovação à versão do documento; amarrar a confirmação à escolha (por exemplo, enviar a data da escolha) na hora do E03.
- source_plan: story-o-tech-lead-e-o-arquiteto-decidem-a-estrategia-do-banco-plan.md
  summary: `complete_map` (4.2) confere o consumidor por nome contido na linha; um nome curto ("CRM") passa por outro mais longo ("Portal CRM"). A 4.3 corrigiu o mesmo problema só em `complete_plan`.
  evidence: Revisão da 4.3; trocar `complete_map` pela regra de início de linha mudaria o comportamento já aprovado da 4.2.
