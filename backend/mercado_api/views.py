from datetime import timedelta

import bcrypt
import jwt
from django.conf import settings
from django.db import DatabaseError, IntegrityError, connection, transaction
from django.db.models import Count, Q
from django.utils import timezone
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import AuthenticationFailed, ValidationError
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.throttling import AnonRateThrottle
from rest_framework.views import APIView

from .authentication import issue_tokens
from .models import Categoria, Chamado, Cliente, ConfiguracaoSistema, Loja, Notificacao, Pedido, PedidoItem, PreferenciaUsuario, Produto, Promocao, Usuario
from .permissions import IsManagerForWrites
from .serializers import (
    CategoriaSerializer, ChamadoSerializer, ClienteSerializer, LojaSerializer,
    NotificacaoSerializer, PedidoItemSerializer, PedidoSerializer, ProdutoSerializer,
    PromocaoSerializer,
)


def set_audit_user(user_id):
    with connection.cursor() as cursor:
        cursor.execute("SELECT set_config('app.usuario_id', %s, true)", [str(user_id)])


class LoginThrottle(AnonRateThrottle):
    scope = "login"


class HealthView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]

    def get(self, request):
        try:
            with connection.cursor() as cursor:
                cursor.execute("SELECT 1")
        except DatabaseError:
            return Response({"status": "unavailable", "database": "disconnected"}, status=status.HTTP_503_SERVICE_UNAVAILABLE)
        return Response({"status": "ok"})


class LoginView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]
    throttle_classes = [LoginThrottle]

    def post(self, request):
        email = str(request.data.get("email", "")).strip().lower()
        password = request.data.get("password", "")
        if not email or not isinstance(password, str) or not password:
            raise ValidationError({"detail": "Informe e-mail e senha."})
        user = Usuario.objects.filter(email__iexact=email, ativo=True).first()
        valid = False
        if user:
            try:
                valid = bcrypt.checkpw(password.encode("utf-8"), user.senha_hash.encode("utf-8"))
            except (ValueError, TypeError):
                valid = False
        if not valid:
            raise AuthenticationFailed("E-mail ou senha inválidos.")
        with transaction.atomic():
            set_audit_user(user.id)
            Usuario.objects.filter(pk=user.pk).update(ultimo_acesso_em=timezone.now())
        return Response({"user": {"id": user.id, "conta_id": user.conta_id, "nome": user.nome, "email": user.email, "perfil": user.perfil}, **issue_tokens(user)})


class RefreshView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]

    def post(self, request):
        token = request.data.get("refresh", "")
        if not isinstance(token, str) or not token:
            raise ValidationError({"refresh": "Informe o token de renovação."})
        try:
            payload = jwt.decode(token, settings.SECRET_KEY, algorithms=["HS256"], issuer="mercado-liverpoll")
        except jwt.PyJWTError as exc:
            raise AuthenticationFailed("Token de renovação inválido ou expirado.") from exc
        if payload.get("type") != "refresh":
            raise AuthenticationFailed("Tipo de token inválido.")
        try:
            user = Usuario.objects.get(pk=int(payload["sub"]), ativo=True)
        except (KeyError, TypeError, ValueError, Usuario.DoesNotExist) as exc:
            raise AuthenticationFailed("Usuário não encontrado ou inativo.") from exc
        return Response(issue_tokens(user))


class ProfileView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        user = Usuario.objects.get(pk=request.user.id)
        return Response({"id": user.id, "conta_id": user.conta_id, "nome": user.nome, "email": user.email, "perfil": user.perfil})


    def patch(self, request):
        name = request.data.get("nome")
        email = request.data.get("email")
        if name is None and email is None:
            raise ValidationError("Envie nome e/ou email para atualizar.")
        user = Usuario.objects.get(pk=request.user.id)
        if name is not None:
            name = str(name).strip()
            if not name or len(name) > 120:
                raise ValidationError({"nome": "Use um nome entre 1 e 120 caracteres."})
            user.nome = name
        if email is not None:
            from django.core.validators import validate_email
            email = str(email).strip().lower()
            try:
                validate_email(email)
            except Exception as exc:
                raise ValidationError({"email": "Informe um e-mail válido."}) from exc
            if len(email) > 180:
                raise ValidationError({"email": "O e-mail deve ter até 180 caracteres."})
            user.email = email
        try:
            with transaction.atomic():
                set_audit_user(user.id)
                user.save(update_fields=["nome", "email", "atualizado_em"])
        except IntegrityError as exc:
            raise ValidationError({"email": "Este e-mail já está cadastrado."}) from exc
        return Response({"id": user.id, "conta_id": user.conta_id, "nome": user.nome, "email": user.email, "perfil": user.perfil})


