#!/usr/bin/env python3
"""
DynamoDB テーブル作成スクリプト
タスク管理システム用のテーブルとインデックスを作成します
"""

import boto3
from botocore.exceptions import ClientError
import sys
import time

def create_dynamodb_client():
    """DynamoDB Localに接続するクライアントを作成"""
    return boto3.client(
        'dynamodb',
        endpoint_url='http://localhost:8000',
        region_name='us-east-1',
        aws_access_key_id='dummy',
        aws_secret_access_key='dummy'
    )

def create_task_management_table(dynamodb_client):
    """タスク管理テーブルを作成"""

    table_name = 'TaskManagement'

    try:
        response = dynamodb_client.create_table(
            TableName=table_name,
            KeySchema=[
                {
                    'AttributeName': 'PK',
                    'KeyType': 'HASH'  # Partition Key
                },
                {
                    'AttributeName': 'SK',
                    'KeyType': 'RANGE'  # Sort Key
                }
            ],
            AttributeDefinitions=[
                {
                    'AttributeName': 'PK',
                    'AttributeType': 'S'
                },
                {
                    'AttributeName': 'SK',
                    'AttributeType': 'S'
                },
                {
                    'AttributeName': 'GSI1PK',
                    'AttributeType': 'S'
                },
                {
                    'AttributeName': 'GSI1SK',
                    'AttributeType': 'S'
                },
                {
                    'AttributeName': 'GSI2PK',
                    'AttributeType': 'S'
                },
                {
                    'AttributeName': 'GSI2SK',
                    'AttributeType': 'S'
                }
            ],
            GlobalSecondaryIndexes=[
                {
                    'IndexName': 'StatusIndex',
                    'KeySchema': [
                        {
                            'AttributeName': 'GSI1PK',
                            'KeyType': 'HASH'
                        },
                        {
                            'AttributeName': 'GSI1SK',
                            'KeyType': 'RANGE'
                        }
                    ],
                    'Projection': {
                        'ProjectionType': 'ALL'
                    },
                    'ProvisionedThroughput': {
                        'ReadCapacityUnits': 5,
                        'WriteCapacityUnits': 5
                    }
                },
                {
                    'IndexName': 'UserTaskIndex',
                    'KeySchema': [
                        {
                            'AttributeName': 'GSI2PK',
                            'KeyType': 'HASH'
                        },
                        {
                            'AttributeName': 'GSI2SK',
                            'KeyType': 'RANGE'
                        }
                    ],
                    'Projection': {
                        'ProjectionType': 'ALL'
                    },
                    'ProvisionedThroughput': {
                        'ReadCapacityUnits': 5,
                        'WriteCapacityUnits': 5
                    }
                }
            ],
            ProvisionedThroughput={
                'ReadCapacityUnits': 10,
                'WriteCapacityUnits': 10
            },
            Tags=[
                {
                    'Key': 'Environment',
                    'Value': 'Development'
                },
                {
                    'Key': 'Application',
                    'Value': 'TaskManagement'
                }
            ]
        )

        print(f"✅ テーブル '{table_name}' を作成しています...")

        # テーブルがアクティブになるまで待機
        waiter = dynamodb_client.get_waiter('table_exists')
        waiter.wait(
            TableName=table_name,
            WaiterConfig={
                'Delay': 1,
                'MaxAttempts': 30
            }
        )

        print(f"✅ テーブル '{table_name}' が正常に作成されました！")

        # テーブルの詳細情報を表示
        describe_response = dynamodb_client.describe_table(TableName=table_name)
        table_info = describe_response['Table']

        print("\n📊 テーブル情報:")
        print(f"  - テーブル名: {table_info['TableName']}")
        print(f"  - テーブルARN: {table_info['TableArn']}")
        print(f"  - アイテム数: {table_info['ItemCount']}")
        print(f"  - テーブルサイズ: {table_info['TableSizeBytes']} bytes")
        print(f"  - ステータス: {table_info['TableStatus']}")

        print("\n🔑 キースキーマ:")
        for key in table_info['KeySchema']:
            key_type = "Partition Key" if key['KeyType'] == 'HASH' else "Sort Key"
            print(f"  - {key['AttributeName']}: {key_type}")

        print("\n📇 グローバルセカンダリインデックス:")
        for gsi in table_info.get('GlobalSecondaryIndexes', []):
            print(f"  - {gsi['IndexName']}")
            print(f"    • Partition Key: {gsi['KeySchema'][0]['AttributeName']}")
            print(f"    • Sort Key: {gsi['KeySchema'][1]['AttributeName']}")
            print(f"    • Status: {gsi['IndexStatus']}")

        return True

    except ClientError as e:
        if e.response['Error']['Code'] == 'ResourceInUseException':
            print(f"⚠️  テーブル '{table_name}' は既に存在します。")

            # 既存のテーブルを削除するか確認
            response = input("既存のテーブルを削除して再作成しますか？ (y/n): ")

            if response.lower() == 'y':
                print(f"🗑️  既存のテーブル '{table_name}' を削除しています...")

                try:
                    dynamodb_client.delete_table(TableName=table_name)

                    # テーブルが削除されるまで待機
                    waiter = dynamodb_client.get_waiter('table_not_exists')
                    waiter.wait(
                        TableName=table_name,
                        WaiterConfig={
                            'Delay': 1,
                            'MaxAttempts': 30
                        }
                    )

                    print(f"✅ テーブル '{table_name}' が削除されました。")

                    # テーブルを再作成
                    return create_task_management_table(dynamodb_client)

                except ClientError as delete_error:
                    print(f"❌ テーブルの削除中にエラーが発生しました: {delete_error}")
                    return False
            else:
                print("テーブル作成をスキップします。")
                return True
        else:
            print(f"❌ テーブル作成中にエラーが発生しました: {e}")
            return False

    except Exception as e:
        print(f"❌ 予期しないエラーが発生しました: {e}")
        return False

def verify_connection(dynamodb_client):
    """DynamoDB Localへの接続を確認"""
    try:
        dynamodb_client.list_tables()
        print("✅ DynamoDB Localへの接続に成功しました！")
        return True
    except Exception as e:
        print(f"❌ DynamoDB Localへの接続に失敗しました: {e}")
        print("\n📝 以下を確認してください:")
        print("  1. Docker Composeが起動しているか")
        print("     実行コマンド: docker-compose up -d")
        print("  2. DynamoDB Localがポート8000で動作しているか")
        print("     確認コマンド: curl http://localhost:8000")
        return False

def main():
    """メイン処理"""
    print("=" * 60)
    print("DynamoDB テーブル作成スクリプト")
    print("=" * 60)
    print()

    # DynamoDBクライアントを作成
    dynamodb_client = create_dynamodb_client()

    # 接続確認
    if not verify_connection(dynamodb_client):
        sys.exit(1)

    print()

    # テーブル作成
    if create_task_management_table(dynamodb_client):
        print("\n🎉 セットアップが完了しました！")
        print("\n次のステップ:")
        print("  1. サンプルデータの投入: python setup/seed_data.py")
        print("  2. サンプルコードの実行: python src/examples/01_basic_operations.py")
    else:
        print("\n❌ セットアップに失敗しました。")
        sys.exit(1)

if __name__ == "__main__":
    main()