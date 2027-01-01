from fastapi.staticfiles import StaticFiles
import io
from datetime import datetime, timedelta
from typing import List, Optional
from fastapi import Depends, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, RedirectResponse, StreamingResponse
from pydantic import BaseModel, Field
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.pdfgen import canvas
from sqlalchemy import text, func
from sqlalchemy.orm import Session

from auth import criar_hash_senha, criar_token_acesso, usuario_autenticado, verificar_senha
from database import Base, engine, get_db
from models import Assinatura, SolicitacaoLGPD, Cliente, Empresa, ItemOS, OrdemServico, PecaEstoque, Usuario

Base.metadata.create_all(bind=engine)

try:
    with engine.begin() as _conn:
        _conn.execute(text("ALTER TABLE empresas ADD COLUMN IF NOT EXISTS telegram_chat_id VARCHAR(60)"))
except Exception:
    pass


app = FastAPI(title="NEXORA OS API", version="1.0.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class CadastroEmpresaReq(BaseModel):
    empresa: str = Field(..., min_length=2, max_length=150)
    nome: str = Field(..., min_length=2, max_length=150)
    email: str = Field(..., min_length=5, max_length=200)
    senha: str = Field(..., min_length=6, max_length=72)
    telefone_whatsapp: Optional[str] = None
    utm_source: Optional[str] = None
    utm_medium: Optional[str] = None
    utm_campaign: Optional[str] = None


class LoginReq(BaseModel):
    email: str
    senha: str


class ClienteReq(BaseModel):
    nome: str = Field(..., min_length=2, max_length=150)
    telefone: str = Field(..., min_length=8, max_length=30)
    documento: Optional[str] = None
    observacoes: Optional[str] = None


class PecaReq(BaseModel):
    nome: str = Field(..., min_length=2, max_length=150)
    codigo: Optional[str] = None
    categoria: str = "Geral"
    quantidade: int = Field(default=0, ge=0)
    estoque_minimo: int = Field(default=2, ge=0)
    preco_custo: float = Field(default=0.0, ge=0)
    preco_venda: float = Field(default=0.0, ge=0)


class ItemOSReq(BaseModel):
    peca_id: Optional[int] = None
    descricao: str
    quantidade: int = Field(default=1, ge=1)
    valor_unitario: float = Field(default=0.0, ge=0)


class OrdemServicoReq(BaseModel):
    cliente_id: int
    equipamento: str = Field(..., min_length=2, max_length=120)
    marca_modelo: Optional[str] = None
    numero_serie_imei: Optional[str] = None
    acessorios_deixados: Optional[str] = None
    defeito_relatado: str = Field(..., min_length=3)
    laudo_tecnico: Optional[str] = None
    status: str = "aberta"
    valor_mao_obra: float = Field(default=0.0, ge=0)
    desconto: float = Field(default=0.0, ge=0)
    garantia_dias: int = Field(default=90, ge=0)
    previsao_entrega: Optional[str] = None
    itens: List[ItemOSReq] = []


class AtualizarStatusOSReq(BaseModel):
    status: str
    laudo_tecnico: Optional[str] = None
    valor_mao_obra: Optional[float] = None
    desconto: Optional[float] = None


@app.get("/", response_class=HTMLResponse)
def raiz():
    with open("site/index.html", encoding="utf-8") as f:
        return f.read()

@app.get("/health")
def health():
    return {"sistema": "NEXORA OS", "status": "online", "versao": "1.0.0"}


@app.post("/cadastro/empresa")
def cadastrar_empresa(dados: CadastroEmpresaReq, db: Session = Depends(get_db)):
    email = dados.email.strip().lower()
    if db.query(Usuario).filter(Usuario.email == email).first():
        raise HTTPException(status_code=409, detail="Este e-mail já está cadastrado.")

    agora = datetime.utcnow()
    empresa = Empresa(
        nome=dados.empresa.strip(),
        telefone_whatsapp=(dados.telefone_whatsapp or "").strip() or None,
    )
    db.add(empresa)
    db.flush()

    usuario = Usuario(
        empresa_id=empresa.id,
        nome=dados.nome.strip(),
        email=email,
        senha_hash=criar_hash_senha(dados.senha),
        perfil="superadmin" if empresa.id == 1 else "admin",
    )
    db.add(usuario)

    utm_parts = [
        (dados.utm_source or "").strip()[:10],
        (dados.utm_medium or "").strip()[:8],
        (dados.utm_campaign or "").strip()[:10],
    ]
    utm_tag = "|".join([p for p in utm_parts if p])
    origem = f"utm|{utm_tag}"[:60] if utm_tag else "teste_gratuito"

    db.add(Assinatura(
        empresa_id=empresa.id,
        plano="profissional",
        status="ativo",
        valor=59.90,
        origem=origem,
        data_inicio=agora,
        data_fim=agora + timedelta(days=7),
    ))
    db.commit()
    return {"mensagem": "Oficina cadastrada com sucesso! Teste gratuito de 7 dias liberado.", "empresa_id": empresa.id}


@app.post("/login")
def login(dados: LoginReq, db: Session = Depends(get_db)):
    email = dados.email.strip().lower()
    usuario = db.query(Usuario).filter(Usuario.email == email, Usuario.ativo == True).first()
    if not usuario or not verificar_senha(dados.senha, usuario.senha_hash):
        raise HTTPException(status_code=401, detail="E-mail ou senha inválidos.")

    empresa = db.query(Empresa).filter(Empresa.id == usuario.empresa_id).first()
    return {
        "access_token": criar_token_acesso(usuario),
        "token_type": "bearer",
        "usuario": {
            "id": usuario.id,
            "nome": usuario.nome,
            "email": usuario.email,
            "perfil": usuario.perfil,
            "empresa_id": usuario.empresa_id,
            "empresa_nome": empresa.nome if empresa else "Oficina",
        },
    }


@app.get("/clientes")
def listar_clientes(usuario: Usuario = Depends(usuario_autenticado), db: Session = Depends(get_db)):
    clientes = db.query(Cliente).filter(Cliente.empresa_id == usuario.empresa_id).order_by(Cliente.nome.asc()).all()
    return [{"id": c.id, "nome": c.nome, "telefone": c.telefone, "documento": c.documento or "", "observacoes": c.observacoes or ""} for c in clientes]


@app.post("/clientes")
def criar_cliente(dados: ClienteReq, usuario: Usuario = Depends(usuario_autenticado), db: Session = Depends(get_db)):
    cliente = Cliente(
        empresa_id=usuario.empresa_id,
        nome=dados.nome.strip(),
        telefone=dados.telefone.strip(),
        documento=(dados.documento or "").strip() or None,
        observacoes=(dados.observacoes or "").strip() or None,
    )
    db.add(cliente)
    db.commit()
    db.refresh(cliente)
    return {"id": cliente.id, "nome": cliente.nome, "telefone": cliente.telefone}


@app.get("/pecas")
def listar_pecas(usuario: Usuario = Depends(usuario_autenticado), db: Session = Depends(get_db)):
    pecas = db.query(PecaEstoque).filter(PecaEstoque.empresa_id == usuario.empresa_id).order_by(PecaEstoque.nome.asc()).all()
    return [
        {
            "id": p.id,
            "nome": p.nome,
            "codigo": p.codigo or "",
            "categoria": p.categoria,
            "quantidade": p.quantidade,
            "estoque_minimo": p.estoque_minimo,
            "preco_custo": p.preco_custo,
            "preco_venda": p.preco_venda,
            "estoque_baixo": p.quantidade <= p.estoque_minimo,
        }
        for p in pecas
    ]


@app.post("/pecas")
def criar_peca(dados: PecaReq, usuario: Usuario = Depends(usuario_autenticado), db: Session = Depends(get_db)):
    peca = PecaEstoque(
        empresa_id=usuario.empresa_id,
        nome=dados.nome.strip(),
        codigo=(dados.codigo or "").strip() or None,
        categoria=dados.categoria.strip() or "Geral",
        quantidade=dados.quantidade,
        estoque_minimo=dados.estoque_minimo,
        preco_custo=dados.preco_custo,
        preco_venda=dados.preco_venda,
    )
    db.add(peca)
    db.commit()
    db.refresh(peca)
    return {"id": peca.id, "nome": peca.nome, "quantidade": peca.quantidade}


@app.get("/ordens-servico")
def listar_ordens_servico(usuario: Usuario = Depends(usuario_autenticado), db: Session = Depends(get_db)):
    ordens = db.query(OrdemServico).filter(OrdemServico.empresa_id == usuario.empresa_id).order_by(OrdemServico.numero_os.desc()).all()
    return [
        {
            "id": o.id,
            "numero_os": o.numero_os,
            "cliente_id": o.cliente_id,
            "cliente_nome": o.cliente.nome if o.cliente else "-",
            "cliente_telefone": o.cliente.telefone if o.cliente else "",
            "equipamento": o.equipamento,
            "marca_modelo": o.marca_modelo or "",
            "numero_serie_imei": o.numero_serie_imei or "",
            "acessorios_deixados": o.acessorios_deixados or "",
            "defeito_relatado": o.defeito_relatado,
            "laudo_tecnico": o.laudo_tecnico or "",
            "status": o.status,
            "valor_mao_obra": o.valor_mao_obra,
            "valor_pecas": o.valor_pecas,
            "desconto": o.desconto,
            "valor_total": o.valor_total,
            "garantia_dias": o.garantia_dias,
            "previsao_entrega": o.previsao_entrega or "",
            "data_entrada": o.data_entrada.strftime("%d/%m/%Y %H:%M"),
        }
        for o in ordens
    ]


@app.post("/ordens-servico")
def criar_ordem_servico(dados: OrdemServicoReq, usuario: Usuario = Depends(usuario_autenticado), db: Session = Depends(get_db)):
    cliente = db.query(Cliente).filter(Cliente.id == dados.cliente_id, Cliente.empresa_id == usuario.empresa_id).first()
    if not cliente:
        raise HTTPException(status_code=404, detail="Cliente não encontrado.")

    ultimo_num = db.query(func.max(OrdemServico.numero_os)).filter(OrdemServico.empresa_id == usuario.empresa_id).scalar() or 0

    nova_os = OrdemServico(
        numero_os=ultimo_num + 1,
        empresa_id=usuario.empresa_id,
        cliente_id=cliente.id,
        tecnico_id=usuario.id,
        equipamento=dados.equipamento.strip(),
        marca_modelo=(dados.marca_modelo or "").strip() or None,
        numero_serie_imei=(dados.numero_serie_imei or "").strip() or None,
        acessorios_deixados=(dados.acessorios_deixados or "").strip() or None,
        defeito_relatado=dados.defeito_relatado.strip(),
        laudo_tecnico=(dados.laudo_tecnico or "").strip() or None,
        status=dados.status,
        valor_mao_obra=dados.valor_mao_obra,
        desconto=dados.desconto,
        garantia_dias=dados.garantia_dias,
        previsao_entrega=(dados.previsao_entrega or "").strip() or None,
    )
    db.add(nova_os)
    db.flush()

    total_pecas = 0.0
    for item in dados.itens:
        if item.peca_id:
            peca = db.query(PecaEstoque).filter(PecaEstoque.id == item.peca_id, PecaEstoque.empresa_id == usuario.empresa_id).first()
            if not peca:
                raise HTTPException(status_code=404, detail=f"Peça ID {item.peca_id} não encontrada.")
            if peca.quantidade < item.quantidade:
                raise HTTPException(status_code=400, detail=f"Estoque insuficiente para '{peca.nome}'.")
            peca.quantidade -= item.quantidade

        sub = round(item.quantidade * item.valor_unitario, 2)
        total_pecas += sub
        db.add(ItemOS(
            os_id=nova_os.id,
            peca_id=item.peca_id,
            descricao=item.descricao.strip(),
            quantidade=item.quantidade,
            valor_unitario=item.valor_unitario,
            subtotal=sub,
        ))

    nova_os.valor_pecas = round(total_pecas, 2)
    nova_os.valor_total = max(0.0, round(nova_os.valor_mao_obra + nova_os.valor_pecas - nova_os.desconto, 2))
    db.commit()
    db.refresh(nova_os)
    return {"id": nova_os.id, "numero_os": nova_os.numero_os, "valor_total": nova_os.valor_total}


@app.patch("/ordens-servico/{os_id}")
def atualizar_ordem_servico(os_id: int, dados: AtualizarStatusOSReq, usuario: Usuario = Depends(usuario_autenticado), db: Session = Depends(get_db)):
    ordem = db.query(OrdemServico).filter(OrdemServico.id == os_id, OrdemServico.empresa_id == usuario.empresa_id).first()
    if not ordem:
        raise HTTPException(status_code=404, detail="Ordem de Serviço não encontrada.")

    ordem.status = dados.status
    if dados.laudo_tecnico is not None:
        ordem.laudo_tecnico = dados.laudo_tecnico.strip()
    if dados.valor_mao_obra is not None:
        ordem.valor_mao_obra = max(0.0, dados.valor_mao_obra)
    if dados.desconto is not None:
        ordem.desconto = max(0.0, dados.desconto)

    if dados.status == "pronta" and not ordem.data_conclusao:
        ordem.data_conclusao = datetime.utcnow()
    if dados.status == "entregue" and not ordem.data_entrega:
        ordem.data_entrega = datetime.utcnow()

    ordem.valor_total = max(0.0, round(ordem.valor_mao_obra + ordem.valor_pecas - ordem.desconto, 2))
    db.commit()
    return {"mensagem": f"OS #{ordem.numero_os:04d} atualizada.", "valor_total": ordem.valor_total}


@app.get("/ordens-servico/{os_id}/pdf")
def gerar_pdf_os(os_id: int, usuario: Usuario = Depends(usuario_autenticado), db: Session = Depends(get_db)):
    ordem = db.query(OrdemServico).filter(OrdemServico.id == os_id, OrdemServico.empresa_id == usuario.empresa_id).first()
    if not ordem:
        raise HTTPException(status_code=404, detail="Ordem de Serviço não encontrada.")

    empresa = db.query(Empresa).filter(Empresa.id == usuario.empresa_id).first()
    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=A4)
    largura, altura = A4

    c.setFillColor(colors.HexColor("#0f172a"))
    c.rect(0, altura - 34 * mm, largura, 34 * mm, fill=1, stroke=0)
    c.setFillColor(colors.white)
    c.setFont("Helvetica-Bold", 16)
    c.drawString(16 * mm, altura - 15 * mm, (empresa.nome if empresa else "NEXORA OS").upper())
    c.setFont("Helvetica", 9.5)
    c.setFillColor(colors.HexColor("#93c5fd"))
    tel_emp = empresa.telefone_whatsapp if (empresa and empresa.telefone_whatsapp) else "Sistema NEXORA OS"
    c.drawString(16 * mm, altura - 22 * mm, f"Contato: {tel_emp}")

    c.setFillColor(colors.white)
    c.setFont("Helvetica-Bold", 14)
    c.drawRightString(largura - 16 * mm, altura - 15 * mm, f"ORDEM DE SERVIÇO #{ordem.numero_os:04d}")
    c.setFont("Helvetica", 9.5)
    c.drawRightString(largura - 16 * mm, altura - 22 * mm, f"Entrada: {ordem.data_entrada.strftime('%d/%m/%Y %H:%M')}")
    c.drawRightString(largura - 16 * mm, altura - 28 * mm, f"Status: {ordem.status.upper()}")

    y = altura - 46 * mm
    c.setFillColor(colors.HexColor("#1e293b"))
    c.setFont("Helvetica-Bold", 11)
    c.drawString(16 * mm, y, "1. DADOS DO CLIENTE")
    y -= 6 * mm
    c.setFont("Helvetica", 10)
    c.drawString(16 * mm, y, f"Cliente: {ordem.cliente.nome if ordem.cliente else '-'}")
    c.drawString(115 * mm, y, f"Telefone/WhatsApp: {ordem.cliente.telefone if ordem.cliente else '-'}")

    y -= 10 * mm
    c.setFont("Helvetica-Bold", 11)
    c.drawString(16 * mm, y, "2. EQUIPAMENTO / VEÍCULO")
    y -= 6 * mm
    c.setFont("Helvetica", 10)
    c.drawString(16 * mm, y, f"Equipamento: {ordem.equipamento} | Marca/Modelo: {ordem.marca_modelo or '-'}")
    y -= 5.5 * mm
    c.drawString(16 * mm, y, f"Série/IMEI/Placa: {ordem.numero_serie_imei or '-'} | Acessórios: {ordem.acessorios_deixados or '-'}")

    y -= 10 * mm
    c.setFont("Helvetica-Bold", 11)
    c.drawString(16 * mm, y, "3. DEFEITO E LAUDO TÉCNICO")
    y -= 6 * mm
    c.setFont("Helvetica", 10)
    c.drawString(16 * mm, y, f"Defeito: {ordem.defeito_relatado[:95]}")
    y -= 5.5 * mm
    c.drawString(16 * mm, y, f"Laudo: {(ordem.laudo_tecnico or 'Em avaliação técnica')[:95]}")

    y -= 11 * mm
    c.setFont("Helvetica-Bold", 11)
    c.drawString(16 * mm, y, "4. PEÇAS E SERVIÇOS")
    y -= 6 * mm
    c.setFont("Helvetica-Bold", 9.5)
    c.drawString(16 * mm, y, "Descrição")
    c.drawRightString(145 * mm, y, "Qtd")
    c.drawRightString(170 * mm, y, "Unit. (R$)")
    c.drawRightString(largura - 16 * mm, y, "Subtotal (R$)")
    y -= 2 * mm
    c.line(16 * mm, y, largura - 16 * mm, y)
    y -= 5 * mm

    c.setFont("Helvetica", 9.5)
    for it in ordem.itens:
        c.drawString(16 * mm, y, it.descricao[:55])
        c.drawRightString(145 * mm, y, str(it.quantidade))
        c.drawRightString(170 * mm, y, f"{it.valor_unitario:.2f}")
        c.drawRightString(largura - 16 * mm, y, f"{it.subtotal:.2f}")
        y -= 5.5 * mm

    if ordem.valor_mao_obra > 0:
        c.drawString(16 * mm, y, "Mão de Obra / Serviço Técnico")
        c.drawRightString(145 * mm, y, "1")
        c.drawRightString(170 * mm, y, f"{ordem.valor_mao_obra:.2f}")
        c.drawRightString(largura - 16 * mm, y, f"{ordem.valor_mao_obra:.2f}")
        y -= 5.5 * mm

    y -= 4 * mm
    c.line(16 * mm, y, largura - 16 * mm, y)
    y -= 6 * mm
    c.setFont("Helvetica-Bold", 11)
    c.drawRightString(largura - 16 * mm, y, f"TOTAL DA OS: R$ {ordem.valor_total:.2f}")

    y -= 10 * mm
    c.setFillColor(colors.HexColor("#0f172a"))
    c.setFont("Helvetica-Bold", 10)
    c.drawString(16 * mm, y, f"5. TERMO DE GARANTIA E CONDIÇÕES DO SERVIÇO ({ordem.garantia_dias} DIAS)")
    y -= 5 * mm
    c.setFont("Helvetica", 8.2)
    c.setFillColor(colors.HexColor("#334155"))
    clausulas = [
        f"• Prazo: Garantia de {ordem.garantia_dias} dias corridos a partir da entrega, cobrindo defeitos no serviço executado e nas peças substituídas.",
        "• Exclusões: Não cobre mau uso, quedas, impacto, oxidação/líquidos, descarga elétrica, violação de lacre ou intervenção de terceiros.",
        "• Dados e Backup: A oficina não se responsabiliza por perda de arquivos/dados armazenados no equipamento; recomenda-se backup prévio.",
        "• Retirada: Equipamentos não retirados em até 90 dias após a conclusão poderão sofrer cobrança de guarda ou destinação legal."
    ]
    for cl in clausulas:
        c.drawString(16 * mm, y, cl[:118])
        y -= 4.3 * mm

    y -= 18 * mm
    c.setStrokeColor(colors.HexColor("#64748b"))
    c.line(16 * mm, y, 90 * mm, y)
    c.line(115 * mm, y, largura - 16 * mm, y)
    y -= 4 * mm
    c.drawString(28 * mm, y, "Assinatura do Técnico / Oficina")
    c.drawString(132 * mm, y, "Assinatura do Cliente")

    c.showPage()
    c.save()
    buf.seek(0)
    return StreamingResponse(buf, media_type="application/pdf", headers={"Content-Disposition": f"inline; filename=OS_{ordem.numero_os:04d}.pdf"})

