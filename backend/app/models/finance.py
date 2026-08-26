from sqlalchemy import Column, String, Integer, Float, DateTime, ForeignKey, Boolean, Text, Enum, Index
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import relationship
from datetime import datetime
import uuid
import enum

from app.models.base import Base

# ============================================
# ENUMS - Normativa Uruguaya
# ============================================

class TipoDocumentoFactura(str, enum.Enum):
    """Tipos de CFE según DGI Uruguay"""
    FACTURA = "FCE"  # Factura Electrónica
    FACTURA_CONTADO = "FC"  # Factura de Contado
    TICKET = "TKT"  # Ticket
    NOTA_CREDITO = "NC"  # Nota de Crédito
    NOTA_DEBITO = "ND"  # Nota de Débito
    RECIBO = "REC"  # Recibo

class EstadoFactura(str, enum.Enum):
    """Estados de factura según DGI"""
    BORRADOR = "borrador"  # No emitida
    EMITIDA = "emitida"  # Emitida (CFE enviado a DGI)
    PAGADA = "pagada"  # Cobrada
    ANULADA = "anulada"  # Anulada (CFE anulado)
    RECHAZADA = "rechazada"  # Rechazada por DGI

class TipoImpuesto(str, enum.Enum):
    """Impuestos aplicables en Uruguay"""
    IVA = "iva"  # Impuesto al Valor Agregado
    IRPF = "irpf"  # Impuesto a la Renta de Personas Físicas
    IRAE = "irae"  # Impuesto a las Rentas de Actividades Económicas
    BPS = "bps"  # Aportes BPS
    FONASA = "fonasa"  # Fondo Nacional de Salud
    SEGURO = "seguro"  # Seguro de salud

class TipoContribuyente(str, enum.Enum):
    """Tipos de contribuyentes según DGI"""
    RESPONSABLE_INSCRIPTO = "ri"  # Responsable Inscripto (IVA)
    NO_RESPONSABLE = "nr"  # No Responsable
    EXENTO = "exento"  # Exento
    MONOTRIBUTO = "mono"  # Monotributo (régimen simplificado - no aplica en Uruguay, pero lo dejamos como referencia)
    NO_INSCRIPTO = "ni"  # No Inscripto

# ============================================
# MODELOS
# ============================================

class CatalogoArancel(Base):
    __tablename__ = "catalogo_aranceles"
    
    id_arancel = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    tipo_tramite = Column(String(50), nullable=False, unique=True)
    descripcion = Column(String(200), nullable=True)
    
    # Datos del arancel
    monto_base_ui = Column(Float, nullable=False)
    monto_minimo_ui = Column(Float, nullable=True)
    monto_maximo_ui = Column(Float, nullable=True)
    
    # Tipo de cálculo
    tipo_calculo = Column(String(20), default="fijo")  # fijo | porcentaje | rango
    porcentaje_aplicado = Column(Float, nullable=True)
    valor_referencia = Column(String(50), nullable=True)  # "valor_inmueble", "monto_operacion"
    
    # IVA y otros
    iva_aplica = Column(Boolean, default=True)
    iva_porcentaje = Column(Float, default=22.0)
    impuestos_adicionales = Column(JSONB, default={})
    
    # Auditoría
    version = Column(Integer, default=1)
    fecha_creacion = Column(DateTime, default=datetime.utcnow)
    fecha_actualizacion = Column(DateTime, onupdate=datetime.utcnow)
    id_usuario_creador = Column(UUID(as_uuid=True), ForeignKey("usuarios.id_usuario"), nullable=True)
    id_usuario_actualizador = Column(UUID(as_uuid=True), ForeignKey("usuarios.id_usuario"), nullable=True)
    activo = Column(Boolean, default=True)
    historial_cambios = Column(JSONB, default=[])
    
    # Relaciones
    usuario_creador = relationship("Usuario", foreign_keys=[id_usuario_creador])
    usuario_actualizador = relationship("Usuario", foreign_keys=[id_usuario_actualizador])
    protocolos = relationship("Protocolo", back_populates="arancel", cascade="all, delete-orphan")


