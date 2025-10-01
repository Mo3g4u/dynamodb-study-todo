#!/usr/bin/env python3
"""
サンプルデータ投入スクリプト
学習用のサンプルデータをDynamoDBテーブルに投入します
"""

import boto3
from datetime import datetime, timedelta
import random
import uuid
from decimal import Decimal

def create_dynamodb_resource():
    """DynamoDB Localに接続するリソースを作成"""
    return boto3.resource(
        'dynamodb',
        endpoint_url='http://localhost:8000',
        region_name='us-east-1',
        aws_access_key_id='dummy',
        aws_secret_access_key='dummy'
    )

def generate_sample_data():
    """サンプルデータを生成"""

    # 現在時刻
    now = datetime.now()

    # ユーザーデータ
    users = [
        {
            'user_id': 'user001',
            'name': '山田太郎',
            'email': 'yamada@example.com'
        },
        {
            'user_id': 'user002',
            'name': '鈴木花子',
            'email': 'suzuki@example.com'
        },
        {
            'user_id': 'user003',
            'name': '佐藤次郎',
            'email': 'sato@example.com'
        }
    ]

    # プロジェクトデータ
    projects = [
        {
            'project_id': 'proj001',
            'name': 'Webサイトリニューアル',
            'description': '企業サイトの全面リニューアルプロジェクト',
            'created_by': 'user001',
            'status': 'active'
        },
        {
            'project_id': 'proj002',
            'name': 'モバイルアプリ開発',
            'description': 'iOS/Android対応のモバイルアプリケーション開発',
            'created_by': 'user002',
            'status': 'active'
        },
        {
            'project_id': 'proj003',
            'name': 'データ分析基盤構築',
            'description': 'ビッグデータ分析のためのインフラ構築',
            'created_by': 'user003',
            'status': 'planning'
        }
    ]

    # タスクデータ
    tasks = [
        {
            'task_id': 'task001',
            'project_id': 'proj001',
            'title': 'デザインモックアップ作成',
            'description': 'トップページのデザインモックアップを作成',
            'assigned_to': 'user001',
            'status': 'in_progress',
            'priority': 'high',
            'due_date': (now + timedelta(days=7)).isoformat()
        },
        {
            'task_id': 'task002',
            'project_id': 'proj001',
            'title': 'レスポンシブ対応',
            'description': 'モバイル端末向けのレスポンシブデザイン実装',
            'assigned_to': 'user002',
            'status': 'todo',
            'priority': 'medium',
            'due_date': (now + timedelta(days=14)).isoformat()
        },
        {
            'task_id': 'task003',
            'project_id': 'proj002',
            'title': 'API設計',
            'description': 'RESTful APIのエンドポイント設計',
            'assigned_to': 'user002',
            'status': 'completed',
            'priority': 'high',
            'due_date': (now - timedelta(days=3)).isoformat()
        },
        {
            'task_id': 'task004',
            'project_id': 'proj002',
            'title': 'プッシュ通知実装',
            'description': 'FCMを使用したプッシュ通知機能の実装',
            'assigned_to': 'user003',
            'status': 'in_progress',
            'priority': 'medium',
            'due_date': (now + timedelta(days=10)).isoformat()
        },
        {
            'task_id': 'task005',
            'project_id': 'proj003',
            'title': 'インフラ設計書作成',
            'description': 'AWS上のインフラアーキテクチャ設計',
            'assigned_to': 'user003',
            'status': 'todo',
            'priority': 'high',
            'due_date': (now + timedelta(days=5)).isoformat()
        }
    ]

    # コメントデータ
    comments = [
        {
            'task_id': 'task001',
            'comment_id': f"{now.strftime('%Y-%m-%d')}#001",
            'author': 'user002',
            'text': 'デザインの方向性について確認したいです。'
        },
        {
            'task_id': 'task001',
            'comment_id': f"{(now - timedelta(days=1)).strftime('%Y-%m-%d')}#001",
            'author': 'user001',
            'text': 'ミーティングで詳細を議論しましょう。'
        },
        {
            'task_id': 'task003',
            'comment_id': f"{(now - timedelta(days=5)).strftime('%Y-%m-%d')}#001",
            'author': 'user001',
            'text': 'API仕様書のレビュー完了しました。LGTM！'
        }
    ]

    return users, projects, tasks, comments