@app.get("/consulta-os/{numero_os}")
def consultar_os_publica(numero_os: int, telefone_final: str, db: Session = Depends(get_db)):
    digitos = "".join(ch for ch in telefone_final if ch.isdigit())
    if len(digitos) < 4:
        raise HTTPException(status_code=400, detail="Informe os 4 últimos dígitos do telefone cadastrado.")

    ordens = db.query(OrdemServico).filter(OrdemServico.numero_os == numero_os).all()
    for o in ordens:
        tel_cli = "".join(ch for ch in (o.cliente.telefone if o.cliente else "") if ch.isdigit())
        if tel_cli.endswith(digitos[-4:]):
            emp = db.query(Empresa).filter(Empresa.id == o.empresa_id).first()
            return {
                "oficina": emp.nome if emp else "Oficina",
                "numero_os": o.numero_os,
                "equipamento": o.equipamento,
                "marca_modelo": o.marca_modelo or "-",
                "status": o.status,
                "laudo_tecnico": o.laudo_tecnico or "Em análise técnica.",
                "valor_total": o.valor_total,
                "garantia_dias": o.garantia_dias,
                "data_entrada": o.data_entrada.strftime("%d/%m/%Y %H:%M"),
            }
    raise HTTPException(status_code=404, detail="Ordem de Serviço não encontrada para este telefone.")

