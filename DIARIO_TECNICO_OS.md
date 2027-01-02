# DIÁRIO TÉCNICO — NEXORA OS — SISTEMA DE ORDEM DE SERVIÇO SISTEMA DE ORDEM DE SERVIÇO (OS) & ASSISTÊNCIA TÉCNICA ASSISTÊNCIA TÉCNICA

## 1. Visão Geral e Controle do Projeto
- **Data de início:** 27/12/2026
- **Status atual:** Fase 1 — Planejamento, Arquitetura e Modelagem
- **Responsável:** Marcos dos Santos Oliveira
- **Stack tecnológica:** Python 3.12, FastAPI, SQLAlchemy, PostgreSQL (Neon), Streamlit, HTML/CSS/JS, Asaas (Pagamentos) e Vercel.
- **Base de arquitetura:** Reaproveitamento da infraestrutura multi-empresa (SaaS), autenticação JWT, controle de estoque de peças e cobrança recorrente validados no NEXORA.

## 2. Público-Alvo e Dores Resolvidas
- **Segmentos:** Assistências técnicas de celulares e computadores, oficinas mecânicas, auto elétricas e manutenção de eletrodomésticos/refrigeração.
- **Problemas resolvidos:**
  1. Substituição de blocos de papel e planilhas na abertura de Ordens de Serviço (OS).
  2. Emissão imediata de comprovante de entrada e orçamento em PDF (pronto para envio no WhatsApp).
  3. Controle de status do reparo (*Aberta*, *Em Análise*, *Aguardando Aprovação*, *Em Execução*, *Pronta*, *Entregue*, *Cancelada*).
  4. Baixa automática de peças utilizadas no reparo direto no estoque da oficina.
  5. Controle de garantia por OS e histórico completo por aparelho/veículo/cliente.

## 3. Modelagem Inicial do Banco de Dados (Multi-Tenant)
- `empresas`: Dados da assistência/oficina (nome, CNPJ/CPF, telefone/WhatsApp, endereço, logo).
- `usuarios`: Técnicos e administradores vinculados à `empresa_id`.
- `clientes`: Cadastro de clientes (nome, telefone/WhatsApp, CPF/CNPJ, observações).
- `ordens_servico`:
  - `id`, `numero_os` (sequencial por empresa), `empresa_id`, `cliente_id`, `tecnico_id`
  - `equipamento` (ex: Celular, Notebook, Veículo/Placa, Geladeira), `marca_modelo`, `numero_serie_imei`
  - `defeito_relatado`, `laudo_tecnico`, `acessorios_deixados`
  - `status` (`aberta`, `em_analise`, `aguardando_aprovacao`, `em_execucao`, `pronta`, `entregue`, `cancelada`)
  - `valor_mao_obra`, `valor_pecas`, `desconto`, `valor_total`
  - `garantia_dias` (padrão 90 dias), `data_entrada`, `previsao_entrega`, `data_conclusao`, `data_entrega`
- `pecas_estoque` e `itens_os`: Peças vinculadas à OS com baixa automática no estoque ao aprovar/concluir.
- `assinaturas`: Controle de planos comerciais (7 dias grátis + planos mensais via Asaas).

## 4. Cronograma de Desenvolvimento (Etapas)
- [x] **Etapa 1 (27/12/2026):** Definição do escopo comercial, modelagem de dados e criação do Diário Técnico.
- [ ] **Etapa 2:** Criação do ambiente virtual (`venv`), `database.py`, `models.py` e autenticação multi-empresa.
- [ ] **Etapa 3:** CRUD de Clientes, Peças/Estoque e abertura/atualização de Ordens de Serviço (API FastAPI).
- [ ] **Etapa 4:** Gerador de PDF profissional da Ordem de Serviço (comprovante de entrada + orçamento + garantia) e botão de envio rápido para WhatsApp.
- [ ] **Etapa 5:** Painel operacional (Dashboard de OS abertas, prontas, faturamento e alertas de peças).
- [ ] **Etapa 6:** Landing page comercial com 7 dias grátis, rastreamento UTM e deploy na Vercel.