class PreferencesView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        prefs = PreferenciaUsuario.objects.get(usuario_id=request.user.id)
        system = ConfiguracaoSistema.objects.get(pk=1)
        return Response({"periodo_grafico_dias": prefs.periodo_grafico_dias, "notif_pedidos_vendas": prefs.notif_pedidos_vendas, "notif_estoque_baixo": prefs.notif_estoque_baixo, "limite_estoque_baixo": system.limite_estoque_baixo})

    def patch(self, request):
        allowed = {"periodo_grafico_dias", "notif_pedidos_vendas", "notif_estoque_baixo", "limite_estoque_baixo"}
        unknown = set(request.data.keys()) - allowed
        if unknown:
            raise ValidationError({"fields": f"Campos não permitidos: {', '.join(sorted(unknown))}."})
        prefs = PreferenciaUsuario.objects.get(usuario_id=request.user.id)
        threshold = None
        if "limite_estoque_baixo" in request.data:
            if request.user.perfil not in {"master", "gerente"}:
                raise ValidationError({"limite_estoque_baixo": "Somente gerente ou master pode alterar esse limite."})
            try:
                threshold = int(request.data["limite_estoque_baixo"])
            except (TypeError, ValueError) as exc:
                raise ValidationError({"limite_estoque_baixo": "Informe um número inteiro igual ou maior que zero."}) from exc
            if threshold < 0:
                raise ValidationError({"limite_estoque_baixo": "O limite não pode ser negativo."})
        if "periodo_grafico_dias" in request.data:
            try:
                days = int(request.data["periodo_grafico_dias"])
            except (TypeError, ValueError) as exc:
                raise ValidationError({"periodo_grafico_dias": "Informe 7, 15, 30 ou 90."}) from exc
            if days not in {7, 15, 30, 90}:
                raise ValidationError({"periodo_grafico_dias": "Informe 7, 15, 30 ou 90."})
            prefs.periodo_grafico_dias = days
        for field in ("notif_pedidos_vendas", "notif_estoque_baixo"):
            if field in request.data:
                if not isinstance(request.data[field], bool):
                    raise ValidationError({field: "O valor precisa ser true ou false."})
                setattr(prefs, field, request.data[field])
        prefs.save(update_fields=["periodo_grafico_dias", "notif_pedidos_vendas", "notif_estoque_baixo", "atualizado_em"])
        if threshold is not None:
            ConfiguracaoSistema.objects.filter(pk=1).update(limite_estoque_baixo=threshold, atualizado_por=request.user.id)
        return self.get(request)

class DashboardView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        try:
            days = int(request.query_params.get("dias", "7"))
        except ValueError as exc:
            raise ValidationError({"dias": "Informe um número de dias válido."}) from exc
        if days not in {7, 15, 30, 90}:
            raise ValidationError({"dias": "Use 7, 15, 30 ou 90 dias."})
        with connection.cursor() as cursor:
            cursor.execute("SELECT * FROM dbo.vw_dashboard_resumo")
            columns = [column[0] for column in cursor.description]
            summary = dict(zip(columns, cursor.fetchone()))
            cursor.execute("SELECT dia, faturamento FROM dbo.fn_vendas_periodo(%s)", [days])
            sales = [{"dia": row[0], "faturamento": row[1]} for row in cursor.fetchall()]
            cursor.execute("SELECT categoria, faturamento, participacao_pct FROM dbo.fn_categorias_mais_vendidas(%s)", [days])
            categories = [{"categoria": row[0], "faturamento": row[1], "participacao_pct": row[2]} for row in cursor.fetchall()]
            cursor.execute("SELECT modulo, registros, movimentacoes_hoje, status_operacao FROM dbo.vw_modulo_kpis")
            module_metrics = {
                row[0]: {
                    "registros": row[1],
                    "movimentacoes_hoje": row[2],
                    "status_operacao": row[3],
                }
                for row in cursor.fetchall()
            }
            # O KPI diário representa novos cadastros feitos hoje em cada módulo.
            # A view legada inclui eventos de auditoria e movimentações de estoque.
            inicio_dia = timezone.localtime().replace(hour=0, minute=0, second=0, microsecond=0)
            inicio_proximo_dia = inicio_dia + timedelta(days=1)
            cursor.execute("""
                SELECT 'pedidos', COUNT(*) FROM dbo.pedidos WHERE criado_em >= %s AND criado_em < %s
                UNION ALL
                SELECT 'produtos', COUNT(*) FROM dbo.produtos WHERE criado_em >= %s AND criado_em < %s
                UNION ALL
                SELECT 'clientes', COUNT(*) FROM dbo.clientes WHERE criado_em >= %s AND criado_em < %s
                UNION ALL
                SELECT 'lojas', COUNT(*) FROM dbo.lojas WHERE criado_em >= %s AND criado_em < %s
            """, [inicio_dia, inicio_proximo_dia] * 4)
            for module, count in cursor.fetchall():
                if module in module_metrics:
                    module_metrics[module]["movimentacoes_hoje"] = count
        return Response({"resumo": summary, "vendas_por_dia": sales, "categorias": categories, "modulos": module_metrics})