@app.get("/financeiro/resumo")
def resumo_financeiro(usuario: Usuario = Depends(usuario_autenticado), db: Session = Depends(get_db)):
    ordens = db.query(OrdemServico).filter(OrdemServico.empresa_id == usuario.empresa_id).all()
    concluidas = [o for o in ordens if o.status in ("pronta", "entregue")]
    abertas = [o for o in ordens if o.status in ("aberta", "em_analise", "aguardando_aprovacao", "em_execucao")]

    faturado = sum(o.valor_total for o in concluidas)
    mao_obra = sum(o.valor_mao_obra for o in concluidas)
    pecas = sum(o.valor_pecas for o in concluidas)
    a_receber = sum(o.valor_total for o in abertas)
    ticket_medio = (faturado / len(concluidas)) if concluidas else 0.0

    return {
        "total_os_concluidas": len(concluidas),
        "total_os_abertas": len(abertas),
        "faturado_total": round(faturado, 2),
        "faturado_mao_obra": round(mao_obra, 2),
        "faturado_pecas": round(pecas, 2),
        "valor_em_andamento": round(a_receber, 2),
        "ticket_medio": round(ticket_medio, 2),
    }

@app.post("/ordens-servico/{os_id}/itens")
def adicionar_item_os(
    os_id: int,
    item: ItemOSReq,
    usuario: Usuario = Depends(usuario_autenticado),
    db: Session = Depends(get_db),
):
    ordem = db.query(OrdemServico).filter(OrdemServico.id == os_id, OrdemServico.empresa_id == usuario.empresa_id).first()
    if not ordem:
        raise HTTPException(status_code=404, detail="Ordem de Serviço não encontrada.")

    if item.peca_id:
        peca = db.query(PecaEstoque).filter(PecaEstoque.id == item.peca_id, PecaEstoque.empresa_id == usuario.empresa_id).first()
        if not peca:
            raise HTTPException(status_code=404, detail="Peça não encontrada no estoque.")
        if peca.quantidade < item.quantidade:
            raise HTTPException(status_code=400, detail=f"Estoque insuficiente para '{peca.nome}' (disponível: {peca.quantidade}).")
        peca.quantidade -= item.quantidade

    sub = round(item.quantidade * item.valor_unitario, 2)
    db.add(ItemOS(
        os_id=ordem.id,
        peca_id=item.peca_id,
        descricao=item.descricao.strip(),
        quantidade=item.quantidade,
        valor_unitario=item.valor_unitario,
        subtotal=sub,
    ))
    ordem.valor_pecas = round((ordem.valor_pecas or 0.0) + sub, 2)
    ordem.valor_total = max(0.0, round(ordem.valor_mao_obra + ordem.valor_pecas - ordem.desconto, 2))
    db.commit()
    return {"mensagem": f"Peça '{item.descricao}' adicionada à OS #{ordem.numero_os:04d}.", "valor_total": ordem.valor_total}

