import os
os.environ["DATABASE_URL"] = "sqlite:///./teste_simulacao_os.db"

from fastapi.testclient import TestClient
from database import Base, engine
from main import app

if os.path.exists("teste_simulacao_os.db"):
    os.remove("teste_simulacao_os.db")

Base.metadata.create_all(bind=engine)
client = TestClient(app)

print("=== INICIANDO SIMULACAO COMPLETA — NEXORA OS ===\n")

# 1. API e Termos
assert client.get("/health").status_code == 200
assert client.get("/termos.html").status_code == 200
print("[OK] 1. API Online e Pagina de Termos/Garantia validada.")

# 2. Cadastro de Oficina e Login JWT
r_cad = client.post("/cadastro/empresa", json={
    "empresa": "Oficina Simulacao Tech",
    "nome": "Marcos Teste",
    "email": "oficina.teste@nexora.com.br",
    "senha": "SenhaForte@2026",
    "telefone_whatsapp": "13974021809"
})
assert r_cad.status_code in (200, 201), f"Erro cadastro: {r_cad.text}"

r_login = client.post("/login", json={"email": "oficina.teste@nexora.com.br", "senha": "SenhaForte@2026"})
assert r_login.status_code == 200, f"Erro login: {r_login.text}"
headers = {"Authorization": f"Bearer {r_login.json()['access_token']}"}
print("[OK] 2. Cadastro de Oficina + Login JWT validados.")

# 3. Setor de Clientes
r_cli = client.post("/clientes", headers=headers, json={
    "nome": "Carlos Eduardo Silva",
    "telefone": "13999887766",
    "documento": "12345678901",
    "observacoes": "Cliente VIP simulacao"
})
assert r_cli.status_code in (200, 201), f"Erro cliente: {r_cli.text}"
cli_id = r_cli.json().get("id") or client.get("/clientes", headers=headers).json()[0]["id"]
print(f"[OK] 3. Setor de Clientes validado (ID {cli_id}).")

# 4. Setor de Estoque de Pecas
r_peca = client.post("/pecas", headers=headers, json={
    "nome": "Tela OLED iPhone 13",
    "codigo": "TELA-IP13",
    "categoria": "Telas",
    "quantidade": 5,
    "estoque_minimo": 2,
    "preco_custo": 220.00,
    "preco_venda": 450.00
})
assert r_peca.status_code in (200, 201), f"Erro peca: {r_peca.text}"
peca_id = r_peca.json().get("id") or client.get("/pecas", headers=headers).json()[0]["id"]
print(f"[OK] 4. Setor de Estoque de Pecas validado (ID {peca_id}, estoque inicial: 5).")

# 5. Setor de Ordens de Servico + Baixa Automatica de Estoque
r_os = client.post("/ordens-servico", headers=headers, json={
    "cliente_id": cli_id,
    "equipamento": "Smartphone iPhone 13",
    "marca_modelo": "Apple iPhone 13 128GB",
    "numero_serie_imei": "356789012345678",
    "acessorios_deixados": "Capinha transparente",
    "defeito_relatado": "Tela trincada sem imagem",
    "laudo_tecnico": "Substituicao do modulo frontal OLED",
    "valor_mao_obra": 150.00,
    "garantia_dias": 90,
    "itens": [{"peca_id": peca_id, "descricao": "Tela OLED iPhone 13", "quantidade": 1, "valor_unitario": 450.00}]
})
assert r_os.status_code in (200, 201), f"Erro OS: {r_os.text}"
os_data = client.get("/ordens-servico", headers=headers).json()[0]
os_id, num_os = os_data["id"], os_data["numero_os"]
peca_pos = [p for p in client.get("/pecas", headers=headers).json() if p["id"] == peca_id][0]
assert peca_pos["quantidade"] == 4
print(f"[OK] 5. Setor de OS validado (OS #{num_os:04d}, Total R$ {os_data['valor_total']:.2f}, Estoque: 5 -> 4).")

# 6. Atualizacao de Status + Geracao de PDF Juridico com Termo de Garantia
assert client.patch(f"/ordens-servico/{os_id}", headers=headers, json={"status": "entregue"}).status_code == 200
r_pdf = client.get(f"/ordens-servico/{os_id}/pdf", headers=headers)
assert r_pdf.status_code == 200 and r_pdf.content.startswith(b"%PDF")
print(f"[OK] 6. PDF Juridico da OS com Termo de Garantia gerado ({len(r_pdf.content)} bytes).")

# 7. Portal de Consulta Publica da OS pelo Cliente
assert client.get(f"/consulta-os/{num_os}", params={"telefone_final": "7766"}).status_code == 200
print("[OK] 7. Portal de Consulta Publica da OS validado.")

# 8. Setor Financeiro
r_fin = client.get("/financeiro/resumo", headers=headers)
assert r_fin.status_code == 200
print(f"[OK] 8. Setor Financeiro validado: {r_fin.json()}")

# 9. Setor LGPD
r_lgpd = client.post("/lgpd/solicitacoes", headers=headers, json={
    "titular_nome": "Carlos Eduardo Silva",
    "titular_email": "carlos@cliente.com",
    "tipo_solicitacao": "acesso_dados",
    "descricao": "Copia dos dados cadastrais."
})
assert r_lgpd.status_code == 200
sol_id = r_lgpd.json()["id"]
assert client.patch(f"/lgpd/solicitacoes/{sol_id}", headers=headers, json={"status": "concluida", "observacao": "Atendido."}).status_code == 200
print(f"[OK] 9. Modulo LGPD validado (Protocolo {r_lgpd.json()['protocolo']}).")

# 10. Setor de Assinaturas
r_ass = client.get("/pagamentos/minha-assinatura", headers=headers)
assert r_ass.status_code == 200
print(f"[OK] 10. Setor de Assinaturas validado (Status: {r_ass.json().get('status')}).")

print("\n=== TODOS OS 10 SETORES DO NEXORA OS FORAM APROVADOS COM SUCESSO! ===")
if os.path.exists("teste_simulacao_os.db"):
    os.remove("teste_simulacao_os.db")