---

## Registro Cronológico

### 27/12/2026 — Abertura do Projeto
- Criado o diretório `~/projeto_nexora_os` e iniciado o diário técnico oficial `DIARIO_TECNICO_OS.md`.
- Definida a arquitetura multi-tenant reaproveitando os padrões de segurança, isolamento por `empresa_id` e cobrança recorrente já validados em produção no NEXORA.

### 27/12/2026 — Etapas 2, 3 e 4 Concluídas (Banco, API e Gerador de PDF)
- Criados `database.py`, `models.py` e `auth.py` com isolamento multi-tenant (`empresa_id`) e autenticação JWT.
- Implementada a API completa `main.py` com cadastro de oficinas (7 dias grátis), clientes, peças com baixa automática no estoque, Ordens de Serviço sequenciais (`#0001+`) e geração de PDF (`/ordens-servico/{id}/pdf`).

### 27/12/2026 — Etapa 5 Concluída (Painel Operacional Streamlit)
- Criado o painel `frontend.py` completo com login, cadastro de oficina (7 dias grátis), dashboard de OS e faturamento, emissão de Ordem de Serviço com baixa automática de peças, download de PDF e envio rápido de status para o WhatsApp do cliente.

### 28/12/2026 — Atalho Linux, Validação Local e Novos Endpoints (Consulta Pública + Caixa)
- Criado o atalho desktop e menu do sistema (`NEXORA_OS.desktop` + `abrir_nexora_os.sh`) para inicialização automática da API e do painel.
- Validado fluxo completo de cadastro de cliente, peças, abertura de OS, atualização de status e geração de PDF.
- Implementado endpoint público `GET /consulta-os/{numero_os}` (validação pelos 4 últimos dígitos do telefone do cliente).
- Implementado endpoint `GET /financeiro/resumo` para acompanhamento de faturamento, mão de obra, peças, valor em andamento e ticket médio.
- Adicionada a aba **💰 Caixa & Financeiro** no painel operacional (`frontend.py`) exibindo faturamento concluído, mão de obra, peças aplicadas, ticket médio e valor em andamento.

### 28/12/2026 — Etapa 6: Landing Page Comercial & Consulta Pública de OS
- Criada a landing page `site/index.html` com vitrine comercial, planos (Essencial, Profissional e Anual), atendimento WhatsApp (`(13) 97402-1809`), formulário de cadastro com 7 dias grátis e captura automática de parâmetros UTM.
- Integrada a seção de **Consulta Pública de Ordem de Serviço** (`GET /consulta-os/{numero_os}`) diretamente na landing page para clientes da oficina acompanharem o status do reparo.
- Reiniciado o serviço `uvicorn` na porta 8000 para carregar os endpoints `/financeiro/resumo` e `/consulta-os/{numero_os}` no painel operacional.
- Aprimorada a aba **💰 Caixa & Extrato Financeiro** (`frontend.py`) separando Recebido (OS Entregues), A Receber (OS Prontas), Na Bancada (Em Andamento), formatação monetária BRL (`R$ 0,00`) e tabela detalhada com filtro por situação.
- Adicionado endpoint `POST /ordens-servico/{os_id}/itens` (`main.py`) e painel **🔩 Adicionar Peça do Estoque nesta OS** em **📋 Gerenciar OS & PDF** (`frontend.py`), permitindo lançar peças em OS já abertas com baixa automática de estoque e recálculo imediato do financeiro.
- Implementados endpoints de edição completa `PUT /pecas/{peca_id}` e `PUT /ordens-servico/{os_id}/editar` no backend (`main.py`).
- Criados formulários visuais de edição completa no `frontend.py` e endpoints `PUT /pecas/{id}` e `PUT /ordens-servico/{id}/editar` no `main.py` (permitindo editar todos os dados/valores/garantia da OS e editar peças do estoque).