class EditarPecaReq(BaseModel):
    nome: str = Field(..., min_length=2, max_length=150)
    codigo: Optional[str] = None
    categoria: str = "Geral"
    quantidade: int = Field(default=0, ge=0)
    estoque_minimo: int = Field(default=2, ge=0)
    preco_custo: float = Field(default=0.0, ge=0)
    preco_venda: float = Field(default=0.0, ge=0)

class EditarOSCompletaReq(BaseModel):
    equipamento: Optional[str] = None
    marca_modelo: Optional[str] = None
    numero_serie_imei: Optional[str] = None
    acessorios_deixados: Optional[str] = None
    defeito_relatado: Optional[str] = None
    laudo_tecnico: Optional[str] = None
    status: Optional[str] = None
    valor_mao_obra: Optional[float] = None
    desconto: Optional[float] = None
    garantia_dias: Optional[int] = None

@app.put("/pecas/{peca_id}")
def editar_peca(peca_id: int, dados: EditarPecaReq, usuario: Usuario = Depends(usuario_autenticado), db: Session = Depends(get_db)):
    peca = db.query(PecaEstoque).filter(PecaEstoque.id == peca_id, PecaEstoque.empresa_id == usuario.empresa_id).first()
    if not peca:
        raise HTTPException(status_code=404, detail="Peça não encontrada.")
    peca.nome = dados.nome.strip()
    peca.codigo = (dados.codigo or "").strip() or None
    peca.categoria = dados.categoria.strip() or "Geral"
    peca.quantidade = dados.quantidade
    peca.estoque_minimo = dados.estoque_minimo
    peca.preco_custo = dados.preco_custo
    peca.preco_venda = dados.preco_venda
    db.commit()
    return {"mensagem": f"Peça '{peca.nome}' atualizada com sucesso."}