class Factura(Base):
    """Factura Electrónica (CFE) - Normativa DGI Uruguay"""
    __tablename__ = "facturas"
    
    id_factura = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    id_expediente = Column(UUID(as_uuid=True), ForeignKey("expedientes.id_expediente"), nullable=False)
    id_cliente = Column(UUID(as_uuid=True), ForeignKey("clientes.id_cliente"), nullable=False)
    
    # Datos de la factura
    numero_factura = Column(String(50), nullable=False, unique=True)  # Ej: FAC-2024-0001
    numero_cfe = Column(String(50), nullable=True)  # Número asignado por DGI
    
    # Datos del cliente (snapshot al momento de la factura)
    cliente_nombre = Column(String(200), nullable=False)
    cliente_documento = Column(String(20), nullable=False)
    cliente_email = Column(String(100), nullable=True)
    cliente_direccion = Column(String(200), nullable=True)
    cliente_tipo_documento = Column(String(10), nullable=False)  # CI, RUC, PAS
    
    # Datos del emisor (notaría)
    emisor_nombre = Column(String(200), nullable=False)
    emisor_ruc = Column(String(20), nullable=False)
    emisor_direccion = Column(String(200), nullable=True)
    
    # Tipo de factura
    tipo_factura = Column(String(10), default=TipoDocumentoFactura.FACTURA)
    tipo_contribuyente = Column(String(10), default=TipoContribuyente.RESPONSABLE_INSCRIPTO)
    
    # Estado
    estado = Column(String(20), default=EstadoFactura.BORRADOR)
    
    # Fechas
    fecha_emision = Column(DateTime, nullable=False, default=datetime.utcnow)
    fecha_vencimiento = Column(DateTime, nullable=True)  # 30 días por defecto
    fecha_pago = Column(DateTime, nullable=True)
    fecha_anulacion = Column(DateTime, nullable=True)
    fecha_emision_dgi = Column(DateTime, nullable=True)  # Fecha de recepción por DGI
    
    # Montos en UI (Unidades Indexadas) - para mantener valor real
    subtotal_ui = Column(Float, nullable=False)
    iva_ui = Column(Float, default=0)
    total_ui = Column(Float, nullable=False)
    
    # Montos en pesos uruguayos (al tipo de cambio del día)
    subtotal_pesos = Column(Float, nullable=False)
    iva_pesos = Column(Float, default=0)
    total_pesos = Column(Float, nullable=False)
    
    # Valor de la UI al momento de la factura
    valor_ui = Column(Float, nullable=False)  # $UY (pesos uruguayos)
    
    # Desglose de impuestos (Uruguay)
    desglose_impuestos = Column(JSONB, default={
        "iva": {"monto": 0.0, "tasa": 22.0},
        "irpf": {"monto": 0.0, "tasa": 0.0},
        "irae": {"monto": 0.0, "tasa": 0.0}
    })
    
    # Detalles de la factura
    detalles = Column(JSONB, default=list)  # Lista de conceptos facturados
    
    # Datos de la transacción
    forma_pago = Column(String(50), nullable=True)  # Contado, Crédito, etc.
    medio_pago = Column(String(50), nullable=True)  # Efectivo, Transferencia, Tarjeta
    
    # CFE - Datos de DGI
    cfe_datos = Column(JSONB, default={})  # Respuesta de DGI (código, estado, etc.)
    
    # Auditoría
    fecha_creacion = Column(DateTime, default=datetime.utcnow)
    id_usuario_creador = Column(UUID(as_uuid=True), ForeignKey("usuarios.id_usuario"))
    
    # Relaciones
    # expediente = relationship("Expediente", back_populates="facturas")
    # cliente = relationship("Cliente")
    pagos = relationship("Pago", back_populates="factura")
    usuario_creador = relationship("Usuario", foreign_keys=[id_usuario_creador])
    servicios_terceros = relationship("ServicioTercero", back_populates="factura")
    
    # Índices
    __table_args__ = (
        Index('idx_facturas_numero', 'numero_factura'),
        Index('idx_facturas_cliente', 'id_cliente'),
        Index('idx_facturas_expediente', 'id_expediente'),
        Index('idx_facturas_estado', 'estado'),
        Index('idx_facturas_fecha_emision', 'fecha_emision'),
    )


class Pago(Base):
    """Registro de pagos recibidos"""
    __tablename__ = "pagos"
    
    id_pago = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    id_factura = Column(UUID(as_uuid=True), ForeignKey("facturas.id_factura"), nullable=False)
    
    monto_pesos = Column(Float, nullable=False)
    monto_ui = Column(Float, nullable=False)
    
    fecha_pago = Column(DateTime, default=datetime.utcnow)
    metodo_pago = Column(String(50))  # Efectivo, Transferencia, Tarjeta, etc.
    referencia = Column(String(100))  # Número de transferencia, etc.
    
    # Datos del pago en Uruguay
    medio_pago = Column(String(50))  # ABITAB, REDPAGOS, etc.
    comprobante_url = Column(String(500), nullable=True)
    
    notas = Column(Text, nullable=True)
    
    # Auditoría
    fecha_creacion = Column(DateTime, default=datetime.utcnow)
    id_usuario_registrador = Column(UUID(as_uuid=True), ForeignKey("usuarios.id_usuario"))
    
    # Relaciones
    factura = relationship("Factura", back_populates="pagos")
    usuario_registrador = relationship("Usuario", foreign_keys=[id_usuario_registrador])


class ValorUI(Base):
    """
    Historial del valor de la UI (Unidad Indexada)
    Dato fundamental para facturación en Uruguay
    """
    __tablename__ = "valores_ui"
    
    id_valor_ui = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    fecha = Column(DateTime, nullable=False)
    valor = Column(Float, nullable=False)  # $UY (pesos uruguayos)
    
    # Fuente del dato
    fuente = Column(String(50), default="BCU")  # Banco Central del Uruguay
    observaciones = Column(String(200), nullable=True)
    
    fecha_creacion = Column(DateTime, default=datetime.utcnow)


