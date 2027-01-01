from datetime import datetime
from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
)
from sqlalchemy.orm import relationship
from database import Base


class Empresa(Base):
    __tablename__ = "empresas"

    id = Column(Integer, primary_key=True, index=True)
    nome = Column(String(150), nullable=False)
    documento = Column(String(30), nullable=True)
    telefone_whatsapp = Column(String(30), nullable=True)
    endereco = Column(String(250), nullable=True)
    telegram_chat_id = Column(String(60), nullable=True)
    criado_em = Column(DateTime, default=datetime.utcnow, nullable=False)


class Usuario(Base):
    __tablename__ = "usuarios"

    id = Column(Integer, primary_key=True, index=True)
    empresa_id = Column(Integer, ForeignKey("empresas.id"), nullable=False, index=True)
    nome = Column(String(150), nullable=False)
    email = Column(String(200), unique=True, index=True, nullable=False)
    senha_hash = Column(String(255), nullable=False)
    perfil = Column(String(30), default="admin", nullable=False)  # superadmin, admin, tecnico
    ativo = Column(Boolean, default=True, nullable=False)
    criado_em = Column(DateTime, default=datetime.utcnow, nullable=False)


class Cliente(Base):
    __tablename__ = "clientes"

    id = Column(Integer, primary_key=True, index=True)
    empresa_id = Column(Integer, ForeignKey("empresas.id"), nullable=False, index=True)
    nome = Column(String(150), nullable=False)
    telefone = Column(String(30), nullable=False)
    documento = Column(String(30), nullable=True)
    observacoes = Column(Text, nullable=True)
    criado_em = Column(DateTime, default=datetime.utcnow, nullable=False)


class PecaEstoque(Base):
    __tablename__ = "pecas_estoque"

    id = Column(Integer, primary_key=True, index=True)
    empresa_id = Column(Integer, ForeignKey("empresas.id"), nullable=False, index=True)
    nome = Column(String(150), nullable=False)
    codigo = Column(String(60), nullable=True)
    categoria = Column(String(80), default="Geral", nullable=False)
    quantidade = Column(Integer, default=0, nullable=False)
    estoque_minimo = Column(Integer, default=2, nullable=False)
    preco_custo = Column(Float, default=0.0, nullable=False)
    preco_venda = Column(Float, default=0.0, nullable=False)
    criado_em = Column(DateTime, default=datetime.utcnow, nullable=False)


class OrdemServico(Base):
    __tablename__ = "ordens_servico"

    id = Column(Integer, primary_key=True, index=True)
    numero_os = Column(Integer, nullable=False, index=True)
    empresa_id = Column(Integer, ForeignKey("empresas.id"), nullable=False, index=True)
    cliente_id = Column(Integer, ForeignKey("clientes.id"), nullable=False, index=True)
    tecnico_id = Column(Integer, ForeignKey("usuarios.id"), nullable=True)

    equipamento = Column(String(120), nullable=False)
    marca_modelo = Column(String(150), nullable=True)
    numero_serie_imei = Column(String(100), nullable=True)
    acessorios_deixados = Column(String(250), nullable=True)

    defeito_relatado = Column(Text, nullable=False)
    laudo_tecnico = Column(Text, nullable=True)
    status = Column(String(40), default="aberta", nullable=False, index=True)

    valor_mao_obra = Column(Float, default=0.0, nullable=False)
    valor_pecas = Column(Float, default=0.0, nullable=False)
    desconto = Column(Float, default=0.0, nullable=False)
    valor_total = Column(Float, default=0.0, nullable=False)

    garantia_dias = Column(Integer, default=90, nullable=False)
    data_entrada = Column(DateTime, default=datetime.utcnow, nullable=False)
    previsao_entrega = Column(String(30), nullable=True)
    data_conclusao = Column(DateTime, nullable=True)
    data_entrega = Column(DateTime, nullable=True)

    cliente = relationship("Cliente")
    itens = relationship("ItemOS", back_populates="ordem", cascade="all, delete-orphan")


class ItemOS(Base):
    __tablename__ = "itens_os"

    id = Column(Integer, primary_key=True, index=True)
    os_id = Column(Integer, ForeignKey("ordens_servico.id"), nullable=False, index=True)
    peca_id = Column(Integer, ForeignKey("pecas_estoque.id"), nullable=True)
    descricao = Column(String(180), nullable=False)
    quantidade = Column(Integer, default=1, nullable=False)
    valor_unitario = Column(Float, default=0.0, nullable=False)
    subtotal = Column(Float, default=0.0, nullable=False)

    ordem = relationship("OrdemServico", back_populates="itens")


class Assinatura(Base):
    __tablename__ = "assinaturas"

    id = Column(Integer, primary_key=True, index=True)
    empresa_id = Column(Integer, ForeignKey("empresas.id"), nullable=False, index=True)
    plano = Column(String(40), default="profissional", nullable=False)
    status = Column(String(30), default="ativo", nullable=False)
    valor = Column(Float, default=59.90, nullable=False)
    origem = Column(String(60), default="teste_gratuito", nullable=False)
    data_inicio = Column(DateTime, default=datetime.utcnow, nullable=False)
    data_fim = Column(DateTime, nullable=False)


class SolicitacaoLGPD(Base):
    __tablename__ = "solicitacoes_lgpd"

    id = Column(Integer, primary_key=True, index=True)
    empresa_id = Column(Integer, ForeignKey("empresas.id"), nullable=False, index=True)
    protocolo = Column(String(40), unique=True, nullable=False, index=True)
    titular_nome = Column(String(150), nullable=False)
    titular_email = Column(String(150), nullable=True)
    tipo_solicitacao = Column(String(40), nullable=False)
    descricao = Column(Text, nullable=True)
    status = Column(String(30), default="em_analise", nullable=False)
    observacao = Column(Text, nullable=True)
    criado_em = Column(DateTime, default=datetime.utcnow, nullable=False)
    atualizado_em = Column(DateTime, default=datetime.utcnow, nullable=False)