@app.put("/ordens-servico/{os_id}/editar")
def editar_os_completa(os_id: int, dados: EditarOSCompletaReq, usuario: Usuario = Depends(usuario_autenticado), db: Session = Depends(get_db)):
    ordem = db.query(OrdemServico).filter(OrdemServico.id == os_id, OrdemServico.empresa_id == usuario.empresa_id).first()
    if not ordem:
        raise HTTPException(status_code=404, detail="Ordem de Serviço não encontrada.")
    if dados.equipamento is not None and dados.equipamento.strip():
        ordem.equipamento = dados.equipamento.strip()
    if dados.marca_modelo is not None:
        ordem.marca_modelo = dados.marca_modelo.strip() or None
    if dados.numero_serie_imei is not None:
        ordem.numero_serie_imei = dados.numero_serie_imei.strip() or None
    if dados.acessorios_deixados is not None:
        ordem.acessorios_deixados = dados.acessorios_deixados.strip() or None
    if dados.defeito_relatado is not None and dados.defeito_relatado.strip():
        ordem.defeito_relatado = dados.defeito_relatado.strip()
    if dados.laudo_tecnico is not None:
        ordem.laudo_tecnico = dados.laudo_tecnico.strip() or None
    if dados.status is not None:
        ordem.status = dados.status
        if dados.status == "pronta" and not ordem.data_conclusao:
            ordem.data_conclusao = datetime.utcnow()
        if dados.status == "entregue" and not ordem.data_entrega:
            ordem.data_entrega = datetime.utcnow()
    if dados.valor_mao_obra is not None:
        ordem.valor_mao_obra = max(0.0, dados.valor_mao_obra)
    if dados.desconto is not None:
        ordem.desconto = max(0.0, dados.desconto)
    if dados.garantia_dias is not None:
        ordem.garantia_dias = max(0, dados.garantia_dias)

    ordem.valor_total = max(0.0, round(ordem.valor_mao_obra + ordem.valor_pecas - ordem.desconto, 2))
    db.commit()
    return {"mensagem": f"OS #{ordem.numero_os:04d} editada com sucesso!", "valor_total": ordem.valor_total}

