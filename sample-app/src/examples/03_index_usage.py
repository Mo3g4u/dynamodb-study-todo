#!/usr/bin/env python3
"""
03. インデックスの活用
GSI/LSIの効果的な使い方を学習するサンプルコード
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from repository.dynamodb_client import DynamoDBClient
from boto3.dynamodb.conditions import Key, Attr
from datetime import datetime, timedelta
from colorama import init, Fore, Style
import time

# カラー出力の初期化
init(autoreset=True)

def print_section(title: str):
    """セクションタイトルを表示"""
    print(f"\n{Fore.CYAN}{'=' * 60}")
    print(f"{Fore.CYAN}{title}")
    print(f"{Fore.CYAN}{'=' * 60}{Style.RESET_ALL}")

def demonstrate_gsi_basics():
    """GSIの基本的な使い方"""
    print_section("1. GSI（Global Secondary Index）の基本")

    db = DynamoDBClient()

    print(f"\n{Fore.GREEN}▶ GSI1: StatusIndex の活用{Style.RESET_ALL}")
    print("  用途: ステータス別にタスクを効率的に検索")
    print("  GSI1PK: STATUS#<status>")
    print("  GSI1SK: <created_at>")

    # StatusIndexでのクエリ
    items = db.query(
        index_name='StatusIndex',
        pk='STATUS#todo',
        limit=5
    )

    print(f"\n  TODOステータスのタスク: {len(items)}件")
    for item in items[:3]:
        print(f"    - {item.get('Title', 'N/A')} (作成: {item.get('CreatedAt', 'N/A')[:10]})")

    print(f"\n{Fore.GREEN}▶ GSI2: UserTaskIndex の活用{Style.RESET_ALL}")
    print("  用途: ユーザー別にタスクを期限順で取得")
    print("  GSI2PK: USER#<user_id>")
    print("  GSI2SK: <due_date>")

    # UserTaskIndexでのクエリ
    items = db.query(
        index_name='UserTaskIndex',
        pk='USER#user002',
        limit=5
    )

    print(f"\n  user002のタスク: {len(items)}件")
    for item in items[:3]:
        print(f"    - {item.get('Title', 'N/A')} (期限: {item.get('DueDate', 'N/A')[:10]})")

def demonstrate_sparse_index():
    """スパースインデックスの活用"""
    print_section("2. スパースインデックスパターン")

    db = DynamoDBClient()

    print(f"\n{Fore.GREEN}▶ スパースインデックスの概念{Style.RESET_ALL}")
    print("  特定の属性を持つアイテムのみがインデックスに含まれる")
    print("  例: 緊急タスクのみを効率的に検索")

    # 緊急タスク用のアイテムを作成（GSI属性を含む）
    urgent_task = {
        'PK': 'TASK#urgent001',
        'SK': 'DETAIL',
        'Title': '緊急対応が必要なタスク',
        'Priority': 'urgent',
        'Status': 'todo',
        'GSI1PK': 'URGENT#2024',  # 緊急タスクのみこの属性を持つ
        'GSI1SK': datetime.now().isoformat(),
        'CreatedAt': datetime.now().isoformat()
    }

    db.put_item(urgent_task)

    # 通常タスク（GSI属性なし）
    normal_task = {
        'PK': 'TASK#normal001',
        'SK': 'DETAIL',
        'Title': '通常のタスク',
        'Priority': 'medium',
        'Status': 'todo',
        'CreatedAt': datetime.now().isoformat()
        # GSI1PK, GSI1SK を含まない → インデックスに含まれない
    }

    db.put_item(normal_task)

    print(f"\n  ✨ スパースインデックスの利点:")
    print(f"     - インデックスのストレージコスト削減")
    print(f"     - 特定条件のアイテムの高速検索")
    print(f"     - インデックスサイズの最小化")

def demonstrate_index_overloading():
    """インデックスオーバーローディング"""
    print_section("3. インデックスオーバーローディング")

    db = DynamoDBClient()

    print(f"\n{Fore.GREEN}▶ 単一GSIで複数のアクセスパターンを実現{Style.RESET_ALL}")
    print("  GSI1を異なる目的で再利用")

    # パターン1: ステータス別タスク
    item1 = {
        'PK': 'TASK#task100',
        'SK': 'DETAIL',
        'GSI1PK': 'STATUS#in_progress',
        'GSI1SK': '2024-01-15',
        'Title': '進行中のタスク',
        'EntityType': 'Task'
    }

    # パターン2: プロジェクト別統計
    item2 = {
        'PK': 'PROJECT#proj100',
        'SK': 'STATS#2024-01',
        'GSI1PK': 'MONTHLY#2024-01',
        'GSI1SK': 'PROJECT#proj100',
        'TotalTasks': 25,
        'EntityType': 'Statistics'
    }

    # パターン3: ユーザーアクティビティ
    item3 = {
        'PK': 'USER#user100',
        'SK': 'ACTIVITY#2024-01-15',
        'GSI1PK': 'DAILY#2024-01-15',
        'GSI1SK': 'USER#user100',
        'ActionsCount': 10,
        'EntityType': 'UserActivity'
    }

    db.put_item(item1)
    db.put_item(item2)
    db.put_item(item3)

    print(f"\n  同じGSI1で3つの異なるクエリパターン:")
    print(f"  1. STATUS#in_progress → 進行中タスク一覧")
    print(f"  2. MONTHLY#2024-01 → 月別統計")
    print(f"  3. DAILY#2024-01-15 → 日別アクティビティ")

def demonstrate_projection_strategies():
    """プロジェクション戦略"""
    print_section("4. プロジェクション戦略")

    print(f"\n{Fore.GREEN}▶ 3つのプロジェクションタイプ{Style.RESET_ALL}")

    print(f"\n  1. KEYS_ONLY:")
    print(f"     - PKとSKのみをインデックスに含める")
    print(f"     - 最小のストレージコスト")
    print(f"     - 例: 存在確認やカウントのみ必要な場合")

    print(f"\n  2. INCLUDE:")
    print(f"     - 指定した属性のみをインデックスに含める")
    print(f"     - バランスの取れたアプローチ")
    print(f"     - 例: Title, Status, Priority のみ必要")

    print(f"\n  3. ALL:")
    print(f"     - すべての属性をインデックスに含める")
    print(f"     - 最大のストレージコスト")
    print(f"     - テーブルへの追加アクセス不要")

    print(f"\n{Fore.YELLOW}  💡 選択のポイント:")
    print(f"     - クエリで必要な属性を分析")
    print(f"     - ストレージコストとパフォーマンスのトレードオフ")
    print(f"     - 頻繁にアクセスする属性はINCLUDEで指定")

def demonstrate_gsi_write_sharding():
    """GSIでのWrite Sharding"""
    print_section("5. GSIでのWrite Shardingパターン")

    db = DynamoDBClient()

    print(f"\n{Fore.GREEN}▶ ホットパーティション対策{Style.RESET_ALL}")
    print("  同じGSIパーティションキーに書き込みが集中する問題を解決")

    import random

    # シャーディングなし（ホットパーティション発生）
    print(f"\n  ❌ 問題のあるパターン:")
    print(f"     GSI1PK: 'STATUS#active' （全アクティブタスクが同じパーティション）")

    # シャーディングあり（負荷分散）
    print(f"\n  ✅ 改善されたパターン:")
    for i in range(5):
        shard = random.randint(0, 9)  # 0-9のシャード
        sharded_item = {
            'PK': f'TASK#shard{i}',
            'SK': 'DETAIL',
            'Title': f'シャード化されたタスク {i}',
            'Status': 'active',
            'GSI1PK': f'STATUS#active#{shard}',  # シャード番号を追加
            'GSI1SK': datetime.now().isoformat()
        }
        print(f"     GSI1PK: 'STATUS#active#{shard}' （10個のパーティションに分散）")
        db.put_item(sharded_item)

    print(f"\n  📊 クエリ時は全シャードを並列取得:")
    print(f"     Promise.all([0,1,2...9].map(shard => ")
    print(f"       query('STATUS#active#' + shard)")
    print(f"     ))")

def demonstrate_gsi_cost_optimization():
    """GSIのコスト最適化"""
    print_section("6. GSIのコスト最適化テクニック")

    print(f"\n{Fore.GREEN}▶ コスト削減の戦略{Style.RESET_ALL}")

    print(f"\n  1. 最小限のGSI数:")
    print(f"     - インデックスオーバーローディングで再利用")
    print(f"     - 各GSIは追加の書き込みコスト発生")

    print(f"\n  2. 適切なプロジェクション:")
    print(f"     - 不要な属性は含めない")
    print(f"     - KEYS_ONLYで十分な場合は積極的に使用")

    print(f"\n  3. スパースインデックスの活用:")
    print(f"     - 条件に合うアイテムのみインデックス化")
    print(f"     - ストレージとスループットの節約")

    print(f"\n  4. TTLとの組み合わせ:")
    print(f"     - 古いデータは自動削除")
    print(f"     - インデックスからも自動的に削除")

    print(f"\n{Fore.YELLOW}  💰 コスト計算例:")
    print(f"     テーブル: 1M items × $0.25/GB = $X")
    print(f"     GSI1 (ALL): 1M items × $0.25/GB = $X")
    print(f"     GSI2 (INCLUDE): 1M items × $0.15/GB = $0.6X")
    print(f"     GSI3 (KEYS_ONLY): 1M items × $0.05/GB = $0.2X")

def main():
    """メイン処理"""
    print(f"{Fore.MAGENTA}{'=' * 60}")
    print(f"{Fore.MAGENTA}DynamoDB インデックス活用の学習")
    print(f"{Fore.MAGENTA}{'=' * 60}{Style.RESET_ALL}")

    try:
        demonstrate_gsi_basics()
        demonstrate_sparse_index()
        demonstrate_index_overloading()
        demonstrate_projection_strategies()
        demonstrate_gsi_write_sharding()
        demonstrate_gsi_cost_optimization()

        print(f"\n{Fore.GREEN}{'=' * 60}")
        print(f"{Fore.GREEN}✅ インデックス活用パターンの学習完了！")
        print(f"{Fore.GREEN}{'=' * 60}{Style.RESET_ALL}")

        print(f"\n{Fore.CYAN}学習のポイント:")
        print(f"  1. GSIは別のアクセスパターンを実現")
        print(f"  2. スパースインデックスでコスト削減")
        print(f"  3. オーバーローディングで柔軟な設計")
        print(f"  4. プロジェクション戦略でバランス調整")
        print(f"  5. Write Shardingでホットパーティション対策")

        print(f"\n{Fore.YELLOW}次のステップ:")
        print(f"  python src/examples/04_transactions.py")

    except Exception as e:
        print(f"\n{Fore.RED}エラーが発生しました: {e}")

if __name__ == "__main__":
    main()