### 28/12/2026 — SEO Técnico e Arquivos de Indexação da Página Comercial
- Adicionados `site/robots.txt` e `site/sitemap.xml` na pasta comercial do **NEXORA OS** para indexação orgânica no Google.
- Página comercial `site/index.html` pronta com vitrine, consulta pública de OS pelo cliente, planos, captura automática de UTMs, cadastro 7 dias grátis e atendimento WhatsApp (`(13) 97402-1809`).
- Adicionadas seções de **Prova Social (Depoimentos)**, **Perguntas Frequentes (FAQ)** e meta tags **Open Graph** na página comercial `site/index.html`.

### 28/12/2026 — Preparação para GitHub e Deploy na Vercel
- Criados `requirements.txt` e `vercel.json` na raiz de `~/projeto_nexora_os` para publicação da API FastAPI na Vercel.
- Inicializado repositório Git (`main`) com `.gitignore` protegendo arquivos locais e variáveis sensíveis.
- Otimizado `requirements.txt` removendo `streamlit` (uso apenas local) para acelerar o build e respeitar o limite serverless da Vercel.

### 28/12/2026 — Publicação Oficial da API na Vercel
- Criado projeto isolado `nexora-os-api` na Vercel conectado ao repositório `marcos481/nexora-os`.
- API publicada em produção em `https://nexora-os-api.vercel.app`.
- Atualizada a landing page `site/index.html` para apontar para a API de produção.

### 28/12/2026 — Publicação Oficial do Site Comercial e Conexão GitHub + Vercel
- Repositório `marcos481/Nexora-OS` conectado e sincronizado no GitHub.
- Criado projeto isolado `nexora-os-site` na Vercel conectado ao diretório `site/` do repositório.
- Site comercial publicado em produção em `https://nexora-os-site.vercel.app` com SEO, Prova Social, FAQ, Consulta Pública de OS, Atendimento WhatsApp e Cadastro 7 Dias Grátis com UTMs.
- Configuradas variáveis `DATABASE_URL` (PostgreSQL Neon) e `JWT_SECRET_KEY` como Secrets de produção no projeto `nexora-os-api` na Vercel e publicado novo deploy (`vercel --prod`).
- Configuradas variáveis `DATABASE_URL` (PostgreSQL Neon) e `JWT_SECRET_KEY` como Secrets de produção no projeto `nexora-os-api` na Vercel e publicado novo deploy (`vercel --prod`).

### 28/12/2026 — Preparação do Painel Operacional (`frontend.py`) para Streamlit Community Cloud
- Atualizado `frontend.py` para apontar por padrão para a API de produção (`https://vercel.app`).
- Criado `requirements_streamlit.txt` (`streamlit`, `requests`) para publicação gratuita no Streamlit Community Cloud, permitindo acesso mobile externo fora da rede Wi-Fi local.
- Publicado Painel Operacional no Streamlit Community Cloud (`https://streamlit.app`).
- Atualizada a landing page `site/index.html` com link direto **Entrar no Sistema** no menu superior e na confirmação de cadastro gratuito.

### 29/12/2026 — Normalização Automática da `DATABASE_URL` (Neon + Psycopg 3)
- Atualizado `database.py` para limpar automaticamente prefixos `psql` ou aspas e converter `postgres://` / `postgresql://` para o driver `postgresql+psycopg://` exigido pelo SQLAlchemy 2.0 em produção na Vercel.
- Reforçado parser de `DATABASE_URL` em `database.py` com extração via regex (`postgres(ql)://...`) e fallback seguro para evitar `ArgumentError` no startup serverless da Vercel.
- Ajustado `vercel.json` com `builds` (`@vercel/python`) e `routes` apontando explicitamente para `main.py` para resolver roteamento HTTP 404 na Vercel.

### 29/12/2026 — Conclusão Oficial e Validação Ponta a Ponta em Produção
- **Status do Projeto:** CONCLUÍDO E VALIDADO EM PRODUÇÃO.
- **API em Nuvem:** `https://vercel.app` conectada ao PostgreSQL definitivo (Neon).
- **Site Comercial & Consulta Pública de OS:** `https://vercel.app` no ar com planos, 7 dias grátis, rastreamento UTM e WhatsApp.
- **Painel Operacional Mobile/Web:** Publicado no Streamlit Community Cloud (`https://streamlit.app`) e validado em produção (cadastro de oficina, login, clientes, estoque de peças, emissão/edição de OS, geração de PDF com garantia e extrato financeiro).