import hmac
import os
from fastapi import Header, Request
from asaas_service import PLANOS_OS, criar_cobranca_asaas

class CheckoutOSReq(BaseModel):
    plano: str = "profissional"
    cpf_cnpj: Optional[str] = None

@app.get("/pagamentos/minha-assinatura")
def minha_assinatura(usuario: Usuario = Depends(usuario_autenticado), db: Session = Depends(get_db)):
    ass = db.query(Assinatura).filter(Assinatura.empresa_id == usuario.empresa_id).order_by(Assinatura.id.desc()).first()
    if not ass:
        return {"plano": "nenhum", "status": "inativo", "dias_restantes": 0, "data_fim": "-"}
    dias = max(0, (ass.data_fim - datetime.utcnow()).days)
    return {
        "plano": ass.plano,
        "status": "ativo" if ass.data_fim >= datetime.utcnow() else "expirado",
        "valor": ass.valor,
        "dias_restantes": dias,
        "data_fim": ass.data_fim.strftime("%d/%m/%Y"),
    }

@app.post("/pagamentos/checkout")
def iniciar_checkout_os(dados: CheckoutOSReq, usuario: Usuario = Depends(usuario_autenticado), db: Session = Depends(get_db)):
    emp = db.query(Empresa).filter(Empresa.id == usuario.empresa_id).first()
    try:
        res = criar_cobranca_asaas(
            empresa_id=usuario.empresa_id,
            empresa_nome=emp.nome if emp else usuario.nome,
            email=usuario.email,
            cpf_cnpj=dados.cpf_cnpj or (emp.documento if emp else ""),
            plano_key=dados.plano.strip().lower(),
        )
        return res
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@app.post("/pagamentos/webhook/asaas")
async def webhook_asaas_os(
    request: Request,
    token: Optional[str] = Header(default=None, alias="asaas-access-token"),
    db: Session = Depends(get_db),
):
    token_cfg = os.getenv("ASAAS_WEBHOOK_TOKEN", "").strip()
    if not token_cfg or not token or not hmac.compare_digest(token, token_cfg):
        raise HTTPException(status_code=401, detail="Webhook não autorizado.")

    body = await request.json()
    evento = body.get("event", "")
    payment = body.get("payment") or {}
    ref = payment.get("externalReference", "")

    if evento in ("PAYMENT_RECEIVED", "PAYMENT_CONFIRMED") and ref.startswith("nexora_os|"):
        partes = dict(item.split(":", 1) for item in ref.split("|")[1:] if ":" in item)
        emp_id = int(partes.get("emp", 0))
        plano_key = partes.get("plano", "profissional")
        plano_info = PLANOS_OS.get(plano_key, PLANOS_OS["profissional"])

        if emp_id > 0:
            ass = db.query(Assinatura).filter(Assinatura.empresa_id == emp_id).order_by(Assinatura.id.desc()).first()
            base_dt = ass.data_fim if (ass and ass.data_fim > datetime.utcnow()) else datetime.utcnow()
            nova_fim = base_dt + timedelta(days=plano_info["dias"])
            if ass:
                ass.plano = plano_key
                ass.status = "ativo"
                ass.valor = plano_info["valor"]
                ass.origem = "asaas_producao"
                ass.data_fim = nova_fim
            else:
                db.add(Assinatura(
                    empresa_id=emp_id,
                    plano=plano_key,
                    status="ativo",
                    valor=plano_info["valor"],
                    origem="asaas_producao",
                    data_inicio=datetime.utcnow(),
                    data_fim=nova_fim,
                ))
            db.commit()
            return {"ok": True, "ativado": True, "empresa_id": emp_id, "plano": plano_key}

    return {"ok": True, "ativado": False, "evento": evento}


