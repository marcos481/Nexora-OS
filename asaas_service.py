import os
from datetime import date, timedelta
import requests
from dotenv import load_dotenv

load_dotenv()

PLANOS_OS = {
    "essencial": {"nome": "NEXORA OS — Oficina Essencial", "valor": 39.90, "dias": 30},
    "profissional": {"nome": "NEXORA OS — Oficina Profissional", "valor": 59.90, "dias": 30},
    "anual": {"nome": "NEXORA OS — Plano Anual", "valor": 399.00, "dias": 365},
}

def _config_asaas():
    env = os.getenv("NEXORA_ENV", "PRODUCAO").strip().upper()
    if env == "HOMOLOGACAO":
        base = "https://" + "sandbox.asaas" + ".com/api/v3"
        key = os.getenv("ASAAS_API_KEY_SANDBOX", "").strip().strip("'").strip('"')
    else:
        base = "https://" + "api.asaas" + ".com/api/v3"
        key = os.getenv("ASAAS_API_KEY_PRODUCAO", os.getenv("ASAAS_API_KEY", "")).strip().strip("'").strip('"')
    return base, key

def criar_cobranca_asaas(empresa_id: int, empresa_nome: str, email: str, cpf_cnpj: str, plano_key: str) -> dict:
    plano = PLANOS_OS.get(plano_key)
    if not plano:
        raise ValueError("Plano inválido.")

    base, api_key = _config_asaas()
    if not api_key:
        raise RuntimeError("Chave da API Asaas não configurada no servidor.")

    headers = {
        "accept": "application/json",
        "content-type": "application/json",
        "access_token": api_key,
        "User-Agent": "NEXORA-OS/1.0",
    }
    doc_limpo = "".join(ch for ch in (cpf_cnpj or "") if ch.isdigit())

    r_cli = requests.get(f"{base}/customers", params={"email": email}, headers=headers, timeout=15)
    if r_cli.status_code == 401:
        raise RuntimeError("Chave API Asaas inválida ou sem permissão (HTTP 401).")

    clientes = r_cli.json().get("data", []) if r_cli.status_code == 200 else []
    if clientes:
        customer_id = clientes[0]["id"]
    else:
        if len(doc_limpo) not in (11, 14):
            raise RuntimeError("Informe um CPF (11 dígitos) ou CNPJ (14 dígitos) válido no campo acima antes de assinar.")
        payload_cli = {"name": empresa_nome, "email": email, "cpfCnpj": doc_limpo}
        r_new = requests.post(f"{base}/customers", json=payload_cli, headers=headers, timeout=15)
        if r_new.status_code not in (200, 201):
            raise RuntimeError(f"Asaas ({r_new.status_code}): {r_new.text[:250]}")
        customer_id = r_new.json()["id"]

    venc = (date.today() + timedelta(days=3)).isoformat()
    ref_ext = f"nexora_os|emp:{empresa_id}|plano:{plano_key}"
    payload_cob = {
        "customer": customer_id,
        "billingType": "UNDEFINED",
        "value": plano["valor"],
        "dueDate": venc,
        "description": plano["nome"],
        "externalReference": ref_ext,
    }
    r_pay = requests.post(f"{base}/payments", json=payload_cob, headers=headers, timeout=15)
    if r_pay.status_code not in (200, 201):
        raise RuntimeError(f"Asaas Cobrança ({r_pay.status_code}): {r_pay.text[:250]}")

    dados_pay = r_pay.json()
    return {
        "payment_id": dados_pay.get("id"),
        "invoice_url": dados_pay.get("invoiceUrl"),
        "valor": plano["valor"],
        "plano": plano["nome"],
        "vencimento": venc,
    }