### 29/12/2026 — Integração Completa de Cobrança Recorrente Asaas
- Criado `asaas_service.py` com suporte aos planos **Essencial (R$ 39,90/mês)**, **Profissional (R$ 59,90/mês)** e **Anual (R$ 399,00/ano)**, seleção automática de ambiente (`PRODUCAO` / `HOMOLOGACAO`) e geração de checkout Asaas.
- Adicionados endpoints `GET /pagamentos/minha-assinatura`, `POST /pagamentos/checkout` e `POST /pagamentos/webhook/asaas` (com validação `hmac.compare_digest` via `asaas-access-token` e renovação automática da assinatura pela `externalReference`).
- Criada a aba **💳 Assinatura & Planos** no painel operacional (`frontend.py`).
- Configuradas chaves de produção `ASAAS_API_KEY_PRODUCAO` e `ASAAS_WEBHOOK_TOKEN` na Vercel (`nexora-os-api`) e publicado novo deploy (`✓ Ready`).
- Atualizado `asaas_service.py` com validação explícita de CPF/CNPJ (obrigatório na API v3 do Asaas para emissão de cobranças), `User-Agent` padrão e retorno detalhado de mensagens da API Asaas.
- Corrigida URL base da API Asaas Produção para `https://asaas.com` (removido `/api` excedente que gerava HTTP 404).
- Validada autenticação HTTP 200 com a chave exclusiva `NEXORA OS` na API v3 de produção do Asaas, salva sem caracteres residuais via `printf` no projeto `nexora-os-api` (`✓ Ready`).
- Validado checkout real em produção no Asaas (`Fatura #1011128459`, Plano Oficina Essencial R$ 39,90) gerado diretamente pelo painel online do **NEXORA OS**.

### 29/12/2026 — Verificação no Google Search Console (`nexora-os-site`)
- Inserida meta tag de verificação `google-site-verification` (`sK8OL_GAxezAFBJH-i-_eykQu08VtTTiYWjyPl1XCAU`) em `site/index.html` e publicado novo deploy em produção na Vercel.
- Concluída verificação de propriedade via Tag HTML e envio de `sitemap.xml` no Google Search Console (`29/12/2026`), encerrando o ciclo de implantação em nuvem, pagamentos Asaas e indexação SEO do **NEXORA OS**.
- Corrigido namespace oficial (`http://sitemaps.org`) no `site/sitemap.xml` e republicado em produção (`nexora-os-site`).
- Criado `site/vercel.json` dedicado para servir arquivos estáticos (`index.html`, `sitemap.xml`, `robots.txt`) e validada resposta `200 OK` online para o Google Search Console.

### 29/12/2026 — Vitrine Unificada do Ecossistema NEXORA (`ecossistema.html`)
- Criada página unificada `site/ecossistema.html` apresentando os dois produtos comerciais (**NEXORA Estoque & Vendas** e **NEXORA OS**) com links diretos para teste grátis de 7 dias e atendimento WhatsApp (`(13) 97402-1809`).
- Adicionado link **Outros Sistemas** no cabeçalho da landing page `site/index.html` e publicado novo deploy na Vercel.

### 29/12/2026 — Estabilização de Reconexão PostgreSQL (Neon Cold Start)
- Adicionados `connect_timeout=15` e `pool_recycle=280` em `database.py` para evitar falhas de login ou perda de sessão quando a instância gratuita do Neon sai do modo de hibernação.
- Validada conexão definitiva em produção com o banco **PostgreSQL Neon** (`driver: postgresql+psycopg`) no projeto `nexora-os-api` e removida rota temporária de diagnóstico.