class CriarSolicitacaoLGPDReq(BaseModel):
    titular_nome: str
    titular_email: Optional[str] = None
    tipo_solicitacao: str
    descricao: Optional[str] = None


class AtualizarSolicitacaoLGPDReq(BaseModel):
    status: str
    observacao: Optional[str] = None


@app.get("/lgpd/solicitacoes")
def listar_solicitacoes_lgpd(usuario: Usuario = Depends(usuario_autenticado), db: Session = Depends(get_db)):
    itens = (
        db.query(SolicitacaoLGPD)
        .filter(SolicitacaoLGPD.empresa_id == usuario.empresa_id)
        .order_by(SolicitacaoLGPD.id.desc())
        .all()
    )
    return {
        "solicitacoes": [
            {
                "id": s.id,
                "protocolo": s.protocolo,
                "titular_nome": s.titular_nome,
                "titular_email": s.titular_email,
                "tipo_solicitacao": s.tipo_solicitacao,
                "descricao": s.descricao,
                "status": s.status,
                "observacao": s.observacao,
                "criado_em": s.criado_em.strftime("%d/%m/%Y %H:%M"),
            }
            for s in itens
        ]
    }


@app.post("/lgpd/solicitacoes")
def criar_solicitacao_lgpd(dados: CriarSolicitacaoLGPDReq, usuario: Usuario = Depends(usuario_autenticado), db: Session = Depends(get_db)):
    if not dados.titular_nome.strip():
        raise HTTPException(status_code=400, detail="Informe o nome do titular.")
    prot = f"LGPD-{usuario.empresa_id}-{int(datetime.utcnow().timestamp())}"
    nova = SolicitacaoLGPD(
        empresa_id=usuario.empresa_id,
        protocolo=prot,
        titular_nome=dados.titular_nome.strip(),
        titular_email=dados.titular_email.strip() if dados.titular_email else None,
        tipo_solicitacao=dados.tipo_solicitacao.strip(),
        descricao=dados.descricao.strip() if dados.descricao else None,
        status="em_analise",
    )
    db.add(nova)
    db.commit()
    db.refresh(nova)
    return {"mensagem": "Solicitação LGPD registrada.", "protocolo": nova.protocolo, "id": nova.id}


@app.patch("/lgpd/solicitacoes/{sol_id}")
def atualizar_solicitacao_lgpd(sol_id: int, dados: AtualizarSolicitacaoLGPDReq, usuario: Usuario = Depends(usuario_autenticado), db: Session = Depends(get_db)):
    sol = db.query(SolicitacaoLGPD).filter(SolicitacaoLGPD.id == sol_id, SolicitacaoLGPD.empresa_id == usuario.empresa_id).first()
    if not sol:
        raise HTTPException(status_code=404, detail="Solicitação não encontrada.")
    sol.status = dados.status.strip()
    if dados.observacao is not None:
        sol.observacao = dados.observacao.strip() or None
    sol.atualizado_em = datetime.utcnow()
    db.commit()
    return {"mensagem": "Solicitação atualizada com sucesso."}