def insert_sample_data(table, users, projects, tasks, comments):
    """サンプルデータをテーブルに投入"""

    items_inserted = 0
    now = datetime.now().isoformat()

    print("📝 サンプルデータを投入しています...")

    # バッチ書き込み用のリスト
    batch_items = []

    # ユーザーデータの投入
    for user in users:
        # ユーザープロフィール
        batch_items.append({
            'PK': f"USER#{user['user_id']}",
            'SK': 'PROFILE',
            'EntityType': 'User',
            'UserId': user['user_id'],
            'Name': user['name'],
            'Email': user['email'],
            'CreatedAt': now,
            'UpdatedAt': now
        })

    # プロジェクトデータの投入
    for project in projects:
        # プロジェクト情報
        batch_items.append({
            'PK': f"PROJECT#{project['project_id']}",
            'SK': 'INFO',
            'EntityType': 'Project',
            'ProjectId': project['project_id'],
            'Name': project['name'],
            'Description': project['description'],
            'CreatedBy': project['created_by'],
            'Status': project['status'],
            'CreatedAt': now,
            'UpdatedAt': now
        })

        # ユーザーとプロジェクトの関連
        batch_items.append({
            'PK': f"USER#{project['created_by']}",
            'SK': f"PROJECT#{project['project_id']}",
            'EntityType': 'UserProject',
            'ProjectId': project['project_id'],
            'ProjectName': project['name'],
            'Role': 'owner',
            'JoinedAt': now
        })

    # タスクデータの投入
    for task in tasks:
        # タスク詳細
        batch_items.append({
            'PK': f"TASK#{task['task_id']}",
            'SK': 'DETAIL',
            'EntityType': 'Task',
            'TaskId': task['task_id'],
            'ProjectId': task['project_id'],
            'Title': task['title'],
            'Description': task['description'],
            'AssignedTo': task['assigned_to'],
            'Status': task['status'],
            'Priority': task['priority'],
            'DueDate': task['due_date'],
            'CreatedAt': now,
            'UpdatedAt': now,
            'GSI1PK': f"STATUS#{task['status']}",
            'GSI1SK': now,
            'GSI2PK': f"USER#{task['assigned_to']}",
            'GSI2SK': task['due_date']
        })

        # プロジェクトとタスクの関連
        batch_items.append({
            'PK': f"PROJECT#{task['project_id']}",
            'SK': f"TASK#{task['task_id']}",
            'EntityType': 'ProjectTask',
            'TaskId': task['task_id'],
            'Title': task['title'],
            'Status': task['status'],
            'Priority': task['priority'],
            'AssignedTo': task['assigned_to'],
            'DueDate': task['due_date']
        })

    # コメントデータの投入
    for comment in comments:
        batch_items.append({
            'PK': f"TASK#{comment['task_id']}",
            'SK': f"COMMENT#{comment['comment_id']}",
            'EntityType': 'Comment',
            'CommentId': comment['comment_id'],
            'Author': comment['author'],
            'Text': comment['text'],
            'CreatedAt': now
        })

    # バッチ書き込み実行
    with table.batch_writer() as batch:
        for item in batch_items:
            batch.put_item(Item=item)
            items_inserted += 1

    print(f"✅ {items_inserted} 件のデータを投入しました！")

    return items_inserted

def display_statistics(table):
    """テーブルの統計情報を表示"""

    print("\n📊 データ統計:")

    # ユーザー数
    response = table.query(
        IndexName='StatusIndex',
        KeyConditionExpression='GSI1PK = :pk',
        ExpressionAttributeValues={
            ':pk': 'STATUS#todo'
        }
    )
    todo_count = response['Count']

    response = table.query(
        IndexName='StatusIndex',
        KeyConditionExpression='GSI1PK = :pk',
        ExpressionAttributeValues={
            ':pk': 'STATUS#in_progress'
        }
    )
    in_progress_count = response['Count']

    response = table.query(
        IndexName='StatusIndex',
        KeyConditionExpression='GSI1PK = :pk',
        ExpressionAttributeValues={
            ':pk': 'STATUS#completed'
        }
    )
    completed_count = response['Count']

    print(f"  タスクステータス別:")
    print(f"    - TODO: {todo_count} 件")
    print(f"    - 進行中: {in_progress_count} 件")
    print(f"    - 完了: {completed_count} 件")

    # テーブル全体の統計
    scan_response = table.scan(Select='COUNT')
    total_items = scan_response['Count']

    print(f"\n  総アイテム数: {total_items} 件")

def main():
    """メイン処理"""
    print("=" * 60)
    print("サンプルデータ投入スクリプト")
    print("=" * 60)
    print()

    # DynamoDBリソースを作成
    dynamodb = create_dynamodb_resource()

    # テーブルを取得
    try:
        table = dynamodb.Table('TaskManagement')
        # テーブルの存在確認
        table.load()
        print(f"✅ テーブル 'TaskManagement' に接続しました。")
    except Exception as e:
        print(f"❌ テーブル 'TaskManagement' が見つかりません。")
        print("   先に create_tables.py を実行してください。")
        return

    # サンプルデータを生成
    users, projects, tasks, comments = generate_sample_data()

    print(f"\n📋 投入予定のデータ:")
    print(f"  - ユーザー: {len(users)} 件")
    print(f"  - プロジェクト: {len(projects)} 件")
    print(f"  - タスク: {len(tasks)} 件")
    print(f"  - コメント: {len(comments)} 件")
    print()

    # データを投入
    items_count = insert_sample_data(table, users, projects, tasks, comments)

    # 統計情報を表示
    display_statistics(table)

    print("\n🎉 サンプルデータの投入が完了しました！")
    print("\n次のステップ:")
    print("  サンプルコードの実行: python src/examples/01_basic_operations.py")

if __name__ == "__main__":
    main()