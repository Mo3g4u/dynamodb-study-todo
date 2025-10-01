"""
DynamoDBクライアント
DynamoDBへの接続と基本的な操作を提供
"""

import boto3
from boto3.dynamodb.conditions import Key, Attr
from botocore.exceptions import ClientError
from typing import Dict, Any, List, Optional
import os
from decimal import Decimal

class DynamoDBClient:
    """DynamoDBへのアクセスを管理するクライアントクラス"""

    def __init__(self, table_name: str = 'TaskManagement', endpoint_url: str = None):
        """
        DynamoDBクライアントを初期化

        Args:
            table_name: 操作対象のテーブル名
            endpoint_url: DynamoDBのエンドポイントURL（ローカル開発用）
        """
        self.table_name = table_name
        self.endpoint_url = endpoint_url or os.getenv('DYNAMODB_ENDPOINT_URL', 'http://localhost:8000')

        # DynamoDBリソースとテーブルを初期化
        self.dynamodb = boto3.resource(
            'dynamodb',
            endpoint_url=self.endpoint_url,
            region_name=os.getenv('AWS_REGION', 'us-east-1'),
            aws_access_key_id=os.getenv('AWS_ACCESS_KEY_ID', 'dummy'),
            aws_secret_access_key=os.getenv('AWS_SECRET_ACCESS_KEY', 'dummy')
        )
        self.table = self.dynamodb.Table(self.table_name)

    def put_item(self, item: Dict[str, Any], condition_expression: str = None) -> Dict[str, Any]:
        """
        アイテムを追加または更新

        Args:
            item: 追加するアイテム
            condition_expression: 条件式（オプション）

        Returns:
            DynamoDBのレスポンス
        """
        try:
            kwargs = {'Item': item}
            if condition_expression:
                kwargs['ConditionExpression'] = condition_expression

            response = self.table.put_item(**kwargs)
            return response
        except ClientError as e:
            print(f"Error putting item: {e}")
            raise

    def get_item(self, pk: str, sk: str) -> Optional[Dict[str, Any]]:
        """
        単一アイテムを取得

        Args:
            pk: パーティションキー
            sk: ソートキー

        Returns:
            取得したアイテム、存在しない場合はNone
        """
        try:
            response = self.table.get_item(
                Key={
                    'PK': pk,
                    'SK': sk
                }
            )
            return response.get('Item')
        except ClientError as e:
            print(f"Error getting item: {e}")
            raise

    def query(self,
             key_condition: str = None,
             pk: str = None,
             sk_begins_with: str = None,
             index_name: str = None,
             filter_expression: Any = None,
             limit: int = None) -> List[Dict[str, Any]]:
        """
        クエリを実行してアイテムを取得

        Args:
            key_condition: キー条件式
            pk: パーティションキー値
            sk_begins_with: ソートキーのプレフィックス
            index_name: 使用するインデックス名
            filter_expression: フィルター式
            limit: 取得するアイテムの最大数

        Returns:
            クエリ結果のアイテムリスト
        """
        try:
            kwargs = {}

            # キー条件式の構築
            if key_condition:
                kwargs['KeyConditionExpression'] = key_condition
            elif pk:
                # インデックスに応じてキー属性名を選択
                if index_name == 'StatusIndex':
                    pk_attr = 'GSI1PK'
                    sk_attr = 'GSI1SK'
                elif index_name == 'UserTaskIndex':
                    pk_attr = 'GSI2PK'
                    sk_attr = 'GSI2SK'
                else:
                    pk_attr = 'PK'
                    sk_attr = 'SK'

                key_cond = Key(pk_attr).eq(pk)
                if sk_begins_with:
                    key_cond = key_cond & Key(sk_attr).begins_with(sk_begins_with)
                kwargs['KeyConditionExpression'] = key_cond

            # インデックスの指定
            if index_name:
                kwargs['IndexName'] = index_name

            # フィルター式の追加
            if filter_expression:
                kwargs['FilterExpression'] = filter_expression

            # 取得数の制限
            if limit:
                kwargs['Limit'] = limit

            # ページネーション対応
            items = []
            last_evaluated_key = None

            while True:
                if last_evaluated_key:
                    kwargs['ExclusiveStartKey'] = last_evaluated_key

                response = self.table.query(**kwargs)
                items.extend(response['Items'])

                last_evaluated_key = response.get('LastEvaluatedKey')
                if not last_evaluated_key or (limit and len(items) >= limit):
                    break

            return items[:limit] if limit else items

        except ClientError as e:
            print(f"Error querying items: {e}")
            raise

    def update_item(self,
                   pk: str,
                   sk: str,
                   update_expression: str,
                   expression_attribute_values: Dict[str, Any],
                   condition_expression: str = None,
                   expression_attribute_names: Dict[str, str] = None) -> Dict[str, Any]:
        """
        アイテムを更新

        Args:
            pk: パーティションキー
            sk: ソートキー
            update_expression: 更新式
            expression_attribute_values: 式の属性値
            condition_expression: 条件式（オプション）
            expression_attribute_names: 属性名のプレースホルダー（オプション）

        Returns:
            更新後のアイテム
        """
        try:
            kwargs = {
                'Key': {'PK': pk, 'SK': sk},
                'UpdateExpression': update_expression,
                'ExpressionAttributeValues': expression_attribute_values,
                'ReturnValues': 'ALL_NEW'
            }

            if condition_expression:
                kwargs['ConditionExpression'] = condition_expression

            if expression_attribute_names:
                kwargs['ExpressionAttributeNames'] = expression_attribute_names

            response = self.table.update_item(**kwargs)
            return response.get('Attributes')

        except ClientError as e:
            print(f"Error updating item: {e}")
            raise

    def delete_item(self, pk: str, sk: str,
                   condition_expression: str = None,
                   expression_attribute_names: Dict[str, str] = None,
                   expression_attribute_values: Dict[str, Any] = None) -> Dict[str, Any]:
        """
        アイテムを削除

        Args:
            pk: パーティションキー
            sk: ソートキー
            condition_expression: 条件式（オプション）
            expression_attribute_names: 属性名のプレースホルダー（オプション）
            expression_attribute_values: 式の属性値（オプション）

        Returns:
            削除されたアイテム
        """
        try:
            kwargs = {
                'Key': {'PK': pk, 'SK': sk},
                'ReturnValues': 'ALL_OLD'
            }

            if condition_expression:
                kwargs['ConditionExpression'] = condition_expression

            if expression_attribute_names:
                kwargs['ExpressionAttributeNames'] = expression_attribute_names

            if expression_attribute_values:
                kwargs['ExpressionAttributeValues'] = expression_attribute_values

            response = self.table.delete_item(**kwargs)
            return response.get('Attributes')

        except ClientError as e:
            print(f"Error deleting item: {e}")
            raise

    def batch_write_items(self, items: List[Dict[str, Any]], operation: str = 'put') -> None:
        """
        バッチ書き込み処理

        Args:
            items: 書き込むアイテムのリスト
            operation: 'put' または 'delete'
        """
        try:
            with self.table.batch_writer() as batch:
                for item in items:
                    if operation == 'put':
                        batch.put_item(Item=item)
                    elif operation == 'delete':
                        batch.delete_item(Key={'PK': item['PK'], 'SK': item['SK']})

        except ClientError as e:
            print(f"Error in batch write: {e}")
            raise

    def batch_get_items(self, keys: List[Dict[str, str]]) -> List[Dict[str, Any]]:
        """
        バッチ読み込み処理

        Args:
            keys: 取得するキーのリスト [{'PK': '...', 'SK': '...'}, ...]

        Returns:
            取得したアイテムのリスト
        """
        try:
            response = self.dynamodb.batch_get_item(
                RequestItems={
                    self.table_name: {
                        'Keys': keys
                    }
                }
            )
            return response['Responses'].get(self.table_name, [])

        except ClientError as e:
            print(f"Error in batch get: {e}")
            raise

    def transact_write_items(self, transact_items: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        トランザクション書き込み

        Args:
            transact_items: トランザクションアイテムのリスト

        Returns:
            トランザクションのレスポンス
        """
        try:
            from boto3.dynamodb.types import TypeSerializer
            serializer = TypeSerializer()

            # トランザクションアイテムの形式を調整
            formatted_items = []
            for item in transact_items:
                if 'Put' in item:
                    # アイテムをDynamoDB形式にシリアライズ
                    serialized_item = {k: serializer.serialize(v) for k, v in item['Put'].items() if v is not None}
                    formatted_items.append({
                        'Put': {
                            'TableName': self.table_name,
                            'Item': serialized_item
                        }
                    })
                elif 'Update' in item:
                    # Update用の処理
                    update_item = {
                        'TableName': self.table_name,
                        'Key': {k: serializer.serialize(v) for k, v in item['Update']['Key'].items()}
                    }
                    if 'UpdateExpression' in item['Update']:
                        update_item['UpdateExpression'] = item['Update']['UpdateExpression']
                    if 'ExpressionAttributeValues' in item['Update']:
                        update_item['ExpressionAttributeValues'] = {
                            k: serializer.serialize(v)
                            for k, v in item['Update']['ExpressionAttributeValues'].items()
                        }
                    if 'ExpressionAttributeNames' in item['Update']:
                        update_item['ExpressionAttributeNames'] = item['Update']['ExpressionAttributeNames']
                    if 'ConditionExpression' in item['Update']:
                        update_item['ConditionExpression'] = item['Update']['ConditionExpression']

                    formatted_items.append({'Update': update_item})
                elif 'Delete' in item:
                    # Delete用の処理
                    serialized_key = {k: serializer.serialize(v) for k, v in item['Delete'].items()}
                    formatted_items.append({
                        'Delete': {
                            'TableName': self.table_name,
                            'Key': serialized_key
                        }
                    })

            client = boto3.client(
                'dynamodb',
                endpoint_url=self.endpoint_url,
                region_name=os.getenv('AWS_REGION', 'us-east-1'),
                aws_access_key_id=os.getenv('AWS_ACCESS_KEY_ID', 'dummy'),
                aws_secret_access_key=os.getenv('AWS_SECRET_ACCESS_KEY', 'dummy')
            )

            response = client.transact_write_items(
                TransactItems=formatted_items
            )
            return response

        except ClientError as e:
            print(f"Error in transaction: {e}")
            raise

    def scan(self,
            filter_expression: Any = None,
            limit: int = None) -> List[Dict[str, Any]]:
        """
        テーブル全体をスキャン

        Args:
            filter_expression: フィルター式
            limit: 取得するアイテムの最大数

        Returns:
            スキャン結果のアイテムリスト
        """
        try:
            kwargs = {}

            if filter_expression:
                kwargs['FilterExpression'] = filter_expression

            if limit:
                kwargs['Limit'] = limit

            # ページネーション対応
            items = []
            last_evaluated_key = None

            while True:
                if last_evaluated_key:
                    kwargs['ExclusiveStartKey'] = last_evaluated_key

                response = self.table.scan(**kwargs)
                items.extend(response['Items'])

                last_evaluated_key = response.get('LastEvaluatedKey')
                if not last_evaluated_key or (limit and len(items) >= limit):
                    break

            return items[:limit] if limit else items

        except ClientError as e:
            print(f"Error scanning table: {e}")
            raise