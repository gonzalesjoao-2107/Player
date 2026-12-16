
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
