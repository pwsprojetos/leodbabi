from decimal import Decimal

from django.db import models
from django.db.models import F, Value
from django.db.models.functions import Greatest, Round


class DboModel(models.Model):
    class Meta:
        abstract = True
        managed = False


class Usuario(DboModel):
    id = models.BigAutoField(primary_key=True)
    conta_id = models.CharField(max_length=20)
    nome = models.CharField(max_length=120)
    email = models.CharField(max_length=180)
    senha_hash = models.TextField()
    perfil = models.CharField(max_length=20)
    ativo = models.BooleanField(default=True)
    ultimo_acesso_em = models.DateTimeField(null=True)
    criado_em = models.DateTimeField(auto_now_add=True)
    atualizado_em = models.DateTimeField(auto_now=True)

    class Meta:
        managed = False
        db_table = '"dbo"."usuarios"'


class PreferenciaUsuario(DboModel):
    usuario = models.OneToOneField(Usuario, primary_key=True, db_column="usuario_id", on_delete=models.DO_NOTHING, related_name="preferencias")
    periodo_grafico_dias = models.SmallIntegerField()
    notif_pedidos_vendas = models.BooleanField()
    notif_estoque_baixo = models.BooleanField()
    atualizado_em = models.DateTimeField(auto_now=True)

    class Meta:
        managed = False
        db_table = '"dbo"."preferencias_usuario"'


class ConfiguracaoSistema(DboModel):
    id = models.SmallIntegerField(primary_key=True)
    limite_estoque_baixo = models.IntegerField()
    limite_cliente_frequente = models.IntegerField()
    limite_cliente_novo = models.IntegerField()
    atualizado_por = models.BigIntegerField(null=True)
    atualizado_em = models.DateTimeField(auto_now=True)

    class Meta:
        managed = False
        db_table = '"dbo"."configuracoes_sistema"'


class Categoria(DboModel):
    id = models.BigAutoField(primary_key=True)
    nome = models.CharField(max_length=80)
    ativo = models.BooleanField(default=True)
    criado_em = models.DateTimeField(auto_now_add=True)
    atualizado_em = models.DateTimeField(auto_now=True)

    class Meta:
        managed = False
        db_table = '"dbo"."categorias"'


class Produto(DboModel):
    id = models.BigAutoField(primary_key=True)
    sku = models.CharField(max_length=40)
    nome = models.CharField(max_length=160)
    categoria = models.ForeignKey(Categoria, db_column="categoria_id", on_delete=models.DO_NOTHING)
    preco = models.DecimalField(max_digits=12, decimal_places=2)
    unidade_medida = models.CharField(max_length=5, default="un")
    estoque_atual = models.DecimalField(max_digits=12, decimal_places=3, default=0)
    ativo = models.BooleanField(default=True)
    criado_em = models.DateTimeField(auto_now_add=True)
    atualizado_em = models.DateTimeField(auto_now=True)

    class Meta:
        managed = False
        db_table = '"dbo"."produtos"'


class Loja(DboModel):
    id = models.BigAutoField(primary_key=True)
    nome = models.CharField(max_length=120)
    endereco = models.CharField(max_length=200)
    responsavel_nome = models.CharField(max_length=120, null=True)
    status = models.CharField(max_length=20, default="Aberta")
    ativo = models.BooleanField(default=True)
    criado_em = models.DateTimeField(auto_now_add=True)
    atualizado_em = models.DateTimeField(auto_now=True)

    class Meta:
        managed = False
        db_table = '"dbo"."lojas"'


class Cliente(DboModel):
    id = models.BigAutoField(primary_key=True)
    nome = models.CharField(max_length=120)
    email = models.CharField(max_length=180, null=True)
    telefone = models.CharField(max_length=30, null=True)
    total_pedidos = models.IntegerField(default=0)
    ultima_compra_em = models.DateTimeField(null=True)
    ativo = models.BooleanField(default=True)
    criado_em = models.DateTimeField(auto_now_add=True)
    atualizado_em = models.DateTimeField(auto_now=True)

    class Meta:
        managed = False
        db_table = '"dbo"."clientes"'


class Promocao(DboModel):
    id = models.BigAutoField(primary_key=True)
    nome = models.CharField(max_length=120)
    descricao = models.TextField(null=True)
    codigo = models.CharField(max_length=40, null=True)
    tipo_desconto = models.CharField(max_length=15, default="PERCENTUAL")
    valor_desconto = models.DecimalField(max_digits=12, decimal_places=2)
    canal = models.CharField(max_length=15, default="WHATSAPP")
    mensagem = models.TextField(null=True)
    inicio_em = models.DateTimeField(null=True)
    fim_em = models.DateTimeField(null=True)
    status = models.CharField(max_length=15, default="Rascunho")
    criado_por = models.BigIntegerField(null=True)
    criado_em = models.DateTimeField(auto_now_add=True)
    atualizado_em = models.DateTimeField(auto_now=True)

    class Meta:
        managed = False
        db_table = '"dbo"."promocoes"'


class PromocaoSegmento(DboModel):
    pk = models.CompositePrimaryKey("promocao_id", "segmento")
    promocao_id = models.BigIntegerField()
    segmento = models.CharField(max_length=15)

    class Meta:
        managed = False
        db_table = '"dbo"."promocao_segmentos"'
        unique_together = [("promocao_id", "segmento")]


