#!/usr/bin/env bash
set -e
cd "$(dirname "$0")"
source venv/bin/activate

echo "1. Validando sintaxe Python..."
python3 -m py_compile models.py main.py frontend.py

echo "2. Auditando links de producao no HTML..."
python3 - << 'PY'
html = open("site/index.html", encoding="utf-8").read()
assert "https://https://" not in html, "ERRO: https:// duplicado encontrado!"
assert "5513974021809" in html, "ERRO: WhatsApp ausente no HTML!"
assert "nexora-os-api.vercel.app" in html, "ERRO: URL da API ausente no HTML!"
assert "termos.html" in html, "ERRO: Link de Termos ausente no HTML!"
print("Todos os links do NEXORA OS estao integros!")
PY

echo "3. Rodando simulacao dos 10 setores..."
python3 simular_testes_nexora_os.py

echo "4. Enviando para GitHub e Vercel..."
git add -A
git commit -m "${1:-chore: atualizacao validada NEXORA OS}" || true
git push
cd site && vercel --prod && cd ..
rm -f site/.env.local
echo "=== PUBLICACAO CONCLUIDA COM SUCESSO ==="