### 30/12/2026 — Otimização Completa de Experiência Mobile (Site Comercial & Painel)
- Adicionada **Barra Fixa Inferior Mobile** (*Bottom App Bar*) no `site/index.html` com acesso rápido em 1 toque para **7 Dias Grátis**, **Abrir App** e **WhatsApp**, além de `site/manifest.json` (PWA) e inputs `16px` sem zoom forçado.
- Substituído o menu oculto da barra lateral por **Navegação Rápida no Topo** no `frontend.py`, com botões em largura total (`min-height: 46px`) e margens otimizadas para telas de smartphone.
- Criado o símbolo oficial do aplicativo **NEXORA OS** (`site/nexora-os-icon.svg`, `site/nexora-os-icon-180.png`, `site/nexora-os-icon-512.png`) e a página instalável `site/app.html` para que os usuários salvem o ícone direto na tela inicial do celular e abram o sistema com 1 toque.
- Atualizados todos os links do site comercial (`site/index.html`) e do instalador mobile (`site/app.html`) para o subdomínio oficial do **NEXORA OS** no Streamlit Cloud (`gbqeogrffxgcsg3qytdik9.streamlit.app`).

### 30/12/2026 — Validação Final do Ícone Oficial NX OS e Acesso Mobile
- Validado em produção no smartphone o fluxo completo de instalação do ícone oficial **NX OS** (`site/app.html` + `manifest.json`) e abertura direta do painel operacional (`gbqeogrffxgcsg3qytdik9.streamlit.app`).

### 30/12/2026 — Geração de Panfleto Comercial A4 com QR Codes Rastreáveis (UTM)
- Gerado arquivo `panfleto_nexora_os_A4.pdf` pronto para impressão com o ícone oficial **NX OS**, benefícios, planos e 2 QR Codes (acesso direto aos 7 dias grátis com `utm_source=panfleto_guaruja` e atendimento WhatsApp `(13) 97402-1809`).



## 📊 Métricas de Código (Atualizado em 30/12/2026 13:11)

- **Total Geral de Linhas de Código:** **2.346 linhas** (Python. HTML. Shell/SQL)

- **Arquivos Contabilizados:** 13 arquivos

| Arquivo | Linhas |
| :--- | ---: |
| `main.py` | 759 |
| `frontend.py` | 530 |
| `site/index.html` | 365 |
| `models.py` | 140 |
| `simular_testes_nexora_os.py` | 115 |
| `site/ecossistema.html` | 110 |
| `asaas_service.py` | 78 |
| `site/app.html` | 62 |
| `site/termos.html` | 60 |
| `auth.py` | 55 |
| `database.py` | 37 |
| `publicar_nexora.sh` | 28 |
| `abrir_nexora_os.sh` | 7 |

### 01/01/2027 — Relatórios Diários Automáticos no Telegram (NEXORA OS & Estoque)
- Configurados `TELEGRAM_BOT_TOKEN` e `TELEGRAM_CHAT_ID` nos Secrets do GitHub Actions para ambos os repositórios (`marcos481/Nexora-OS` e `marcos481/nexora`), com disparo diário automático às **20h00 (Brasília / 23h UTC)** e validação real entregue no Telegram.

### 01/01/2027 — Integração Visual do Relatório Telegram no Painel e na Página Comercial
- Adicionada rota `POST /empresa/telegram` em `main.py` com disparo imediato de mensagem de boas-vindas/teste.
- Incluída seção **📲 Relatório Diário Automático no Telegram (20h)** no painel operacional (`frontend.py`) e card de destaque na landing page (`site/index.html`).
- Melhorada a experiência de ativação do Telegram no Painel (`frontend.py`) com detecção automática em 2 cliques (`/empresa/telegram/auto`) sem exigir digitação de Chat ID, e adicionado cartão de destaque nos recursos e planos da página comercial (`site/index.html`).

### 02/01/2027 — Validação Real dos Relatórios Telegram & Sincronização Vercel
- Corrigidos campos `data_entrada` e status (`pronta`, `entregue`) em `relatorio_diario_os_cloud.py` e validada entrega real no Telegram para oficinas e resumo administrativo.
- Sincronizado deploy de produção na Vercel (`nexora-os-api` e `nexora-os-site`) para paridade total entre GitHub Actions e API.
