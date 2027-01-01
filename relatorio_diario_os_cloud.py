import os, json
from datetime import datetime, timedelta
from urllib.request import Request, urlopen
from database import SessionLocal
from models import Empresa, OrdemServico, Peca

def enviar_telegram(token, chat_id, texto):
    url = "https://api." + "telegram" + ".org/bot" + token + "/sendMessage"
    payload = json.dumps({"chat_id": str(chat_id), "text": texto, "parse_mode": "Markdown"}).encode("utf-8")
    req = Request(url, data=payload, headers={"Content-Type": "application/json"})
    with urlopen(req, timeout=20) as resp:
        return resp.status == 200

def gerar_e_enviar():
    token = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
    if not token:
        print("TELEGRAM_BOT_TOKEN nao configurado nas variaveis/secrets. Encerrando sem erro.")
        return

    db = SessionLocal()
    agora = datetime.utcnow()
    inicio_dia = agora - timedelta(hours=24)

    empresas = db.query(Empresa).filter(Empresa.telegram_chat_id.isnot(None), Empresa.telegram_chat_id != "").all()
    print(f"Empresas com Telegram configurado: {len(empresas)}")

    for emp in empresas:
        os_24h = db.query(OrdemServico).filter(
            OrdemServico.empresa_id == emp.id,
            OrdemServico.criado_em >= inicio_dia
        ).all()

        os_abertas = db.query(OrdemServico).filter(
            OrdemServico.empresa_id == emp.id,
            OrdemServico.status.in_(["aberta", "em_andamento", "aguardando_peca"])
        ).count()

        faturado_24h = sum(float(o.valor_total or 0) for o in os_24h if o.status in ("concluida", "entregue"))
        pecas_baixas = db.query(Peca).filter(
            Peca.empresa_id == emp.id,
            Peca.quantidade <= Peca.estoque_minimo
        ).all()

        alerta_pecas = ", ".join(f"{p.nome} ({p.quantidade} un)" for p in pecas_baixas[:5]) or "Nenhuma peça crítica"
        data_br = (agora - timedelta(hours=3)).strftime("%d/%m/%Y")

        msg = (
            f"🛠 *RELATÓRIO DIÁRIO — NEXORA OS*\n"
            f"🏢 *Oficina:* {emp.nome}\n"
            f"📅 *Data:* {data_br}\n\n"
            f"📋 *OS abertas nas últimas 24h:* {len(os_24h)}\n"
            f"⏳ *OS em andamento na bancada:* {os_abertas}\n"
            f"💰 *Faturado concluído (24h):* R$ {faturado_24h:,.2f}\n"
            f"⚠️ *Estoque mínimo:* {alerta_pecas}\n\n"
            f"_Enviado automaticamente pela Nuvem NEXORA._"
        )
        try:
            enviar_telegram(token, emp.telegram_chat_id, msg)
            print(f"[OK] Relatorio enviado para {emp.nome} (Chat ID {emp.telegram_chat_id})")
        except Exception as e:
            print(f"[ERRO] Falha ao enviar para {emp.nome}: {e}")

    db.close()

if __name__ == "__main__":
    gerar_e_enviar()
