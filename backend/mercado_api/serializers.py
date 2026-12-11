from rest_framework import serializers

from .models import Categoria, Chamado, Cliente, Loja, Notificacao, Pedido, PedidoItem, Produto, Promocao


class CategoriaSerializer(serializers.ModelSerializer):
    class Meta:
        model = Categoria
        fields = ["id", "nome", "ativo", "criado_em", "atualizado_em"]
        read_only_fields = ["id", "criado_em", "atualizado_em"]


class ProdutoSerializer(serializers.ModelSerializer):
    categoria_nome = serializers.ReadOnlyField(source="categoria.nome")

    def validate_sku(self, value):
        sku = value.strip()
        duplicates = Produto.objects.filter(sku__iexact=sku)
        if self.instance is not None:
            duplicates = duplicates.exclude(pk=self.instance.pk)
        if duplicates.exists():
            raise serializers.ValidationError(
                "Este SKU já está cadastrado. Selecione o produto existente ou informe outro SKU."
            )
        return sku

    class Meta:
        model = Produto
        fields = ["id", "sku", "nome", "categoria", "categoria_nome", "preco", "unidade_medida", "estoque_atual", "ativo", "criado_em", "atualizado_em"]
        read_only_fields = ["id", "estoque_atual", "criado_em", "atualizado_em"]


class LojaSerializer(serializers.ModelSerializer):
    pedidos_hoje = serializers.SerializerMethodField()

    def get_pedidos_hoje(self, loja):
        return getattr(loja, "pedidos_hoje", 0)

    class Meta:
        model = Loja
        fields = ["id", "nome", "endereco", "responsavel_nome", "pedidos_hoje", "status", "ativo", "criado_em", "atualizado_em"]
        read_only_fields = ["id", "pedidos_hoje", "criado_em", "atualizado_em"]


class ClienteSerializer(serializers.ModelSerializer):
    class Meta:
        model = Cliente
        fields = ["id", "nome", "email", "telefone", "total_pedidos", "ultima_compra_em", "ativo", "criado_em", "atualizado_em"]
        read_only_fields = ["id", "total_pedidos", "ultima_compra_em", "criado_em", "atualizado_em"]


class PedidoSerializer(serializers.ModelSerializer):
    cliente_nome = serializers.ReadOnlyField(source="cliente.nome")
    loja_nome = serializers.ReadOnlyField(source="loja.nome")
    itens_resumo = serializers.SerializerMethodField()

    def get_itens_resumo(self, pedido):
        return ", ".join(
            f"{item.produto.nome} × {format(item.quantidade.normalize(), 'f')}"
            for item in pedido.pedidoitem_set.all()
        ) or "Sem itens"

    class Meta:
        model = Pedido
        fields = ["id", "numero", "cliente", "cliente_nome", "loja", "loja_nome", "itens_resumo", "usuario_id", "promocao_id", "status", "forma_pagamento", "subtotal", "desconto", "total", "observacao", "pago_em", "criado_em", "atualizado_em"]
        read_only_fields = ["id", "numero", "usuario_id", "subtotal", "total", "pago_em", "criado_em", "atualizado_em"]


class PedidoItemSerializer(serializers.ModelSerializer):
    class Meta:
        model = PedidoItem
        fields = ["id", "pedido", "produto", "quantidade", "preco_unitario", "desconto", "total_item"]
        read_only_fields = ["id", "total_item"]


class PromocaoSerializer(serializers.ModelSerializer):
    class Meta:
        model = Promocao
        fields = ["id", "nome", "descricao", "codigo", "tipo_desconto", "valor_desconto", "canal", "mensagem", "inicio_em", "fim_em", "status", "criado_por", "criado_em", "atualizado_em"]
        read_only_fields = ["id", "criado_por", "criado_em", "atualizado_em"]


class ChamadoSerializer(serializers.ModelSerializer):
    class Meta:
        model = Chamado
        fields = ["id", "protocolo", "usuario_id", "conta_id", "nome_contato", "email_contato", "categoria", "assunto", "descricao", "status", "resolvido_em", "criado_em", "atualizado_em"]
        read_only_fields = ["id", "protocolo", "usuario_id", "conta_id", "status", "resolvido_em", "criado_em", "atualizado_em"]


class NotificacaoSerializer(serializers.ModelSerializer):
    class Meta:
        model = Notificacao
        fields = ["id", "usuario_id", "tipo", "titulo", "mensagem", "entidade", "entidade_id", "lida", "criada_em", "lida_em"]
        read_only_fields = ["id", "usuario_id", "tipo", "titulo", "mensagem", "entidade", "entidade_id", "criada_em", "lida_em"]
