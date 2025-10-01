#!/usr/bin/env python3
"""
01. 基本的なCRUD操作
DynamoDBの基本操作を学習するサンプルコード
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from repository.dynamodb_client import DynamoDBClient
from services.task_service import TaskService
from models.user import User
from models.project import Project
from models.task import Task
from datetime import datetime, timedelta
import json
from colorama import init, Fore, Back, Style

# カラー出力の初期化
init(autoreset=True)

def print_section(title: str):
    """セクションタイトルを表示"""
    print(f"\n{Fore.CYAN}{'=' * 60}")
    print(f"{Fore.CYAN}{title}")
    print(f"{Fore.CYAN}{'=' * 60}{Style.RESET_ALL}")

def print_operation(operation: str):
    """操作名を表示"""
    print(f"\n{Fore.GREEN}▶ {operation}{Style.RESET_ALL}")

def print_result(result: str):
    """結果を表示"""
    print(f"{Fore.YELLOW}  結果: {result}{Style.RESET_ALL}")

def print_item(item: dict):
    """アイテムを整形して表示"""
    print(f"{Fore.WHITE}  {json.dumps(item, indent=2, default=str, ensure_ascii=False)}{Style.RESET_ALL}")

def demonstrate_put_item():
    """PutItem操作のデモンストレーション"""
    print_section("1. PutItem - アイテムの作成")

    db = DynamoDBClient()

    # 1. 基本的なPutItem
    print_operation("基本的なPutItem")

    user_item = {
        'PK': 'USER#demo001',
        'SK': 'PROFILE',
        'EntityType': 'User',
        'Name': 'デモユーザー',
        'Email': 'demo@example.com',
        'CreatedAt': datetime.now().isoformat()
    }

    response = db.put_item(user_item)
    print_result("ユーザーを作成しました")
    print_item(user_item)

    # 2. 条件付きPutItem（既存チェック）
    print_operation("条件付きPutItem（重複防止）")

    try:
        # 同じキーで再度作成を試みる
        response = db.put_item(
            user_item,
            condition_expression='attribute_not_exists(PK)'
        )
        print_result("作成成功")
    except Exception as e:
        print_result(f"{Fore.RED}既に存在するため作成失敗（期待通り）")
        print(f"  エラー: {str(e)[:100]}")

    # 3. 複雑なアイテムの作成
    print_operation("複雑な構造のアイテム作成")

    complex_item = {
        'PK': 'PROJECT#demo001',
        'SK': 'METADATA',
        'EntityType': 'ProjectMetadata',
        'Settings': {
            'NotificationEnabled': True,
            'MaxTasksPerUser': 10,
            'AllowedPriorities': ['low', 'medium', 'high']
        },
        'Statistics': {
            'TotalTasks': 0,
            'CompletedTasks': 0,
            'ActiveUsers': []
        },
        'Tags': ['demo', 'learning', 'dynamodb']
    }

    response = db.put_item(complex_item)
    print_result("複雑な構造のアイテムを作成")
    print_item(complex_item)

def demonstrate_get_item():
    """GetItem操作のデモンストレーション"""
    print_section("2. GetItem - アイテムの取得")

    db = DynamoDBClient()

    # 1. 基本的なGetItem
    print_operation("基本的なGetItem")

    item = db.get_item('USER#demo001', 'PROFILE')

    if item:
        print_result("アイテムを取得しました")
        print_item(item)
    else:
        print_result("アイテムが見つかりません")

    # 2. 存在しないアイテムの取得
    print_operation("存在しないアイテムの取得")

    item = db.get_item('USER#notexist', 'PROFILE')

    if item:
        print_result("アイテムを取得")
    else:
        print_result("アイテムが存在しません（期待通り）")

def demonstrate_update_item():
    """UpdateItem操作のデモンストレーション"""
    print_section("3. UpdateItem - アイテムの更新")

    db = DynamoDBClient()
    service = TaskService(db)

    # まずタスクを作成
    task = service.create_task(
        project_id='demo001',
        title='更新テスト用タスク',
        description='このタスクは更新操作のテスト用です',
        assigned_to='demo001',
        priority='low'
    )

    # 1. 単一属性の更新
    print_operation("単一属性の更新（ステータス変更）")

    updated_item = db.update_item(
        pk=f'TASK#{task.task_id}',
        sk='DETAIL',
        update_expression='SET #status = :new_status, UpdatedAt = :updated_at',
        expression_attribute_values={
            ':new_status': 'in_progress',
            ':updated_at': datetime.now().isoformat()
        },
        expression_attribute_names={
            '#status': 'Status'  # Statusは予約語なので置換
        }
    )

    print_result("ステータスを 'in_progress' に更新")
    print(f"  更新前: todo → 更新後: {updated_item['Status']}")

    # 2. 複数属性の同時更新
    print_operation("複数属性の同時更新")

    updated_item = db.update_item(
        pk=f'TASK#{task.task_id}',
        sk='DETAIL',
        update_expression='SET Priority = :priority, DueDate = :due_date',
        expression_attribute_values={
            ':priority': 'high',
            ':due_date': (datetime.now() + timedelta(days=3)).isoformat()
        }
    )

    print_result("優先度と期限を更新")
    print(f"  Priority: {updated_item['Priority']}")
    print(f"  DueDate: {updated_item['DueDate']}")

    # 3. アトミックカウンター
    print_operation("アトミックカウンター（数値の増減）")

    # カウンター用のアイテムを作成
    counter_item = {
        'PK': 'COUNTER#tasks',
        'SK': 'STATS',
        'TotalCount': 0,
        'CompletedCount': 0
    }
    db.put_item(counter_item)

    # カウンターを増加
    updated_item = db.update_item(
        pk='COUNTER#tasks',
        sk='STATS',
        update_expression='ADD TotalCount :incr',
        expression_attribute_values={
            ':incr': 5
        }
    )

    print_result("カウンターを5増加")
    print(f"  TotalCount: 0 → {updated_item['TotalCount']}")

    # 4. 条件付き更新
    print_operation("条件付き更新（楽観的ロック）")

    # バージョン番号を追加
    db.update_item(
        pk=f'TASK#{task.task_id}',
        sk='DETAIL',
        update_expression='SET Version = :version',
        expression_attribute_values={
            ':version': 1
        }
    )

    try:
        # 正しいバージョンでの更新
        updated_item = db.update_item(
            pk=f'TASK#{task.task_id}',
            sk='DETAIL',
            update_expression='SET Title = :title, Version = :new_version',
            expression_attribute_values={
                ':title': '更新されたタイトル',
                ':old_version': 1,
                ':new_version': 2
            },
            condition_expression='Version = :old_version'
        )
        print_result("条件付き更新成功（Version: 1 → 2）")
    except Exception as e:
        print_result(f"{Fore.RED}条件付き更新失敗")

def demonstrate_delete_item():
    """DeleteItem操作のデモンストレーション"""
    print_section("4. DeleteItem - アイテムの削除")

    db = DynamoDBClient()

    # 削除用のアイテムを作成
    temp_item = {
        'PK': 'TEMP#001',
        'SK': 'DATA',
        'Value': 'このアイテムは削除されます'
    }
    db.put_item(temp_item)

    # 1. 基本的な削除
    print_operation("基本的な削除")

    deleted_item = db.delete_item('TEMP#001', 'DATA')

    if deleted_item:
        print_result("アイテムを削除しました")
        print_item(deleted_item)

    # 2. 条件付き削除
    print_operation("条件付き削除")

    # 削除用のアイテムを作成
    temp_item2 = {
        'PK': 'TEMP#002',
        'SK': 'DATA',
        'Status': 'pending',
        'Value': '条件付き削除テスト'
    }
    db.put_item(temp_item2)

    try:
        # Statusが'pending'の場合のみ削除
        deleted_item = db.delete_item(
            pk='TEMP#002',
            sk='DATA',
            condition_expression='#status = :status',
            expression_attribute_names={
                '#status': 'Status'
            },
            expression_attribute_values={
                ':status': 'pending'
            }
        )
        print_result("条件を満たしたため削除成功")
    except Exception as e:
        print_result(f"{Fore.RED}条件を満たさないため削除失敗")

def demonstrate_conditional_writes():
    """条件付き書き込みのデモンストレーション"""
    print_section("5. 条件付き書き込み（Conditional Writes）")

    db = DynamoDBClient()

    # 1. Compare and Swap パターン
    print_operation("Compare and Swap（CAS）パターン")

    # 初期アイテム
    config_item = {
        'PK': 'CONFIG#app',
        'SK': 'SETTINGS',
        'MaxConnections': 100,
        'Version': 1
    }
    db.put_item(config_item)

    # バージョンチェック付き更新
    try:
        updated = db.update_item(
            pk='CONFIG#app',
            sk='SETTINGS',
            update_expression='SET MaxConnections = :new_val, Version = :new_ver',
            expression_attribute_values={
                ':new_val': 200,
                ':new_ver': 2,
                ':curr_ver': 1
            },
            condition_expression='Version = :curr_ver'
        )
        print_result("CAS更新成功: MaxConnections 100 → 200")
    except Exception as e:
        print_result("CAS更新失敗: バージョン不一致")

    # 2. 存在チェック付き作成
    print_operation("存在しない場合のみ作成")

    unique_item = {
        'PK': 'UNIQUE#key123',
        'SK': 'DATA',
        'Value': 'ユニークな値'
    }

    try:
        db.put_item(
            unique_item,
            condition_expression='attribute_not_exists(PK)'
        )
        print_result("新規作成成功")

        # 再度同じキーで作成を試みる
        db.put_item(
            unique_item,
            condition_expression='attribute_not_exists(PK)'
        )
    except Exception as e:
        print_result(f"{Fore.RED}既に存在するため作成失敗（期待通り）")

def demonstrate_atomic_operations():
    """アトミック操作のデモンストレーション"""
    print_section("6. アトミック操作")

    db = DynamoDBClient()

    # 1. アトミックカウンターの活用
    print_operation("アトミックカウンター（同時実行安全）")

    # ページビューカウンター
    page_stats = {
        'PK': 'PAGE#home',
        'SK': 'STATS',
        'ViewCount': 0,
        'UniqueVisitors': 0
    }
    db.put_item(page_stats)

    # 複数回カウントアップ（同時実行を想定）
    for i in range(5):
        updated = db.update_item(
            pk='PAGE#home',
            sk='STATS',
            update_expression='ADD ViewCount :incr',
            expression_attribute_values={
                ':incr': 1
            }
        )

    print_result(f"ViewCount: 0 → {updated['ViewCount']} (5回のアトミック増加)")

    # 2. SET ADD/DELETE操作
    print_operation("SET型へのアトミック追加/削除")

    # タグ管理
    db.put_item({
        'PK': 'ARTICLE#001',
        'SK': 'METADATA',
        'Tags': {'python', 'dynamodb'}  # SET型
    })

    # タグを追加
    updated = db.update_item(
        pk='ARTICLE#001',
        sk='METADATA',
        update_expression='ADD Tags :new_tags',
        expression_attribute_values={
            ':new_tags': {'aws', 'nosql'}
        }
    )

    print_result(f"タグを追加: {updated['Tags']}")

def main():
    """メイン処理"""
    print(f"{Fore.MAGENTA}{'=' * 60}")
    print(f"{Fore.MAGENTA}DynamoDB 基本的なCRUD操作の学習")
    print(f"{Fore.MAGENTA}{'=' * 60}{Style.RESET_ALL}")

    try:
        # 各操作のデモンストレーション
        demonstrate_put_item()
        demonstrate_get_item()
        demonstrate_update_item()
        demonstrate_delete_item()
        demonstrate_conditional_writes()
        demonstrate_atomic_operations()

        print(f"\n{Fore.GREEN}{'=' * 60}")
        print(f"{Fore.GREEN}✅ すべての基本操作が完了しました！")
        print(f"{Fore.GREEN}{'=' * 60}{Style.RESET_ALL}")

        print(f"\n{Fore.CYAN}学習のポイント:")
        print(f"  1. PutItem: アイテムの作成・上書き")
        print(f"  2. GetItem: プライマリキーでの高速取得")
        print(f"  3. UpdateItem: 部分更新とアトミック操作")
        print(f"  4. DeleteItem: アイテムの削除")
        print(f"  5. 条件付き書き込み: 楽観的ロックと一意性保証")
        print(f"  6. アトミック操作: 同時実行安全な更新")

        print(f"\n{Fore.YELLOW}次のステップ:")
        print(f"  python src/examples/02_query_patterns.py")

    except Exception as e:
        print(f"\n{Fore.RED}エラーが発生しました: {e}")
        print(f"DynamoDB Localが起動していることを確認してください")
        print(f"  docker-compose up -d")

if __name__ == "__main__":
    main()