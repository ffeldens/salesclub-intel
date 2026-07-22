# Sales Club Intelligence — Guia Completo de Deploy

## Guia passo a passo para Hostinger VPS + domínio mudacao.com.br

Domínio da aplicação: `intel.mudacao.com.br`
E-mail de envio/admin: `felipe.feldens@salesclube.com.br`

---

## PARTE 1 — CONFIGURAÇÃO NA HOSTINGER (hPanel)

---

### Passo 1 — Contratar e configurar a VPS na Hostinger

1. Acesse [hostinger.com.br](https://www.hostinger.com.br) e faça login no **hPanel**
2. Vá em **VPS** no menu lateral
3. Se ainda não tem uma VPS, contrate um plano (mínimo **KVM 2** — 2GB RAM, 2 vCPU, 50GB SSD)
4. Na criação da VPS, escolha:
   - **Sistema operacional**: Ubuntu 22.04 ou 24.04
   - **Localização do servidor**: São Paulo (mais próximo dos clientes)
5. Defina a **senha de root** — anote essa senha, você vai precisar dela
6. Aguarde a VPS ser provisionada (geralmente 1-2 minutos)

Após criada, vá em **VPS → Manage** e anote o **Endereço IP** da sua VPS (algo como `154.xx.xx.xx`). Você vai precisar desse IP nos próximos passos.

---

### Passo 2 — Instalar Docker via Template Hostinger (mais fácil)

A Hostinger tem um template pronto com Docker. Para usar:

1. No hPanel, vá em **VPS → Manage**
2. No menu lateral, clique em **OS & Panel → Operating System**
3. Selecione a aba **Application**
4. Escolha **Docker** na lista
5. Clique em **Change OS** e confirme
6. Aguarde ~10 minutos para a instalação completar

Isso já instala Docker + Docker Compose automaticamente.

**Alternativa (instalação manual via SSH):**

Se preferir instalar manualmente ou já tem Ubuntu rodando:

```bash
# Conectar via SSH (veja o Passo 4 abaixo)
apt update && apt upgrade -y
curl -fsSL https://get.docker.com | sh
```

Para verificar se Docker já está instalado:

```bash
docker --version
docker compose version
```

---

### Passo 3 — Criar o subdomínio intel.mudacao.com.br

Essa etapa conecta o endereço `intel.mudacao.com.br` ao IP da sua VPS.

**Se o domínio mudacao.com.br está na Hostinger:**

1. No hPanel, vá em **Domínios** (ou **Domains**)
2. Clique em **mudacao.com.br** → **Manage**
3. No menu lateral, clique em **DNS / Nameservers → DNS Records**
4. Clique em **Add Record** e preencha:
   - **Type**: `A`
   - **Name**: `intel`
   - **Points to**: `SEU_IP_DA_VPS` (o IP que você anotou no Passo 1)
   - **TTL**: `14400` (padrão)
5. Clique em **Add Record**

**Se o domínio mudacao.com.br está em outro registrador (Registro.br, Cloudflare, etc.):**

1. Acesse o painel DNS do seu registrador
2. Crie um registro **A** com:
   - **Host/Nome**: `intel`
   - **Valor/Destino**: `SEU_IP_DA_VPS`
   - **TTL**: `14400`
3. Salve

**Importante:** A propagação DNS pode levar até 24 horas, mas geralmente fica pronta em 15-60 minutos.

Para verificar se já propagou:

```bash
# No terminal do seu computador ou na VPS
ping intel.mudacao.com.br
# Deve mostrar o IP da sua VPS
```

Ou acesse [dnschecker.org](https://dnschecker.org) e pesquise `intel.mudacao.com.br`.

---

### Passo 4 — Conectar na VPS via SSH

Você tem duas opções:

**Opção A — Terminal do navegador (hPanel):**

1. No hPanel, vá em **VPS → Manage**
2. Clique em **Browser terminal** (ícone de terminal no topo)
3. Faça login com usuário `root` e a senha que você definiu

**Opção B — SSH pelo seu computador (recomendado):**

No Windows, abra o **PowerShell** ou **Terminal**:

```bash
ssh root@SEU_IP_DA_VPS
```

Digite a senha de root quando solicitado. Na primeira conexão, digite `yes` para aceitar a fingerprint.

**Dica:** O endereço SSH completo também aparece no hPanel em **VPS → Manage → SSH Access**. Basta copiar e colar no terminal.

---

### Passo 5 — Configurar o Firewall na Hostinger

A Hostinger tem um firewall gerenciado pelo hPanel:

1. No hPanel, vá em **VPS → Manage**
2. No menu lateral, clique em **Security → Firewall**
3. Clique em **Add Firewall** → dê o nome `salesclub-intel` → **Create**
4. Adicione estas regras:

| Protocolo | Porta | Origem | Descrição |
|-----------|-------|--------|-----------|
| TCP | 22 | Qualquer | SSH |
| TCP | 80 | Qualquer | HTTP |
| TCP | 443 | Qualquer | HTTPS |

5. **NÃO** adicione as portas 5432 (banco) nem 8000 (backend) — elas devem ficar internas
6. Ative o firewall clicando no toggle

**Também configure o UFW dentro da VPS (via SSH):**

```bash
ufw allow 22/tcp
ufw allow 80/tcp
ufw allow 443/tcp
ufw enable
ufw status
```

---

## PARTE 2 — DEPLOY DA APLICAÇÃO

---

### Passo 6 — Enviar o projeto para a VPS

No **PowerShell** do seu Windows (não na VPS), envie a pasta do projeto:

```bash
scp -r "C:\Users\felip\Downloads\Claude_Cowork_Projetos\06_Sales_Club\salesclub-intel" root@SEU_IP_DA_VPS:/opt/salesclub-intel
```

**Alternativa — usando FileZilla (interface gráfica):**

1. Baixe o [FileZilla](https://filezilla-project.org/) (gratuito)
2. Conecte com:
   - **Host**: `SEU_IP_DA_VPS`
   - **Usuário**: `root`
   - **Senha**: sua senha de root
   - **Porta**: `22`
3. No lado esquerdo (seu PC), navegue até `C:\Users\felip\Downloads\Claude_Cowork_Projetos\06_Sales_Club\`
4. No lado direito (VPS), navegue até `/opt/`
5. Arraste a pasta `salesclub-intel` para a VPS

**Alternativa — usando Git (melhor para atualizações):**

No seu computador:

```bash
cd "C:\Users\felip\Downloads\Claude_Cowork_Projetos\06_Sales_Club\salesclub-intel"
git init
git add .
git commit -m "Initial commit - Sales Club Intelligence"
```

Crie um repositório **privado** no GitHub e faça push:

```bash
git remote add origin https://github.com/SEU-USUARIO/salesclub-intel.git
git branch -M main
git push -u origin main
```

Na VPS:

```bash
cd /opt
git clone https://github.com/SEU-USUARIO/salesclub-intel.git
```

---

### Passo 7 — Configurar variáveis de ambiente

Na VPS (via SSH):

```bash
cd /opt/salesclub-intel/backend
cp .env.example .env
nano .env
```

Preencha cada variável (use as setas do teclado para navegar, edite os valores):

```env
# Database (escolha uma senha forte para o banco)
DATABASE_URL=postgresql://salesclub:SUA_SENHA_FORTE_AQUI@db:5432/salesclub_intel

# APIs de IA
# Anthropic: obtenha em https://console.anthropic.com/settings/keys
# OpenAI: obtenha em https://platform.openai.com/api-keys
ANTHROPIC_API_KEY=sk-ant-api03-xxxxxxxx
OPENAI_API_KEY=sk-xxxxxxxx
AI_PRIMARY_PROVIDER=anthropic
AI_MODEL_ANTHROPIC=claude-sonnet-4-20250514
AI_MODEL_OPENAI=gpt-4o

# Email SMTP
SMTP_HOST=smtp.gmail.com
SMTP_PORT=587
SMTP_USER=felipe@feldens.com
SMTP_PASSWORD=xxxx-xxxx-xxxx-xxxx
EMAIL_FROM_NAME=Sales Club Intelligence
EMAIL_FROM_ADDRESS=felipe@feldens.com

# Segurança (gere com o comando abaixo)
SECRET_KEY=COLE_AQUI_O_RESULTADO
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=480

# App
APP_URL=https://intel.mudacao.com.br
REPORTS_STORAGE_PATH=/app/data/reports
LOG_LEVEL=INFO

# Custos (USD por 1M tokens)
COST_ANTHROPIC_INPUT=3.00
COST_ANTHROPIC_OUTPUT=15.00
COST_OPENAI_INPUT=2.50
COST_OPENAI_OUTPUT=10.00
MONTHLY_HOSTING_COST=50.00
```

**Gerar a SECRET_KEY** (rode na VPS e copie o resultado para o .env):

```bash
openssl rand -hex 32
```

**Gerar a senha do banco** (rode na VPS e copie):

```bash
openssl rand -base64 24
```

Use o resultado como senha no `DATABASE_URL` e guarde — você vai usar no próximo passo.

**Como salvar no nano:** `Ctrl+O` → `Enter` (salvar) → `Ctrl+X` (sair)

**Configurar App Password do Gmail (para SMTP):**

1. No navegador, acesse [myaccount.google.com](https://myaccount.google.com)
2. Vá em **Segurança** → **Verificação em 2 etapas** (ative se necessário)
3. Procure **Senhas de app** (ou App Passwords)
4. Crie uma nova com nome "Sales Club Intel"
5. Copie a senha gerada (formato `xxxx xxxx xxxx xxxx`)
6. Cole no `SMTP_PASSWORD` do .env (sem espaços)

---

### Passo 8 — Subir os containers Docker

```bash
cd /opt/salesclub-intel

# Defina a mesma senha do banco que colocou no DATABASE_URL do .env
export DB_PASSWORD=SUA_SENHA_FORTE_AQUI

# Build e start (primeira vez demora 3-5 minutos)
docker compose up -d --build
```

Acompanhe os logs para verificar se tudo subiu:

```bash
docker compose logs -f
```

Você deve ver:

```
sc-intel-backend  | 🚀 Sales Club Intelligence starting up...
sc-intel-backend  | ✅ Application ready
sc-intel-backend  | Scheduler started — checking for due reports daily at 06:00 UTC
```

Pressione `Ctrl+C` para sair dos logs.

Verificar que os 3 containers estão rodando:

```bash
docker compose ps
```

Deve mostrar `db`, `backend` e `frontend` todos com status **Up**.

---

### Passo 9 — Criar o usuário administrador

```bash
docker exec -it sc-intel-backend python create_admin.py \
  felipe.feldens@salesclube.com.br \
  SUA_SENHA_DE_LOGIN \
  "Felipe Feldens"
```

Deve retornar: `✅ Admin user created: felipe.feldens@salesclube.com.br (Felipe Feldens)`

---

### Passo 10 — Testar acesso (sem HTTPS ainda)

```bash
# Testar se a API está rodando
curl http://localhost:8001/api/health
# Deve retornar: {"status":"ok","service":"Sales Club Intelligence"}

# Testar se o frontend está rodando
curl -I http://localhost:3001
# Deve retornar: HTTP/1.1 200 OK
```

Acesse pelo navegador: `http://SEU_IP_DA_VPS:3001` — você deve ver a tela de login.

**Nota:** As portas deste projeto foram ajustadas para não conflitar com o projeto "ideias" que já roda na porta 8000:
- PostgreSQL: 5433 (interno, não exposto)
- Backend API: 8001
- Frontend: 3001

---

### Passo 11 — Configurar HTTPS com Caddy

O Caddy gera e renova certificados SSL (HTTPS) automaticamente. Sem isso, o site só funciona por HTTP (sem cadeado).

**Antes de começar:** certifique-se de que o DNS do Passo 3 já propagou. Teste com `ping intel.mudacao.com.br`.

Instale o Caddy na VPS:

```bash
apt install -y debian-keyring debian-archive-keyring apt-transport-https curl
curl -1sLf 'https://dl.cloudsmith.io/public/caddy/stable/gpg.key' | gpg --dearmor -o /usr/share/keyrings/caddy-stable-archive-keyring.gpg
curl -1sLf 'https://dl.cloudsmith.io/public/caddy/stable/debian.deb.txt' | tee /etc/apt/sources.list.d/caddy-stable.list
apt update
apt install caddy
```

Crie o arquivo de configuração:

```bash
nano /etc/caddy/Caddyfile
```

Cole este conteúdo (inclui o projeto "ideias" que já existe + o novo):

```
# Projeto existente (ideias)
srv864037.hstgr.cloud {
    reverse_proxy localhost:8000
}

# Sales Club Intelligence (novo)
intel.mudacao.com.br {
    reverse_proxy localhost:3001
}
```

Se o projeto "ideias" já usa outro domínio/subdomínio, substitua `srv864037.hstgr.cloud` pelo domínio correto.

Salve (`Ctrl+O` → `Enter` → `Ctrl+X`) e inicie o Caddy:

```bash
systemctl restart caddy
systemctl enable caddy
systemctl status caddy
```

Deve mostrar `active (running)`. Agora acesse:

**https://intel.mudacao.com.br**

Você deve ver a tela de login com cadeado de segurança.

---

## PARTE 3 — MANUTENÇÃO

---

### Passo 12 — Configurar Backups Automáticos

Crie o script de backup:

```bash
nano /opt/salesclub-intel/backup.sh
```

Conteúdo:

```bash
#!/bin/bash
BACKUP_DIR="/opt/salesclub-intel/backups"
DATE=$(date +%Y-%m-%d_%H%M)
mkdir -p $BACKUP_DIR

# Backup do banco de dados
docker exec sc-intel-db pg_dump -U salesclub salesclub_intel | gzip > $BACKUP_DIR/db_$DATE.sql.gz

# Backup dos PDFs dos relatórios
tar -czf $BACKUP_DIR/reports_$DATE.tar.gz -C /var/lib/docker/volumes/ salesclub-intel_reports_data

# Manter apenas os últimos 30 backups
ls -t $BACKUP_DIR/db_*.sql.gz | tail -n +31 | xargs rm -f 2>/dev/null
ls -t $BACKUP_DIR/reports_*.tar.gz | tail -n +31 | xargs rm -f 2>/dev/null

echo "Backup completo: $DATE"
```

Ative o script e agende para rodar todo dia às 3h da manhã:

```bash
chmod +x /opt/salesclub-intel/backup.sh
crontab -e
```

Adicione esta linha no final:

```
0 3 * * * /opt/salesclub-intel/backup.sh >> /var/log/salesclub-backup.log 2>&1
```

Salve e saia.

---

## Comandos Úteis do Dia a Dia

```bash
# Ver status dos containers
docker compose ps

# Ver logs em tempo real
docker compose logs -f backend

# Reiniciar tudo
cd /opt/salesclub-intel && docker compose restart

# Atualizar código (se usar Git)
cd /opt/salesclub-intel
git pull
docker compose up -d --build

# Acessar o banco de dados direto
docker exec -it sc-intel-db psql -U salesclub salesclub_intel

# Criar outro usuário admin
docker exec -it sc-intel-backend python create_admin.py \
  email@empresa.com senha123 "Nome Completo"

# Ver relatórios armazenados
docker exec -it sc-intel-backend ls -la /app/data/reports/

# Parar todos os containers
docker compose down

# Parar e APAGAR todos os dados (CUIDADO!)
docker compose down -v
```

---

## Troubleshooting

| Problema | Solução |
|----------|---------|
| Não consigo conectar via SSH | No hPanel: VPS → Manage → verifique se a VPS está ligada. Tente o Browser Terminal |
| Docker não está instalado | No hPanel: OS & Panel → Operating System → Application → Docker |
| Container db não sobe | `docker compose logs db` — verifique se a senha está correta. Se a porta 5432 está em uso, este projeto usa 5433 |
| Backend não conecta no db | A senha no `DATABASE_URL` do .env deve ser igual ao `DB_PASSWORD` do docker compose |
| Frontend retorna 502 | Backend pode estar iniciando — aguarde 30s e tente. Verifique: `docker compose logs backend` |
| E-mail não envia | Verifique se o App Password do Gmail foi criado corretamente |
| Relatório falha na geração | Verifique as API keys: `docker compose logs backend \| grep -i error` |
| HTTPS não funciona | 1) DNS propagou? `ping intel.mudacao.com.br` 2) Portas 80/443 abertas no firewall? 3) `systemctl status caddy` |
| Site lento | Verifique RAM: `free -h`. Se menos de 500MB livres, aumente o plano da VPS |
| Pouca memória | Adicione swap: `fallocate -l 2G /swapfile && chmod 600 /swapfile && mkswap /swapfile && swapon /swapfile` |

---

## Checklist Final

- [ ] VPS criada na Hostinger (Ubuntu + Docker)
- [ ] Subdomínio `intel.mudacao.com.br` apontando para o IP da VPS
- [ ] Firewall configurado (portas 22, 80, 443)
- [ ] Projeto enviado para `/opt/salesclub-intel`
- [ ] Arquivo `.env` configurado com todas as credenciais
- [ ] `docker compose up -d --build` executado com sucesso
- [ ] Usuário admin criado
- [ ] HTTPS funcionando com Caddy
- [ ] Backup automático agendado
- [ ] Login testado em `https://intel.mudacao.com.br`