class AuditedModelViewSet(viewsets.ModelViewSet):
    permission_classes = [IsManagerForWrites]

    def perform_create(self, serializer):
        with transaction.atomic():
            set_audit_user(self.request.user.id)
            serializer.save()

    def perform_update(self, serializer):
        with transaction.atomic():
            set_audit_user(self.request.user.id)
            serializer.save()

    def perform_destroy(self, instance):
        with transaction.atomic():
            set_audit_user(self.request.user.id)
            instance.delete()


class CategoriaViewSet(AuditedModelViewSet):
    queryset = Categoria.objects.order_by("nome")
    serializer_class = CategoriaSerializer


class ProdutoViewSet(AuditedModelViewSet):
    queryset = Produto.objects.select_related("categoria").order_by("nome")
    serializer_class = ProdutoSerializer

    @action(detail=True, methods=["post"], url_path="movimentar-estoque")
    def movimentar_estoque(self, request, pk=None):
        product = self.get_object()
        try:
            delta = str(request.data["quantidade"])
            from decimal import Decimal, InvalidOperation
            delta = Decimal(delta)
        except (KeyError, InvalidOperation, TypeError, ValueError) as exc:
            raise ValidationError({"quantidade": "Informe uma quantidade numérica."}) from exc
        kind = request.data.get("tipo")
        reason = str(request.data.get("motivo", ""))[:2000]
        if kind not in {"ENTRADA", "AJUSTE"} or delta == 0:
            raise ValidationError("Use tipo ENTRADA ou AJUSTE e uma quantidade diferente de zero.")
        if kind == "ENTRADA" and delta < 0:
            raise ValidationError({"quantidade": "A entrada precisa ser positiva."})
        try:
            with transaction.atomic(), connection.cursor() as cursor:
                set_audit_user(request.user.id)
                cursor.execute("SELECT dbo.fn_movimentar_estoque(%s, %s, %s, NULL, %s)", [product.id, delta, kind, reason or None])
                new_balance = cursor.fetchone()[0]
        except DatabaseError as exc:
            raise ValidationError("A movimentação não pôde ser concluída. Confira o saldo e os dados informados.") from exc
        return Response({"produto_id": product.id, "estoque_atual": new_balance})


class LojaViewSet(AuditedModelViewSet):
    queryset = Loja.objects.order_by("nome")
    serializer_class = LojaSerializer

    def get_queryset(self):
        inicio_dia = timezone.localtime().replace(hour=0, minute=0, second=0, microsecond=0)
        inicio_proximo_dia = inicio_dia + timedelta(days=1)
        return Loja.objects.annotate(
            pedidos_hoje=Count(
                "pedido",
                filter=Q(pedido__criado_em__gte=inicio_dia, pedido__criado_em__lt=inicio_proximo_dia),
            )
        ).order_by("nome")


class ClienteViewSet(AuditedModelViewSet):
    queryset = Cliente.objects.order_by("nome")
    serializer_class = ClienteSerializer


