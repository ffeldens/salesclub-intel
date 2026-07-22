# Sales Club Intelligence

Ferramenta de inteligência competitiva estratégica para clientes Elite do Sales Club. Gera relatórios automatizados de mercado usando IA (Claude + OpenAI), com envio programado por e-mail em PDF branded.

## Arquitetura

```
┌─────────────────┐     ┌──────────────────┐     ┌──────────────┐
│   React SPA     │────▶│   FastAPI         │────▶│  PostgreSQL  │
│   (Tailwind)    │     │   (Python 3.12)   │     │              │
│   Port 80       │     │   Port 8000       │     │  Port 5432   │
└─────────────────┘     └──────┬───────────┘     └──────────────┘
                               │
                    ┌──────────┼──────────┐
                    ▼          ▼          ▼
              Claude API   OpenAI    SMTP Email
              (primary)   (fallback)  (reports)
```

## Funcionalidades

- **Gestão de Clientes Elite**: CRUD completo com destinatários, concorrentes e benchmarks
- **Relatórios com IA**: Claude (principal) + OpenAI (fallback), com 6 capítulos de análise
- **PDF Branded**: Geração automática com identidade visual Sales Club
- **Agendamento**: Envio mensal, bimestral ou trimestral + envio imediato sob demanda
- **Dashboard Financeiro**: Consumo de IA, hospedagem e projeção anual por cliente
- **E-mail Branded**: Templates HTML com identidade Sales Club

## Deploy na VPS (Docker)

### 1. Pré-requisitos
- Docker e Docker Compose instalados
- Domínio configurado (opcional, mas recomendado)

### 2. Configurar variáveis de ambiente

```bash
cd salesclub-intel/backend
cp .env.example .env
# Edite o .env com suas credenciais reais
nano .env
```

Variáveis obrigatórias:
- `ANTHROPIC_API_KEY` — Chave da API Anthropic
- `OPENAI_API_KEY` — Chave da API OpenAI
- `SMTP_USER` / `SMTP_PASSWORD` — Credenciais de e-mail
- `SECRET_KEY` — Chave secreta para JWT (gere com `openssl rand -hex 32`)

### 3. Subir os containers

```bash
cd salesclub-intel
DB_PASSWORD=sua_senha_segura docker compose up -d --build
```

### 4. Criar usuário admin

```bash
docker exec -it sc-intel-backend python create_admin.py felipe.feldens@salesclube.com.br senha123 "Felipe Feldens"
```

### 5. Acessar

- **Frontend**: http://seu-dominio.com (porta 80)
- **API**: http://seu-dominio.com/api/health
- **Docs API**: http://seu-dominio.com:8000/docs (Swagger)

## Desenvolvimento Local

### Backend
```bash
cd backend
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt python-dateutil
cp .env.example .env
# Edite .env
uvicorn app.main:app --reload --port 8000
```

### Frontend
```bash
cd frontend
npm install
npm run dev  # http://localhost:3000
```

## Estrutura de Relatório

Cada relatório gerado contém:

1. **Capa** — Branded Sales Club com dados do cliente
2. **Sumário Executivo** — Visão geral do período
3. **Capítulos de Insights** (acontecimento + insight para o Brasil):
   - Indicadores Econômicos
   - Movimentos dos Concorrentes
   - Tendências Tecnológicas
   - Fatores Climáticos e Ambientais
   - Cenário Geopolítico
   - Tendências Demográficas
4. **Revisão OT** — Oportunidades e Ameaças
5. **Principais Notícias** — Brasil e Mundo (últimos 3 meses)

## Custos Estimados

| Componente | Custo Estimado |
|-----------|---------------|
| Claude API (por relatório) | ~$0.05 - $0.15 |
| OpenAI fallback (por relatório) | ~$0.04 - $0.12 |
| VPS Hosting | Variável |

O dashboard mostra em tempo real o consumo por cliente e projeção anual.

## HTTPS (Produção)

Para HTTPS, adicione um container Caddy ou use Certbot com Nginx:

```bash
# Exemplo com Caddy (adicionar ao docker-compose.yml):
caddy:
  image: caddy:2-alpine
  ports:
    - "443:443"
    - "80:80"
  volumes:
    - ./Caddyfile:/etc/caddy/Caddyfile
    - caddy_data:/data
```
