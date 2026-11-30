"""对象存储抽象：统一头像文件的写入与公开 URL 生成。

- 配置了 STORAGE_ENDPOINT 时使用 MinIO（S3 兼容）；
- 未配置时回退为本地文件存储（data/uploads，由 /uploads 静态路由提供）。

业务层只依赖 ObjectStorage 协议，不绑定具体厂商。
"""

from __future__ import annotations

import asyncio
from pathlib import Path

from api import config


class ObjectStorage:
    """存储后端协议（最小接口）。"""

    def ensure_bucket(self) -> None:
        """确保桶/目录存在；MinIO 额外设置公开读策略。"""
        raise NotImplementedError

    def put_object(self, key: str, data: bytes, content_type: str) -> str:
        """写入对象并返回可公开访问的 URL。"""
        raise NotImplementedError


class LocalFileStorage(ObjectStorage):
    """本地文件兜底：写到 data/uploads，返回 /uploads/{key}。"""

    def __init__(self, base_dir: Path | None = None, public_base: str = "/uploads") -> None:
        self.base_dir = base_dir or config.UPLOAD_DIR
        self.public_base = public_base.rstrip("/")

    def ensure_bucket(self) -> None:
        self.base_dir.mkdir(parents=True, exist_ok=True)

    def put_object(self, key: str, data: bytes, content_type: str) -> str:
        self.ensure_bucket()
        target = self.base_dir / key
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
        return f"{self.public_base}/{key}"


class MinioStorage(ObjectStorage):
    """MinIO（S3 兼容）存储后端。SDK 调用为同步，业务层用 asyncio.to_thread 包装。"""

    def __init__(
        self,
        endpoint: str,
        access_key: str,
        secret_key: str,
        bucket: str,
        public_base_url: str,
        secure: bool = False,
    ) -> None:
        from minio import Minio  # 延迟导入：本地兜底时无需该依赖

        self.endpoint = endpoint
        self.bucket = bucket
        self.public_base_url = public_base_url.rstrip("/")
        self._client = Minio(
            endpoint,
            access_key=access_key,
            secret_key=secret_key,
            secure=secure,
        )

    def ensure_bucket(self) -> None:
        from minio.error import S3Error

        try:
            if not self._client.bucket_exists(self.bucket):
                self._client.make_bucket(self.bucket)
            # 匿名公开读：头像本身非敏感信息，简化前端渲染
            policy = {
                "Version": "2012-10-17",
                "Statement": [
                    {
                        "Effect": "Allow",
                        "Principal": {"AWS": "*"},
                        "Action": ["s3:GetObject"],
                        "Resource": [f"arn:aws:s3:::{self.bucket}/*"],
                    }
                ],
            }
            import json

            self._client.set_bucket_policy(self.bucket, json.dumps(policy))
        except S3Error:
            # 权限不足等场景不阻断启动，上传时再报错
            pass

    def put_object(self, key: str, data: bytes, content_type: str) -> str:
        import io

        self._client.put_object(
            self.bucket,
            key,
            io.BytesIO(data),
            length=len(data),
            content_type=content_type,
        )
        return f"{self.public_base_url}/{self.bucket}/{key}"


def make_storage() -> ObjectStorage:
    """按配置选择存储后端。"""
    if config.STORAGE_ENDPOINT:
        public_base = config.STORAGE_PUBLIC_BASE_URL or (
            f"http{'s' if config.STORAGE_SECURE else ''}://{config.STORAGE_ENDPOINT}"
        )
        return MinioStorage(
            endpoint=config.STORAGE_ENDPOINT,
            access_key=config.STORAGE_ACCESS_KEY,
            secret_key=config.STORAGE_SECRET_KEY,
            bucket=config.STORAGE_BUCKET,
            public_base_url=public_base,
            secure=config.STORAGE_SECURE,
        )
    return LocalFileStorage()


# 模块级单例，业务层直接引用；测试可 patch
storage: ObjectStorage = make_storage()


def ensure_storage_ready() -> None:
    """启动时确保存储桶/目录就绪（同步、幂等）。"""
    storage.ensure_bucket()


async def put_object_async(key: str, data: bytes, content_type: str) -> str:
    """异步包装：SDK 的同步网络调用放进线程池，避免阻塞事件循环。"""
    return await asyncio.to_thread(storage.put_object, key, data, content_type)