@app.get("/termos.html", response_class=HTMLResponse)
def pagina_termos_os():
    with open("site/termos.html", encoding="utf-8") as f:
        return f.read()




class TelegramConfigReq(BaseModel):
    telegram_chat_id: Optional[str] = None


@app.get("/empresa/telegram")
def obter_telegram_empresa(usuario: Usuario = Depends(usuario_autenticado), db: Session = Depends(get_db)):
    emp = db.query(Empresa).filter(Empresa.id == usuario.empresa_id).first()
    return {"telegram_chat_id": emp.telegram_chat_id if emp else None}


@app.patch("/empresa/telegram")
def salvar_telegram_empresa(dados: TelegramConfigReq, usuario: Usuario = Depends(usuario_autenticado), db: Session = Depends(get_db)):
    emp = db.query(Empresa).filter(Empresa.id == usuario.empresa_id).first()
    if not emp:
        raise HTTPException(status_code=404, detail="Empresa não encontrada.")
    emp.telegram_chat_id = (dados.telegram_chat_id or "").strip() or None
    db.commit()
    return {"mensagem": "Chat ID do Telegram atualizado com sucesso.", "telegram_chat_id": emp.telegram_chat_id}


class TelegramConfigIn(BaseModel):
    telegram_chat_id: str

@app.post("/empresa/telegram")
def configurar_telegram_empresa(
    dados: TelegramConfigIn,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(usuario_autenticado),
):
    emp = db.query(Empresa).filter(Empresa.id == usuario.empresa_id).first()
    if not emp:
        raise HTTPException(status_code=404, detail="Oficina não encontrada.")
    cid = (dados.telegram_chat_id or "").strip()
    emp.telegram_chat_id = cid or None
    db.commit()

    token = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
    testado = False
    if cid and token:
        try:
            import json as _json
            from urllib.request import Request as _Req, urlopen as _url
            u = "https://api." + "telegram" + ".org/bot" + token + "/sendMessage"
            msg = f"✅ *NEXORA OS Conectado!*\n🏢 Oficina: *{emp.nome}*\nVocê receberá aqui todos os dias às 20h o resumo de OS, faturamento e estoque crítico."
            _url(_Req(u, data=_json.dumps({"chat_id": cid, "text": msg, "parse_mode": "Markdown"}).encode(), headers={"Content-Type": "application/json"}), timeout=10)
            testado = True
        except Exception:
            pass
    return {"mensagem": "Chat ID salvo com sucesso!", "testado": testado}



@app.get("/empresa/telegram/info")
def info_bot_telegram(
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(usuario_autenticado),
):
    emp = db.query(Empresa).filter(Empresa.id == usuario.empresa_id).first()
    token = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
    bot_username = ""
    if token:
        try:
            import json as _json
            from urllib.request import urlopen as _url
            u = "https://api." + "telegram" + ".org/bot" + token + "/getMe"
            d = _json.loads(_url(u, timeout=8).read().decode())
            bot_username = (d.get("result") or {}).get("username", "")
        except Exception:
            pass
    return {
        "ativo": bool(emp and emp.telegram_chat_id),
        "telegram_chat_id": emp.telegram_chat_id if emp else "",
        "bot_username": bot_username,
    }

@app.post("/empresa/telegram/auto")
def ativar_telegram_automatico(
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(usuario_autenticado),
):
    emp = db.query(Empresa).filter(Empresa.id == usuario.empresa_id).first()
    if not emp:
        raise HTTPException(status_code=404, detail="Oficina não encontrada.")
    token = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
    if not token:
        raise HTTPException(status_code=400, detail="Bot do Telegram não configurado no servidor.")

    import json as _json
    from urllib.request import Request as _Req, urlopen as _url
    u_upd = "https://api." + "telegram" + ".org/bot" + token + "/getUpdates"
    dados = _json.loads(_url(u_upd, timeout=10).read().decode())
    cid = ""
    for item in reversed(dados.get("result", [])):
        msg = item.get("message") or item.get("edited_message") or {}
        c = (msg.get("chat") or {}).get("id")
        if c:
            cid = str(c)
            break
    if not cid:
        raise HTTPException(status_code=400, detail="Abra o bot no Telegram, envie 'Oi' agora mesmo e clique em Ativar novamente (ou digite seu ID numérico no campo abaixo).")

    emp.telegram_chat_id = cid
    db.commit()

    u_send = "https://api." + "telegram" + ".org/bot" + token + "/sendMessage"
    txt = f"✅ *NEXORA OS Ativado!*\n🏢 Oficina: *{emp.nome}*\nTodos os dias às 20h00 você receberá aqui o resumo de OS, faturamento e estoque."
    _url(_Req(u_send, data=_json.dumps({"chat_id": cid, "text": txt, "parse_mode": "Markdown"}).encode(), headers={"Content-Type": "application/json"}), timeout=10)
    return {"mensagem": "Relatório diário no Telegram ativado com sucesso!", "telegram_chat_id": cid}


app.mount("/", StaticFiles(directory="site", html=True), name="site_static")