class PedidoViewSet(AuditedModelViewSet):
    queryset = Pedido.objects.select_related("cliente", "loja").prefetch_related("pedidoitem_set__produto").order_by("-criado_em")
    serializer_class = PedidoSerializer

    @action(detail=True, methods=["patch"], url_path="status")
    def atualizar_status(self, request, pk=None):
        pedido = self.get_object()
        novo_status = str(request.data.get("status", "")).strip()
        status_permitidos = {"Pendente", "Separando", "Pago", "Enviado", "Entregue", "Cancelado"}
        if novo_status not in status_permitidos:
            raise ValidationError({"status": "Selecione um status válido para o pedido."})

        with transaction.atomic():
            set_audit_user(request.user.id)
            pedido.status = novo_status
            if novo_status == "Pago" and pedido.pago_em is None:
                pedido.pago_em = timezone.now()
            pedido.save()

        pedido = self.get_queryset().get(pk=pedido.pk)
        return Response(self.get_serializer(pedido).data)

    @action(detail=False, methods=["post"], url_path="com-itens")
    def create_with_items(self, request):
        from decimal import Decimal, InvalidOperation

        lines = request.data.get("itens")
        if not isinstance(lines, list) or not lines:
            raise ValidationError({"itens": "Inclua pelo menos um produto no pedido."})

        pedido_data = request.data.copy()
        pedido_data.pop("itens", None)
        serializer = self.get_serializer(data=pedido_data)
        serializer.is_valid(raise_exception=True)

        normalized_lines = []
        for index, line in enumerate(lines, start=1):
            if not isinstance(line, dict):
                raise ValidationError({"itens": f"O item {index} está inválido."})
            try:
                product_id = int(line.get("produto"))
                quantity = Decimal(str(line.get("quantidade")))
            except (TypeError, ValueError, InvalidOperation):
                raise ValidationError({"itens": f"Informe produto e quantidade válidos no item {index}."})
            if quantity <= 0 or quantity != quantity.to_integral_value():
                raise ValidationError({"itens": f"A quantidade do item {index} deve ser um inteiro maior que zero."})
            try:
                product = Produto.objects.get(pk=product_id, ativo=True)
            except Produto.DoesNotExist:
                raise ValidationError({"itens": f"O produto do item {index} não existe ou está inativo."})
            normalized_lines.append((product, quantity))

        with transaction.atomic():
            set_audit_user(request.user.id)
            with connection.cursor() as cursor:
                cursor.execute("SELECT dbo.fn_gerar_numero_pedido()")
                number = cursor.fetchone()[0]
            order = serializer.save(numero=number, usuario_id=request.user.id)
            for product, quantity in normalized_lines:
                PedidoItem.objects.create(
                    pedido=order,
                    produto=product,
                    quantidade=quantity,
                    preco_unitario=product.preco,
                )

        order = self.get_queryset().get(pk=order.pk)
        return Response(self.get_serializer(order).data, status=status.HTTP_201_CREATED)

    def perform_create(self, serializer):
        with transaction.atomic():
            set_audit_user(self.request.user.id)
            with connection.cursor() as cursor:
                cursor.execute("SELECT dbo.fn_gerar_numero_pedido()")
                number = cursor.fetchone()[0]
            serializer.save(numero=number, usuario_id=self.request.user.id)

    def perform_destroy(self, instance):
        if instance.status != "Cancelado":
            raise ValidationError("Cancele o pedido antes de removê-lo.")
        super().perform_destroy(instance)


class PedidoItemViewSet(AuditedModelViewSet):
    queryset = PedidoItem.objects.select_related("pedido", "produto").order_by("id")
    serializer_class = PedidoItemSerializer


class PromocaoViewSet(AuditedModelViewSet):
    queryset = Promocao.objects.order_by("-criado_em")
    serializer_class = PromocaoSerializer

    def perform_create(self, serializer):
        with transaction.atomic():
            set_audit_user(self.request.user.id)
            serializer.save(criado_por=self.request.user.id)


class ChamadoViewSet(viewsets.ModelViewSet):
    serializer_class = ChamadoSerializer

    def get_queryset(self):
        return Chamado.objects.filter(usuario_id=self.request.user.id).order_by("-criado_em")

    def perform_create(self, serializer):
        with transaction.atomic():
            set_audit_user(self.request.user.id)
            with connection.cursor() as cursor:
                cursor.execute("SELECT dbo.fn_gerar_protocolo_chamado()")
                protocol = cursor.fetchone()[0]
            serializer.save(protocolo=protocol, usuario_id=self.request.user.id, conta_id=self.request.user.conta_id)


class NotificacaoViewSet(viewsets.ModelViewSet):
    serializer_class = NotificacaoSerializer
    http_method_names = ["get", "patch", "head", "options"]

    def get_queryset(self):
        return Notificacao.objects.filter(usuario_id=self.request.user.id).order_by("-criada_em")


