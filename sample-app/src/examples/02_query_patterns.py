#!/usr/bin/env python3
"""
02. クエリパターン
DynamoDBの様々なクエリパターンを学習するサンプルコード
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from repository.dynamodb_client import DynamoDBClient
from services.query_patterns import QueryPatterns
from datetime import datetime, timedelta
from colorama import init, Fore, Style
from tabulate import tabulate

# カラー出力の初期化
init(autoreset=True)

def print_section(title: str):
    """セクションタイトルを表示"""
    print(f"\n{Fore.CYAN}{'=' * 60}")
    print(f"{Fore.CYAN}{title}")
    print(f"{Fore.CYAN}{'=' * 60}{Style.RESET_ALL}")

def print_query_result(items: list, attributes: list = None):
    """クエリ結果をテーブル形式で表示"""
    if not items:
        print(f"{Fore.YELLOW}  結果: 0件{Style.RESET_ALL}")
        return

    # 表示する属性を決定
    if not attributes:
        attributes = ['PK', 'SK', 'EntityType']

    # テーブルデータを作成
    table_data = []
    for item in items[:5]:  # 最大5件表示
        row = []
        for attr in attributes:
            value = item.get(attr, '-')
            # 長い値は省略
            if isinstance(value, str) and len(value) > 30:
                value = value[:27] + '...'
            row.append(value)
        table_data.append(row)

    print(f"\n{Fore.YELLOW}  結果: {len(items)}件（最大5件表示）{Style.RESET_ALL}")
    print(tabulate(table_data, headers=attributes, tablefmt='grid'))

def demonstrate_basic_queries():
    """基本的なクエリパターンのデモ"""
    print_section("1. 基本的なクエリパターン")

    qp = QueryPatterns()

    # パーティションキーのみのクエリ
    print(f"\n{Fore.GREEN}▶ パーティションキーのみのクエリ{Style.RESET_ALL}")
    items = qp.query_with_partition_key_only('USER#user001')
    print_query_result(items, ['PK', 'SK', 'EntityType', 'Name'])

    # ソートキープレフィックスのクエリ
    print(f"\n{Fore.GREEN}▶ ソートキープレフィックスでのクエリ{Style.RESET_ALL}")
    items = qp.query_with_sort_key_prefix('PROJECT#proj001', 'TASK#')
    print_query_result(items, ['PK', 'SK', 'Title', 'Status'])

def demonstrate_gsi_queries():
    """GSIを使用したクエリのデモ"""
    print_section("2. GSIを使用したクエリ")

    qp = QueryPatterns()

    # StatusIndexでのクエリ
    print(f"\n{Fore.GREEN}▶ GSI（StatusIndex）でステータス別タスク取得{Style.RESET_ALL}")
    items = qp.query_gsi_by_status('in_progress')
    print_query_result(items, ['TaskId', 'Title', 'Status', 'Priority'])

    # UserTaskIndexでのクエリ
    print(f"\n{Fore.GREEN}▶ GSI（UserTaskIndex）でユーザー別タスク取得{Style.RESET_ALL}")
    start_date = (datetime.now() - timedelta(days=30)).isoformat()
    end_date = (datetime.now() + timedelta(days=30)).isoformat()
    items = qp.query_gsi_with_sort_key_range('user002', start_date, end_date)
    print_query_result(items, ['TaskId', 'Title', 'AssignedTo', 'DueDate'])

def demonstrate_filter_queries():
    """フィルター式を使用したクエリのデモ"""
    print_section("3. フィルター式を使用したクエリ")

    qp = QueryPatterns()

    print(f"\n{Fore.GREEN}▶ フィルター式付きクエリ（優先度でフィルター）{Style.RESET_ALL}")
    items = qp.query_with_filter('PROJECT#proj001', 'high')
    print_query_result(items, ['PK', 'SK', 'Title', 'Priority'])

    print(f"\n{Fore.YELLOW}⚠️  注意: フィルターは取得後に適用されるため、")
    print(f"   読み込みキャパシティを消費します{Style.RESET_ALL}")

def demonstrate_pagination():
    """ページネーションのデモ"""
    print_section("4. ページネーション")

    qp = QueryPatterns()

    print(f"\n{Fore.GREEN}▶ ページネーション（2件ずつ取得）{Style.RESET_ALL}")

    # 1ページ目
    items, next_key = qp.query_with_pagination('PROJECT#proj001', page_size=2)
    print_query_result(items, ['PK', 'SK', 'EntityType'])

    if next_key:
        print(f"\n{Fore.GREEN}▶ 次ページを取得{Style.RESET_ALL}")
        items, next_key = qp.query_next_page('PROJECT#proj001', next_key, page_size=2)
        print_query_result(items, ['PK', 'SK', 'EntityType'])

def demonstrate_advanced_patterns():
    """高度なクエリパターンのデモ"""
    print_section("5. 高度なクエリパターン")

    qp = QueryPatterns()

    # プロジェクション式
    print(f"\n{Fore.GREEN}▶ プロジェクション式（必要な属性のみ取得）{Style.RESET_ALL}")
    items = qp.query_with_projection('PROJECT#proj001')
    if items:
        print(f"{Fore.YELLOW}  軽量データを取得（TaskId, Title, Status, Priority のみ）")
        print(f"  データ転送量を削減できます{Style.RESET_ALL}")
        print_query_result(items, list(items[0].keys()) if items else [])

def main():
    """メイン処理"""
    print(f"{Fore.MAGENTA}{'=' * 60}")
    print(f"{Fore.MAGENTA}DynamoDB クエリパターンの学習")
    print(f"{Fore.MAGENTA}{'=' * 60}{Style.RESET_ALL}")

    try:
        demonstrate_basic_queries()
        demonstrate_gsi_queries()
        demonstrate_filter_queries()
        demonstrate_pagination()
        demonstrate_advanced_patterns()

        print(f"\n{Fore.GREEN}{'=' * 60}")
        print(f"{Fore.GREEN}✅ すべてのクエリパターンが完了しました！")
        print(f"{Fore.GREEN}{'=' * 60}{Style.RESET_ALL}")

        print(f"\n{Fore.CYAN}学習のポイント:")
        print(f"  1. Query vs Scan: Queryは効率的、Scanはコスト高")
        print(f"  2. GSIの活用: 別のアクセスパターンを実現")
        print(f"  3. フィルター式: 取得後フィルターなので注意")
        print(f"  4. ページネーション: 大量データの分割取得")
        print(f"  5. プロジェクション: 必要な属性のみ取得")

        print(f"\n{Fore.YELLOW}次のステップ:")
        print(f"  python src/examples/03_index_usage.py")

    except Exception as e:
        print(f"\n{Fore.RED}エラーが発生しました: {e}")

if __name__ == "__main__":
    main()