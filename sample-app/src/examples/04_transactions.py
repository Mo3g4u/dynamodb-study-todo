#!/usr/bin/env python3
"""
04. トランザクション処理
DynamoDBのトランザクション機能を学習するサンプルコード
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from repository.dynamodb_client import DynamoDBClient
from services.task_service import TaskService
from datetime import datetime
from colorama import init, Fore, Style
import uuid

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

def demonstrate_transact_write():
    """TransactWriteItemsの基本"""
    print_section("1. TransactWriteItems - 基本的なトランザクション")

    db = DynamoDBClient()

    print_operation("複数アイテムの一括書き込み（All or Nothing）")

    # トランザクション用のアイテムを準備
    transaction_id = f"txn{uuid.uuid4().hex[:8]}"

    items = [
        {
            'Put': {
                'PK': f'TRANSACTION#{transaction_id}',
                'SK': 'METADATA',
                'TransactionId': transaction_id,
                'Status': 'pending',
                'CreatedAt': datetime.now().isoformat(),
                'TotalAmount': 1000
            }
        },
        {
            'Put': {
                'PK': f'TRANSACTION#{transaction_id}',
                'SK': 'ITEM#001',
                'ItemName': '商品A',
                'Price': 500,
                'Quantity': 1
            }
        },
        {
            'Put': {
                'PK': f'TRANSACTION#{transaction_id}',
                'SK': 'ITEM#002',
                'ItemName': '商品B',
                'Price': 500,
                'Quantity': 1
            }
        }
    ]

    try:
        response = db.transact_write_items(items)
        print_result("トランザクション成功")
        print(f"  ✅ 3つのアイテムがアトミックに書き込まれました")
        print(f"  Transaction ID: {transaction_id}")
    except Exception as e:
        print_result(f"{Fore.RED}トランザクション失敗")
        print(f"  ❌ すべての書き込みがロールバックされました")
        print(f"  エラー: {str(e)[:100]}")

def demonstrate_conditional_transaction():
    """条件付きトランザクション"""
    print_section("2. 条件付きトランザクション")

    db = DynamoDBClient()

    print_operation("在庫管理システムのシミュレーション")

    # 在庫アイテムを作成
    product_id = f"prod{uuid.uuid4().hex[:6]}"

    inventory_item = {
        'PK': f'PRODUCT#{product_id}',
        'SK': 'INVENTORY',
        'ProductName': '限定商品',
        'Stock': 5,
        'Version': 1
    }

    db.put_item(inventory_item)
    print(f"  初期在庫: {inventory_item['Stock']} 個")

    # 在庫を減らすトランザクション（条件: Stock > 0）
    print_operation("注文処理（在庫チェック付き）")

    order_id = f"order{uuid.uuid4().hex[:8]}"

    try:
        # トランザクション: 在庫を減らして注文を作成
        transaction_items = [
            {
                'Update': {
                    'Key': {
                        'PK': f'PRODUCT#{product_id}',
                        'SK': 'INVENTORY'
                    },
                    'UpdateExpression': 'SET Stock = Stock - :qty, Version = Version + :inc',
                    'ConditionExpression': 'Stock >= :qty',
                    'ExpressionAttributeValues': {
                        ':qty': 2,
                        ':inc': 1
                    }
                }
            },
            {
                'Put': {
                    'PK': f'ORDER#{order_id}',
                    'SK': 'DETAIL',
                    'OrderId': order_id,
                    'ProductId': product_id,
                    'Quantity': 2,
                    'Status': 'confirmed',
                    'CreatedAt': datetime.now().isoformat()
                }
            }
        ]

        response = db.transact_write_items(transaction_items)
        print_result("注文成功")
        print(f"  ✅ 在庫: 5 → 3")
        print(f"  ✅ 注文ID: {order_id}")

        # 在庫確認
        updated_inventory = db.get_item(f'PRODUCT#{product_id}', 'INVENTORY')
        print(f"  現在の在庫: {updated_inventory['Stock']} 個")

    except Exception as e:
        print_result(f"{Fore.RED}注文失敗（在庫不足）")
        print(f"  ❌ トランザクションがロールバックされました")

    # 在庫を超える注文を試みる
    print_operation("在庫を超える注文の試み")

    try:
        transaction_items = [
            {
                'Update': {
                    'Key': {
                        'PK': f'PRODUCT#{product_id}',
                        'SK': 'INVENTORY'
                    },
                    'UpdateExpression': 'SET Stock = Stock - :qty, Version = Version + :inc',
                    'ConditionExpression': 'Stock >= :qty',
                    'ExpressionAttributeValues': {
                        ':qty': 10,  # 在庫より多い
                        ':inc': 1
                    }
                }
            },
            {
                'Put': {
                    'PK': f'ORDER#failed',
                    'SK': 'DETAIL',
                    'OrderId': 'failed',
                    'ProductId': product_id,
                    'Quantity': 10,
                    'Status': 'confirmed',
                    'CreatedAt': datetime.now().isoformat()
                }
            }
        ]

        response = db.transact_write_items(transaction_items)
        print_result("注文成功（予期しない）")

    except Exception as e:
        print_result(f"{Fore.YELLOW}注文失敗（期待通り）")
        print(f"  ✅ 在庫不足のため注文を拒否")
        print(f"  ✅ 在庫は変更されていません")

def demonstrate_transfer_transaction():
    """転送トランザクション（銀行振込のシミュレーション）"""
    print_section("3. 転送トランザクション（ACID保証）")

    db = DynamoDBClient()

    print_operation("銀行口座間の送金シミュレーション")

    # 口座を作成
    account_a = f"acc{uuid.uuid4().hex[:6]}"
    account_b = f"acc{uuid.uuid4().hex[:6]}"

    db.put_item({
        'PK': f'ACCOUNT#{account_a}',
        'SK': 'BALANCE',
        'AccountId': account_a,
        'AccountName': '田中太郎',
        'Balance': 10000,
        'Currency': 'JPY'
    })

    db.put_item({
        'PK': f'ACCOUNT#{account_b}',
        'SK': 'BALANCE',
        'AccountId': account_b,
        'AccountName': '鈴木花子',
        'Balance': 5000,
        'Currency': 'JPY'
    })

    print(f"  口座A（{account_a}）: ¥10,000")
    print(f"  口座B（{account_b}）: ¥5,000")

    # 送金トランザクション
    print_operation("¥3,000を口座A → 口座Bへ送金")

    transfer_id = f"transfer{uuid.uuid4().hex[:8]}"
    transfer_amount = 3000

    try:
        transaction_items = [
            # 口座Aから引き落とし
            {
                'Update': {
                    'Key': {
                        'PK': f'ACCOUNT#{account_a}',
                        'SK': 'BALANCE'
                    },
                    'UpdateExpression': 'SET Balance = Balance - :amount',
                    'ConditionExpression': 'Balance >= :amount',
                    'ExpressionAttributeValues': {
                        ':amount': transfer_amount
                    }
                }
            },
            # 口座Bに入金
            {
                'Update': {
                    'Key': {
                        'PK': f'ACCOUNT#{account_b}',
                        'SK': 'BALANCE'
                    },
                    'UpdateExpression': 'SET Balance = Balance + :amount',
                    'ExpressionAttributeValues': {
                        ':amount': transfer_amount
                    }
                }
            },
            # 送金履歴を記録
            {
                'Put': {
                    'PK': f'TRANSFER#{transfer_id}',
                    'SK': 'RECORD',
                    'TransferId': transfer_id,
                    'FromAccount': account_a,
                    'ToAccount': account_b,
                    'Amount': transfer_amount,
                    'Status': 'completed',
                    'Timestamp': datetime.now().isoformat()
                }
            }
        ]

        response = db.transact_write_items(transaction_items)
        print_result("送金成功")

        # 残高確認
        balance_a = db.get_item(f'ACCOUNT#{account_a}', 'BALANCE')
        balance_b = db.get_item(f'ACCOUNT#{account_b}', 'BALANCE')

        print(f"  ✅ 口座A: ¥10,000 → ¥{balance_a['Balance']:,}")
        print(f"  ✅ 口座B: ¥5,000 → ¥{balance_b['Balance']:,}")
        print(f"  ✅ 送金ID: {transfer_id}")

    except Exception as e:
        print_result(f"{Fore.RED}送金失敗")
        print(f"  ❌ トランザクションがロールバック")
        print(f"  エラー: {str(e)[:100]}")

def demonstrate_optimistic_locking():
    """楽観的ロック（バージョン管理）"""
    print_section("4. 楽観的ロック（Optimistic Locking）")

    db = DynamoDBClient()

    print_operation("バージョン番号を使った同時更新の制御")

    # ドキュメントを作成
    doc_id = f"doc{uuid.uuid4().hex[:6]}"

    db.put_item({
        'PK': f'DOCUMENT#{doc_id}',
        'SK': 'CONTENT',
        'DocumentId': doc_id,
        'Title': '共有ドキュメント',
        'Content': '初期コンテンツ',
        'Version': 1,
        'LastModifiedBy': 'user001',
        'LastModifiedAt': datetime.now().isoformat()
    })

    print(f"  ドキュメントID: {doc_id}")
    print(f"  初期バージョン: 1")

    # ユーザー1が更新を試みる
    print_operation("ユーザー1が更新（バージョン1を想定）")

    try:
        items = [
            {
                'Update': {
                    'Key': {
                        'PK': f'DOCUMENT#{doc_id}',
                        'SK': 'CONTENT'
                    },
                    'UpdateExpression': 'SET Content = :content, Version = :new_ver, LastModifiedBy = :user',
                    'ConditionExpression': 'Version = :current_ver',
                    'ExpressionAttributeValues': {
                        ':content': 'ユーザー1が更新した内容',
                        ':current_ver': 1,
                        ':new_ver': 2,
                        ':user': 'user001'
                    }
                }
            }
        ]

        response = db.transact_write_items(items)
        print_result("更新成功")
        print(f"  ✅ バージョン: 1 → 2")

    except Exception as e:
        print_result(f"{Fore.RED}更新失敗")

    # ユーザー2が古いバージョンで更新を試みる
    print_operation("ユーザー2が更新（古いバージョン1を想定）")

    try:
        items = [
            {
                'Update': {
                    'Key': {
                        'PK': f'DOCUMENT#{doc_id}',
                        'SK': 'CONTENT'
                    },
                    'UpdateExpression': 'SET Content = :content, Version = :new_ver, LastModifiedBy = :user',
                    'ConditionExpression': 'Version = :current_ver',
                    'ExpressionAttributeValues': {
                        ':content': 'ユーザー2が更新した内容',
                        ':current_ver': 1,  # 古いバージョン
                        ':new_ver': 2,
                        ':user': 'user002'
                    }
                }
            }
        ]

        response = db.transact_write_items(items)
        print_result("更新成功（予期しない）")

    except Exception as e:
        print_result(f"{Fore.YELLOW}更新失敗（期待通り）")
        print(f"  ✅ バージョン不一致を検出")
        print(f"  ✅ 同時更新による競合を防止")
        print(f"  💡 ユーザー2は最新版を取得してから再試行が必要")

def demonstrate_multi_table_transaction():
    """複数エンティティにまたがるトランザクション"""
    print_section("5. 複数エンティティのトランザクション")

    db = DynamoDBClient()
    service = TaskService(db)

    print_operation("プロジェクト削除時の整合性保証")

    # プロジェクトとタスクを作成
    project = service.create_project(
        name='削除予定プロジェクト',
        description='トランザクションテスト用',
        created_by='user001'
    )

    task = service.create_task(
        project_id=project.project_id,
        title='テストタスク',
        description='このタスクも削除されます',
        assigned_to='user001',
        priority='medium'
    )

    print(f"  プロジェクトID: {project.project_id}")
    print(f"  タスクID: {task.task_id}")

    # プロジェクトとタスクを同時に削除
    print_operation("プロジェクトと関連タスクを一括削除")

    try:
        transaction_items = [
            # プロジェクト情報を削除
            {
                'Delete': {
                    'PK': f'PROJECT#{project.project_id}',
                    'SK': 'INFO'
                }
            },
            # プロジェクト-タスク関連を削除
            {
                'Delete': {
                    'PK': f'PROJECT#{project.project_id}',
                    'SK': f'TASK#{task.task_id}'
                }
            },
            # タスク詳細を削除
            {
                'Delete': {
                    'PK': f'TASK#{task.task_id}',
                    'SK': 'DETAIL'
                }
            },
            # ユーザー-プロジェクト関連を削除
            {
                'Delete': {
                    'PK': 'USER#user001',
                    'SK': f'PROJECT#{project.project_id}'
                }
            }
        ]

        response = db.transact_write_items(transaction_items)
        print_result("一括削除成功")
        print(f"  ✅ 4つの関連アイテムをアトミックに削除")
        print(f"  ✅ データの整合性を保証")

    except Exception as e:
        print_result(f"{Fore.RED}削除失敗")
        print(f"  ❌ すべての削除がロールバック")
        print(f"  エラー: {str(e)[:100]}")

def demonstrate_transaction_limits():
    """トランザクションの制限事項"""
    print_section("6. トランザクションの制限事項と注意点")

    print(f"\n{Fore.YELLOW}📋 DynamoDBトランザクションの制限:{Style.RESET_ALL}")
    print(f"  1. 最大アイテム数: 100アイテム/トランザクション")
    print(f"  2. 最大データサイズ: 4MB/トランザクション")
    print(f"  3. 同一アイテムへの複数操作: 同じPK+SKは1回のみ")
    print(f"  4. クロスリージョン: 同一リージョンのみ")
    print(f"  5. クロスアカウント: 不可")

    print(f"\n{Fore.YELLOW}💰 コストに関する注意:{Style.RESET_ALL}")
    print(f"  - 通常の書き込みの2倍のWCUを消費")
    print(f"  - 25アイテムのトランザクション = 50 WCU")
    print(f"  - 失敗した場合もWCUは消費される")

    print(f"\n{Fore.YELLOW}⚡ パフォーマンスの考慮:{Style.RESET_ALL}")
    print(f"  - トランザクション処理は通常の操作より遅い")
    print(f"  - 必要な場合のみ使用する")
    print(f"  - 単一アイテムの更新は通常のUpdateItemを使用")

    print(f"\n{Fore.YELLOW}🎯 ベストプラクティス:{Style.RESET_ALL}")
    print(f"  1. トランザクションサイズは最小限に")
    print(f"  2. バージョン管理で楽観的ロックを実装")
    print(f"  3. エラーハンドリングとリトライ戦略を実装")
    print(f"  4. べき等性を考慮した設計")

def main():
    """メイン処理"""
    print(f"{Fore.MAGENTA}{'=' * 60}")
    print(f"{Fore.MAGENTA}DynamoDB トランザクション処理の学習")
    print(f"{Fore.MAGENTA}{'=' * 60}{Style.RESET_ALL}")

    try:
        demonstrate_transact_write()
        demonstrate_conditional_transaction()
        demonstrate_transfer_transaction()
        demonstrate_optimistic_locking()
        demonstrate_multi_table_transaction()
        demonstrate_transaction_limits()

        print(f"\n{Fore.GREEN}{'=' * 60}")
        print(f"{Fore.GREEN}✅ トランザクション処理の学習完了！")
        print(f"{Fore.GREEN}{'=' * 60}{Style.RESET_ALL}")

        print(f"\n{Fore.CYAN}学習のポイント:")
        print(f"  1. ACID保証: All or Nothing の実行")
        print(f"  2. 条件付きトランザクション: 在庫管理など")
        print(f"  3. 楽観的ロック: バージョン管理で競合防止")
        print(f"  4. 複数エンティティ: データ整合性の保証")
        print(f"  5. 制限事項: 100アイテム、4MBまで")

        print(f"\n{Fore.YELLOW}次のステップ:")
        print(f"  python src/examples/05_batch_operations.py")

    except Exception as e:
        print(f"\n{Fore.RED}エラーが発生しました: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()