class PromocaoResgate(DboModel):
    id = models.BigAutoField(primary_key=True)
    promocao_id = models.BigIntegerField()
    cliente_id = models.BigIntegerField()
    pedido_id = models.BigIntegerField(null=True)
    valor_desconto = models.DecimalField(max_digits=12, decimal_places=2)
    registrado_por = models.BigIntegerField(null=True)
    resgatado_em = models.DateTimeField()

    class Meta:
        managed = False
        db_table = '"dbo"."promocao_resgates"'


class Pedido(DboModel):
    id = models.BigAutoField(primary_key=True)
    numero = models.CharField(max_length=20)
    cliente = models.ForeignKey(Cliente, db_column="cliente_id", on_delete=models.DO_NOTHING)
    loja = models.ForeignKey(Loja, db_column="loja_id", on_delete=models.DO_NOTHING)
    usuario_id = models.BigIntegerField(null=True)
    promocao_id = models.BigIntegerField(null=True)
    status = models.CharField(max_length=15, default="Pendente")
    forma_pagamento = models.CharField(max_length=20, null=True)
    subtotal = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    desconto = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    total = models.GeneratedField(
        expression=Greatest(F("subtotal") - F("desconto"), Value(Decimal("0"))),
        output_field=models.DecimalField(max_digits=12, decimal_places=2),
        db_persist=True,
    )
    observacao = models.TextField(null=True)
    pago_em = models.DateTimeField(null=True)
    criado_em = models.DateTimeField(auto_now_add=True)
    atualizado_em = models.DateTimeField(auto_now=True)

    class Meta:
        managed = False
        db_table = '"dbo"."pedidos"'


class PedidoItem(DboModel):
    id = models.BigAutoField(primary_key=True)
    pedido = models.ForeignKey(Pedido, db_column="pedido_id", on_delete=models.DO_NOTHING)
    produto = models.ForeignKey(Produto, db_column="produto_id", on_delete=models.DO_NOTHING)
    quantidade = models.DecimalField(max_digits=12, decimal_places=3)
    preco_unitario = models.DecimalField(max_digits=12, decimal_places=2)
    desconto = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    total_item = models.GeneratedField(
        expression=Greatest(
            Round(F("quantidade") * F("preco_unitario") - F("desconto"), precision=2),
            Value(Decimal("0")),
        ),
        output_field=models.DecimalField(max_digits=12, decimal_places=2),
        db_persist=True,
    )

    class Meta:
        managed = False
        db_table = '"dbo"."pedido_itens"'


class MovimentacaoEstoque(DboModel):
    id = models.BigAutoField(primary_key=True)
    produto = models.ForeignKey(Produto, db_column="produto_id", on_delete=models.DO_NOTHING)
    tipo = models.CharField(max_length=10)
    quantidade = models.DecimalField(max_digits=12, decimal_places=3)
    saldo_anterior = models.DecimalField(max_digits=12, decimal_places=3)
    saldo_posterior = models.DecimalField(max_digits=12, decimal_places=3)
    pedido_id = models.BigIntegerField(null=True)
    usuario_id = models.BigIntegerField(null=True)
    motivo = models.TextField(null=True)
    criado_em = models.DateTimeField(auto_now_add=True)

    class Meta:
        managed = False
        db_table = '"dbo"."movimentacoes_estoque"'


class Chamado(DboModel):
    id = models.BigAutoField(primary_key=True)
    protocolo = models.CharField(max_length=20)
    usuario_id = models.BigIntegerField(null=True)
    conta_id = models.CharField(max_length=20, null=True)
    nome_contato = models.CharField(max_length=120)
    email_contato = models.CharField(max_length=180)
    categoria = models.CharField(max_length=30, default="Problema técnico")
    assunto = models.CharField(max_length=160)
    descricao = models.TextField()
    status = models.CharField(max_length=15, default="Aberto")
    resolvido_em = models.DateTimeField(null=True)
    criado_em = models.DateTimeField(auto_now_add=True)
    atualizado_em = models.DateTimeField(auto_now=True)

    class Meta:
        managed = False
        db_table = '"dbo"."chamados"'


class ChamadoMensagem(DboModel):
    id = models.BigAutoField(primary_key=True)
    chamado_id = models.BigIntegerField()
    usuario_id = models.BigIntegerField(null=True)
    mensagem = models.TextField()
    interna = models.BooleanField()
    criado_em = models.DateTimeField(auto_now_add=True)

    class Meta:
        managed = False
        db_table = '"dbo"."chamado_mensagens"'


class Notificacao(DboModel):
    id = models.BigAutoField(primary_key=True)
    usuario_id = models.BigIntegerField()
    tipo = models.CharField(max_length=20)
    titulo = models.CharField(max_length=160)
    mensagem = models.TextField(null=True)
    entidade = models.CharField(max_length=40, null=True)
    entidade_id = models.BigIntegerField(null=True)
    lida = models.BooleanField()
    criada_em = models.DateTimeField()
    lida_em = models.DateTimeField(null=True)

    class Meta:
        managed = False
        db_table = '"dbo"."notificacoes"'


class LogAtividade(DboModel):
    id = models.BigAutoField(primary_key=True)
    tabela = models.CharField(max_length=60)
    registro_id = models.TextField(null=True)
    acao = models.CharField(max_length=10)
    usuario_id = models.BigIntegerField(null=True)
    dados_antes = models.JSONField(null=True)
    dados_depois = models.JSONField(null=True)
    criado_em = models.DateTimeField(auto_now_add=True)

    class Meta:
        managed = False
        db_table = '"dbo"."log_atividades"'
