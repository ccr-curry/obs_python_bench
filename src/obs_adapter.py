#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
OBS 适配器模块
封装华为云 OBS Python SDK 的所有操作
"""

import threading
from log import LOG_DEBUG, LOG_INFO, LOG_WARN, LOG_ERROR


class OBSError(Exception):
    """OBS 操作错误"""

    def __init__(self, message, status_code=None, request_id=None):
        super().__init__(message)
        self.status_code = status_code
        self.request_id = request_id


class OBSAdapter:
    """
    OBS 适配器类
    封装所有 OBS 操作，提供统一的接口
    """

    def __init__(self, args):
        """
        初始化 OBS 适配器

        Args:
            args: WorkerArgs 参数对象
        """
        self.args = args
        self.client = None
        self._lock = threading.Lock()
        self._init_client()

    def _init_client(self):
        """初始化 OBS 客户端"""
        try:
            from obs import ObsClient

            # 构建认证信息
            if self.args.config.is_temporary_token and self.args.effective_token:
                access_key_id = self.args.effective_ak
                secret_access_key = self.args.effective_sk
                security_token = self.args.effective_token
            else:
                access_key_id = self.args.effective_ak
                secret_access_key = self.args.effective_sk
                security_token = None

            # 创建 OBS 客户端 - 使用基本参数
            if security_token:
                self.client = ObsClient(
                    access_key_id=access_key_id,
                    secret_access_key=secret_access_key,
                    security_token=security_token,
                    server=self.args.config.endpoint
                )
            else:
                self.client = ObsClient(
                    access_key_id=access_key_id,
                    secret_access_key=secret_access_key,
                    server=self.args.config.endpoint
                )

            LOG_DEBUG("OBS client initialized for thread %d", self.args.thread_id)

        except ImportError:
            LOG_ERROR("OBS SDK not installed. Please run: bash scripts/install_sdk.sh")
            raise OBSError("OBS SDK not installed")
        except Exception as e:
            LOG_ERROR("Failed to initialize OBS client: %s", str(e))
            raise OBSError(f"Failed to initialize OBS client: {str(e)}")

    def _extract_request_id(self, response):
        """从响应中提取 RequestID"""
        try:
            if response and hasattr(response, 'responseHeaders') and response.responseHeaders:
                return response.responseHeaders.get('x-obs-request-id', '-')
            elif response and hasattr(response, 'header'):
                return response.header.get('x-obs-request-id', '-')
        except Exception as e:
            LOG_DEBUG("Failed to extract request ID: %s", str(e))
        return '-'

    def run_create_bucket(self):
        """
        创建桶

        Returns:
            (status, request_id): 状态码和请求ID
        """
        try:
            bucket_location = self.args.config.bucket_location or "cn-north-4"

            response = self.client.createBucket(
                bucketName=self.args.effective_bucket,
                location=bucket_location
            )

            request_id = self._extract_request_id(response)

            if response.status >= 200 and response.status < 300:
                LOG_DEBUG("Bucket created: %s, RequestID: %s", self.args.effective_bucket, request_id)
                return (200, request_id)
            else:
                LOG_WARN("Create bucket failed: %s, Status: %d, RequestID: %s",
                        self.args.effective_bucket, response.status, request_id)
                return (response.status, request_id)

        except Exception as e:
            LOG_ERROR("Create bucket exception: %s, Error: %s", self.args.effective_bucket, str(e))
            return (0, '-')

    def run_delete_bucket(self):
        """
        删除桶

        Returns:
            (status, request_id): 状态码和请求ID
        """
        try:
            response = self.client.deleteBucket(self.args.effective_bucket)
            request_id = self._extract_request_id(response)

            if response.status >= 200 and response.status < 300:
                LOG_DEBUG("Bucket deleted: %s, RequestID: %s", self.args.effective_bucket, request_id)
                return (204, request_id)
            else:
                LOG_WARN("Delete bucket failed: %s, Status: %d, RequestID: %s",
                        self.args.effective_bucket, response.status, request_id)
                return (response.status, request_id)

        except Exception as e:
            LOG_ERROR("Delete bucket exception: %s, Error: %s", self.args.effective_bucket, str(e))
            return (0, '-')

    def run_put_object(self, key, data):
        """
        上传对象

        Args:
            key: 对象键
            data: 上传的数据 (bytes)

        Returns:
            (status, request_id): 状态码和请求ID
        """
        try:
            # 使用 bucketClient 来上传对象
            bucketClient = self.client.bucketClient(self.args.effective_bucket)
            response = bucketClient.putObject(objectKey=key, content=data)
            request_id = self._extract_request_id(response)

            if response.status >= 200 and response.status < 300:
                LOG_DEBUG("Object put: %s, Size: %d, RequestID: %s", key, len(data), request_id)
                return (200, request_id)
            else:
                LOG_WARN("Put object failed: %s, Status: %d, RequestID: %s",
                        key, response.status, request_id)
                return (response.status, request_id)

        except Exception as e:
            LOG_ERROR("Put object exception: %s, Error: %s", key, str(e))
            return (0, '-')

    def run_get_object(self, key, range_str=None):
        """
        下载对象

        Args:
            key: 对象键
            range_str: Range 范围字符串 (可选)

        Returns:
            (status, request_id, data): 状态码、请求ID和数据
        """
        try:
            bucketClient = self.client.bucketClient(self.args.effective_bucket)

            headers = {}
            if range_str:
                headers['Range'] = range_str

            response = bucketClient.getObject(
                objectKey=key,
                loadStreamInMemory=True
            )

            request_id = self._extract_request_id(response)

            if response.status >= 200 and response.status < 300:
                data = b''
                if hasattr(response, 'body') and response.body:
                    if hasattr(response.body, 'responseBuffer'):
                        data = response.body.responseBuffer if response.body.responseBuffer else b''
                    else:
                        data = response.body if isinstance(response.body, bytes) else b''

                LOG_DEBUG("Object get: %s, Size: %d, RequestID: %s", key, len(data), request_id)
                return (response.status, request_id, data)
            else:
                LOG_WARN("Get object failed: %s, Status: %d, RequestID: %s",
                        key, response.status, request_id)
                return (response.status, request_id, b'')

        except Exception as e:
            LOG_ERROR("Get object exception: %s, Error: %s", key, str(e))
            return (0, '-', b'')

    def run_delete_object(self, key):
        """
        删除对象

        Args:
            key: 对象键

        Returns:
            (status, request_id): 状态码和请求ID
        """
        try:
            bucketClient = self.client.bucketClient(self.args.effective_bucket)
            response = bucketClient.deleteObject(objectKey=key)
            request_id = self._extract_request_id(response)

            if response.status >= 200 and response.status < 300:
                LOG_DEBUG("Object deleted: %s, RequestID: %s", key, request_id)
                return (204, request_id)
            else:
                LOG_WARN("Delete object failed: %s, Status: %d, RequestID: %s",
                        key, response.status, request_id)
                return (response.status, request_id)

        except Exception as e:
            LOG_ERROR("Delete object exception: %s, Error: %s", key, str(e))
            return (0, '-')

    def run_multipart_upload(self, key, part_size, part_count):
        """
        分段上传

        Args:
            key: 对象键
            part_size: 每段大小
            part_count: 段数量

        Returns:
            (status, request_id): 状态码和请求ID
        """
        upload_id = None
        try:
            bucketClient = self.client.bucketClient(self.args.effective_bucket)

            # 1. 初始化分段上传
            response = bucketClient.initiateMultipartUpload(objectKey=key)
            request_id = self._extract_request_id(response)

            if response.status < 200 or response.status >= 300:
                LOG_WARN("Initiate multipart upload failed: %s, Status: %d", key, response.status)
                return (response.status, request_id)

            upload_id = response.body.uploadId
            LOG_DEBUG("Initiate multipart upload: %s, UploadID: %s", key, upload_id)

            # 2. 上传各个分段
            parts = []
            for part_number in range(1, part_count + 1):
                part_data = self.args.get_data(part_size)
                response = bucketClient.uploadPart(
                    objectKey=key,
                    partNumber=part_number,
                    uploadId=upload_id,
                    content=part_data
                )

                if response.status >= 200 and response.status < 300:
                    etag = response.body.etag
                    parts.append({
                        'PartNumber': part_number,
                        'ETag': etag
                    })
                    LOG_DEBUG("Uploaded part %d/%d for %s", part_number, part_count, key)
                else:
                    LOG_WARN("Upload part failed: %s, Part: %d, Status: %d",
                            key, part_number, response.status)
                    # 中止分段上传
                    try:
                        bucketClient.abortMultipartUpload(
                            objectKey=key,
                            uploadId=upload_id
                        )
                    except:
                        pass
                    return (response.status, self._extract_request_id(response))

            # 3. 完成分段上传
            from obs import CompleteMultipartUploadRequest, CompletePart
            complete_parts = []
            for part in parts:
                complete_parts.append(CompletePart(partNum=part['PartNumber'], etag=part['ETag']))
            complete_request = CompleteMultipartUploadRequest(complete_parts)
            response = bucketClient.completeMultipartUpload(key, upload_id, complete_request)

            request_id = self._extract_request_id(response)

            if response.status >= 200 and response.status < 300:
                LOG_DEBUG("Multipart upload completed: %s, RequestID: %s", key, request_id)
                return (200, request_id)
            else:
                LOG_WARN("Complete multipart upload failed: %s, Status: %d", key, response.status)
                return (response.status, request_id)

        except Exception as e:
            LOG_ERROR("Multipart upload exception: %s, Error: %s", key, str(e))
            # 尝试中止分段上传
            if upload_id:
                try:
                    bucketClient = self.client.bucketClient(self.args.effective_bucket)
                    bucketClient.abortMultipartUpload(
                        objectKey=key,
                        uploadId=upload_id
                    )
                except:
                    pass
            return (0, '-')

    def run_resumable_upload(self, key, file_path, task_num):
        """
        断点续传上传

        Args:
            key: 对象键
            file_path: 本地文件路径
            task_num: 并发任务数

        Returns:
            (status, request_id): 状态码和请求ID
        """
        try:
            response = self.client.uploadFile(
                bucketName=self.args.effective_bucket,
                objectKey=key,
                uploadFile=file_path,
                partSize=self.args.config.part_size,
                taskNum=task_num,
                enableCheckpoint=self.args.config.enable_checkpoint
            )
            request_id = self._extract_request_id(response)

            if response.status >= 200 and response.status < 300:
                LOG_DEBUG("Resumable upload completed: %s, RequestID: %s", key, request_id)
                return (200, request_id)
            else:
                LOG_WARN("Resumable upload failed: %s, Status: %d, RequestID: %s",
                        key, response.status, request_id)
                return (response.status, request_id)

        except Exception as e:
            LOG_ERROR("Resumable upload exception: %s, Error: %s", key, str(e))
            return (0, '-')

    def close(self):
        """关闭 OBS 客户端连接"""
        if self.client:
            try:
                self.client.close()
                LOG_DEBUG("OBS client closed for thread %d", self.args.thread_id)
            except Exception as e:
                LOG_WARN("Failed to close OBS client: %s", str(e))
