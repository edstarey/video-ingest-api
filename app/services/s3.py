"""S3 service for file storage operations."""

from __future__ import annotations

import logging
from datetime import datetime, timedelta
from typing import Any, BinaryIO, Optional
from urllib.parse import urlparse

import boto3
from botocore.exceptions import ClientError, NoCredentialsError
from botocore.config import Config

from app.core.config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()


class S3Service:
    """Service for S3 file operations."""

    def __init__(self):
        """Initialize S3 service."""
        self.bucket_name = settings.s3_bucket_name
        self.region = settings.aws_region
        
        # Configure S3 client with retry and timeout settings
        config = Config(
            region_name=self.region,
            retries={"max_attempts": 3, "mode": "adaptive"},
            max_pool_connections=50,
        )
        
        try:
            self.s3_client = boto3.client(
                "s3",
                aws_access_key_id=settings.aws_access_key_id,
                aws_secret_access_key=settings.aws_secret_access_key,
                config=config,
            )
            self.s3_resource = boto3.resource(
                "s3",
                aws_access_key_id=settings.aws_access_key_id,
                aws_secret_access_key=settings.aws_secret_access_key,
                config=config,
            )
        except NoCredentialsError:
            logger.error("AWS credentials not found")
            raise

    def create_presigned_url(
        self,
        key: str,
        operation: str = "get_object",
        expires_in: int = 3600,
        **kwargs: Any,
    ) -> Optional[str]:
        """Generate a presigned URL for S3 operations."""
        try:
            params = {"Bucket": self.bucket_name, "Key": key}
            params.update(kwargs)
            
            url = self.s3_client.generate_presigned_url(
                operation,
                Params=params,
                ExpiresIn=expires_in,
            )
            return url
        except ClientError as e:
            logger.error(f"Error generating presigned URL: {e}")
            return None

    def create_multipart_upload(self, key: str, content_type: str) -> Optional[str]:
        """Create a multipart upload."""
        try:
            response = self.s3_client.create_multipart_upload(
                Bucket=self.bucket_name,
                Key=key,
                ContentType=content_type,
                Metadata={
                    "uploaded_at": datetime.utcnow().isoformat(),
                    "service": "video-ingest",
                },
            )
            return response["UploadId"]
        except ClientError as e:
            logger.error(f"Error creating multipart upload: {e}")
            return None

    def generate_presigned_upload_urls(
        self,
        key: str,
        upload_id: str,
        total_parts: int,
        expires_in: int = 3600,
    ) -> list[str]:
        """Generate presigned URLs for multipart upload parts."""
        urls = []
        
        for part_number in range(1, total_parts + 1):
            try:
                url = self.s3_client.generate_presigned_url(
                    "upload_part",
                    Params={
                        "Bucket": self.bucket_name,
                        "Key": key,
                        "UploadId": upload_id,
                        "PartNumber": part_number,
                    },
                    ExpiresIn=expires_in,
                )
                urls.append(url)
            except ClientError as e:
                logger.error(f"Error generating presigned URL for part {part_number}: {e}")
                return []
        
        return urls

    def complete_multipart_upload(
        self,
        key: str,
        upload_id: str,
        parts: list[dict[str, Any]],
    ) -> bool:
        """Complete a multipart upload."""
        try:
            self.s3_client.complete_multipart_upload(
                Bucket=self.bucket_name,
                Key=key,
                UploadId=upload_id,
                MultipartUpload={"Parts": parts},
            )
            return True
        except ClientError as e:
            logger.error(f"Error completing multipart upload: {e}")
            return False

    def abort_multipart_upload(self, key: str, upload_id: str) -> bool:
        """Abort a multipart upload."""
        try:
            self.s3_client.abort_multipart_upload(
                Bucket=self.bucket_name,
                Key=key,
                UploadId=upload_id,
            )
            return True
        except ClientError as e:
            logger.error(f"Error aborting multipart upload: {e}")
            return False

    def upload_file(
        self,
        file_obj: BinaryIO,
        key: str,
        content_type: str,
        metadata: Optional[dict[str, str]] = None,
    ) -> bool:
        """Upload a file to S3."""
        try:
            extra_args = {
                "ContentType": content_type,
                "Metadata": metadata or {},
            }
            
            self.s3_client.upload_fileobj(
                file_obj,
                self.bucket_name,
                key,
                ExtraArgs=extra_args,
            )
            return True
        except ClientError as e:
            logger.error(f"Error uploading file: {e}")
            return False

    def download_file(self, key: str, file_path: str) -> bool:
        """Download a file from S3."""
        try:
            self.s3_client.download_file(self.bucket_name, key, file_path)
            return True
        except ClientError as e:
            logger.error(f"Error downloading file: {e}")
            return False

    def delete_file(self, key: str) -> bool:
        """Delete a file from S3."""
        try:
            self.s3_client.delete_object(Bucket=self.bucket_name, Key=key)
            return True
        except ClientError as e:
            logger.error(f"Error deleting file: {e}")
            return False

    def copy_file(self, source_key: str, dest_key: str) -> bool:
        """Copy a file within S3."""
        try:
            copy_source = {"Bucket": self.bucket_name, "Key": source_key}
            self.s3_client.copy_object(
                CopySource=copy_source,
                Bucket=self.bucket_name,
                Key=dest_key,
            )
            return True
        except ClientError as e:
            logger.error(f"Error copying file: {e}")
            return False

    def get_file_info(self, key: str) -> Optional[dict[str, Any]]:
        """Get file metadata from S3."""
        try:
            response = self.s3_client.head_object(Bucket=self.bucket_name, Key=key)
            return {
                "size": response["ContentLength"],
                "last_modified": response["LastModified"],
                "content_type": response.get("ContentType"),
                "metadata": response.get("Metadata", {}),
                "etag": response["ETag"].strip('"'),
            }
        except ClientError as e:
            logger.error(f"Error getting file info: {e}")
            return None

    def file_exists(self, key: str) -> bool:
        """Check if a file exists in S3."""
        try:
            self.s3_client.head_object(Bucket=self.bucket_name, Key=key)
            return True
        except ClientError:
            return False

    def list_files(self, prefix: str = "", max_keys: int = 1000) -> list[dict[str, Any]]:
        """List files in S3 bucket with optional prefix."""
        try:
            response = self.s3_client.list_objects_v2(
                Bucket=self.bucket_name,
                Prefix=prefix,
                MaxKeys=max_keys,
            )
            
            files = []
            for obj in response.get("Contents", []):
                files.append({
                    "key": obj["Key"],
                    "size": obj["Size"],
                    "last_modified": obj["LastModified"],
                    "etag": obj["ETag"].strip('"'),
                })
            
            return files
        except ClientError as e:
            logger.error(f"Error listing files: {e}")
            return []

    def generate_download_url(self, key: str, expires_in: int = 3600) -> Optional[str]:
        """Generate a presigned download URL."""
        return self.create_presigned_url(key, "get_object", expires_in)

    def get_public_url(self, key: str) -> str:
        """Get public URL for a file (if bucket allows public access)."""
        return f"https://{self.bucket_name}.s3.{self.region}.amazonaws.com/{key}"


# Global S3 service instance
s3_service = S3Service()
