# 连接 OPC UA
# gripper_control/client/connect.py
# 取自 Data_Function/ABB/Client/connect.py，未改动。
#
# 与 KUKA10/connect.py 同一套接口，额外做了两件事：
#   1) 运行时解析命名空间索引，把 NodeSpec 里的 {ns} 占位替换掉；
#   2) 支持带用户名/密码与 Basic256Sha256 证书的安全连接（夹爪服务端需要）。

import asyncio
import socket
from pathlib import Path
from typing import Any, Dict, List, Optional

from asyncua import Client, ua
from asyncua.common.node import Node

NodeSpec = str


class OPCUAConnector:
    """
    - 支持两类 NodeSpec（其中 {ns} 会被替换为真实命名空间索引）：
      1) 绝对 NodeId: "ns={ns};s=Position_X_Actual" 或 "ns=2;i=1234"
      2) 浏览路径:    "path:Objects/{ns}:Gripper_1/{ns}:Controls"
    """

    def __init__(
        self,
        endpoint: str,
        namespace_uri: Optional[str] = None,
        timeout: float = 15.0,
        username: Optional[str] = None,
        password: Optional[str] = None,
        security: bool = False,
        client_cert: Optional[str] = None,
        client_key: Optional[str] = None,
        server_cert: Optional[str] = None,
    ):
        self.endpoint = endpoint
        self.namespace_uri = namespace_uri
        self.timeout = timeout
        self.username = username
        self.password = password
        self.security = security
        self.client_cert = client_cert
        self.client_key = client_key
        self.server_cert = server_cert

        self.client: Optional[Client] = None
        self.ns_idx: Optional[int] = None
        self._cache: Dict[NodeSpec, Node] = {}

    # ---------- 连接 ----------
    async def _setup_security(self):
        """按需生成客户端自签证书并设置 Basic256Sha256 策略。"""
        from asyncua.crypto.security_policies import SecurityPolicyBasic256Sha256
        from asyncua.crypto.cert_gen import setup_self_signed_certificate
        from cryptography.x509.oid import ExtendedKeyUsageOID

        cert = Path(self.client_cert)
        key = Path(self.client_key)
        cert.parent.mkdir(parents=True, exist_ok=True)

        host = socket.gethostname()
        app_uri = f"urn:{host}:abb:client"
        await setup_self_signed_certificate(
            key, cert, app_uri, host,
            [ExtendedKeyUsageOID.CLIENT_AUTH],
            {"countryName": "NZ", "stateOrProvinceName": "AKL",
             "localityName": "NA", "organizationName": "UoA"},
        )
        self.client.application_uri = app_uri
        await self.client.set_security(
            SecurityPolicyBasic256Sha256,
            certificate=str(cert),
            private_key=str(key),
            server_certificate=(str(self.server_cert) if self.server_cert else None),
        )

    async def connect(self):
        self.client = Client(self.endpoint, timeout=self.timeout)

        if self.security:
            await self._setup_security()
        if self.username:
            self.client.set_user(self.username)
        if self.password:
            self.client.set_password(self.password)

        await self.client.connect()

        # 解析命名空间索引；解析不到就退回 2（服务端默认注册的第一个自定义 ns）
        if self.namespace_uri:
            try:
                self.ns_idx = await self.client.get_namespace_index(self.namespace_uri)
            except Exception:
                self.ns_idx = 2
        else:
            self.ns_idx = 2

    async def disconnect(self):
        if self.client:
            try:
                await self.client.disconnect()
            except Exception:
                pass
        self.client = None
        self._cache.clear()

    # ---------- NodeSpec 解析 ----------
    def resolve(self, spec: NodeSpec) -> NodeSpec:
        """把 {ns} 换成真实索引。"""
        return spec.format(ns=self.ns_idx if self.ns_idx is not None else 2)

    def _is_path_spec(self, spec: NodeSpec) -> bool:
        return isinstance(spec, str) and spec.startswith("path:")

    async def _resolve_path(self, spec: NodeSpec) -> Node:
        """用带命名空间索引的浏览路径解析到 Node。"""
        assert self.client is not None
        path = spec[len("path:"):]
        parts = [p for p in path.strip().split("/") if p]
        node = self.client.nodes.objects
        for part in (parts[1:] if parts and parts[0] == "Objects" else parts):
            ns_idx, name = part.split(":", 1)
            node = await node.get_child(ua.QualifiedName(name, int(ns_idx)))
        return node

    async def _ensure_node(self, spec: NodeSpec) -> Node:
        spec = self.resolve(spec)
        if spec in self._cache:
            return self._cache[spec]
        if self._is_path_spec(spec):
            node = await self._resolve_path(spec)
        else:
            node = self.client.get_node(spec)
        self._cache[spec] = node
        return node

    async def node(self, spec: NodeSpec) -> Node:
        return await self._ensure_node(spec)

    # ---------- 简化读写 ----------
    async def read_value(self, spec: NodeSpec):
        node = await self._ensure_node(spec)
        return await node.read_value()

    async def write_value(self, spec: NodeSpec, value, vtype: Optional[ua.VariantType] = None):
        node = await self._ensure_node(spec)
        if vtype:
            await node.write_value(ua.DataValue(ua.Variant(value, vtype)))
        else:
            await node.write_value(value)

    async def read_bool(self, spec: NodeSpec) -> bool:
        return bool(await self.read_value(spec))

    async def write_bool(self, spec: NodeSpec, value: bool):
        await self.write_value(spec, bool(value), ua.VariantType.Boolean)

    async def read_many(self, specs: Dict[str, NodeSpec]) -> Dict[str, Any]:
        """按 key -> spec 批量读取，返回 key -> value。"""
        out: Dict[str, Any] = {}
        for key, spec in specs.items():
            out[key] = await self.read_value(spec)
        return out

    # ---------- 方法调用 ----------
    async def call_method(self, parent_spec: NodeSpec, method_name: str, *args):
        """
        调用挂在 parent 对象下的 OPC UA Method。
        args 若需要指定类型，请传入 ua.Variant(value, ua.VariantType.X)。
        """
        parent = await self._ensure_node(parent_spec)
        qname = ua.QualifiedName(method_name, self.ns_idx if self.ns_idx is not None else 2)
        return await parent.call_method(qname, *args)

    # ---------- 订阅 ----------
    async def subscribe(self, specs: List[NodeSpec], handler, publish_interval_ms: int = 200):
        """
        handler 必须实现 datachange_notification(self, node, val, data)
        返回 (subscription, handles)
        """
        sub = await self.client.create_subscription(publish_interval_ms, handler)
        handles = []
        for s in specs:
            n = await self._ensure_node(s)
            handles.append(await sub.subscribe_data_change(n))
        return sub, handles

    # ---------- 工具 ----------
    async def wait_value(self, spec: NodeSpec, expected, timeout: float, poll: float = 0.1) -> bool:
        """轮询直到节点值等于 expected，或超时返回 False。"""
        deadline = asyncio.get_event_loop().time() + timeout
        while True:
            try:
                if await self.read_value(spec) == expected:
                    return True
            except Exception:
                pass
            if asyncio.get_event_loop().time() >= deadline:
                return False
            await asyncio.sleep(poll)
