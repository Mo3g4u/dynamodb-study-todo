#!/usr/bin/env python3
"""
05. バッチ操作
DynamoDBのバッチ処理を学習するサンプルコード
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from repository.dynamodb_client import DynamoDBClient
from datetime import datetime, timedelta
from colorama import init, Fore, Style
import uuid
import time
import random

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

def demonstrate_batch_write():
    """BatchWriteItemの基本"""
    print_section("1. BatchWriteItem - 大量データの一括書き込み")

    db = DynamoDBClient()

    print_operation("25件のテストデータを一括作成")

    # バッチ書き込み用のアイテムを生成
    batch_id = uuid.uuid4().hex[:8]
    items = []

    for i in range(25):
        items.append({
            'PK': f'BATCH#{batch_id}',
            'SK': f'ITEM#{i:03d}',
            'BatchId': batch_id,
            'ItemNumber': i,
            'Value': f'Test Value {i}',
            'CreatedAt': datetime.now().isoformat(),
            'RandomScore': random.randint(1, 100)
        })

    start_time = time.time()

    try:
        db.batch_write_items(items, operation='put')
        elapsed = time.time() - start_time

        print_result(f"一括書き込み成功")
        print(f"  ✅ 25件のアイテムを作成")
        print(f"  ⏱️  実行時間: {elapsed:.3f}秒")
        print(f"  📊 平均: {elapsed/25*1000:.1f}ms/アイテム")
        print(f"  Batch ID: {batch_id}")

    except Exception as e:
        print_result(f"{Fore.RED}一括書き込み失敗")
        print(f"  エラー: {str(e)[:100]}")

    # 個別書き込みとの比較
    print_operation("比較: 個別書き込みで25件作成")

    individual_batch_id = uuid.uuid4().hex[:8]
    start_time = time.time()

    for i in range(25):
        db.put_item({
            'PK': f'INDIVIDUAL#{individual_batch_id}',
            'SK': f'ITEM#{i:03d}',
            'ItemNumber': i,
            'Value': f'Individual Value {i}',
            'CreatedAt': datetime.now().isoformat()
        })

    elapsed_individual = time.time() - start_time

    print_result(f"個別書き込み完了")
    print(f"  ⏱️  実行時間: {elapsed_individual:.3f}秒")
    print(f"  📊 平均: {elapsed_individual/25*1000:.1f}ms/アイテム")
    print(f"\n  💡 バッチ処理は約{elapsed_individual/elapsed:.1f}倍高速！")

def demonstrate_batch_get():
    """BatchGetItemの基本"""
    print_section("2. BatchGetItem - 複数アイテムの一括取得")

    db = DynamoDBClient()

    print_operation("サンプルデータの準備")

    # 取得用のデータを作成
    test_keys = []
    for i in range(10):
        key = f'key{i:03d}'
        db.put_item({
            'PK': f'BATCHGET#{key}',
            'SK': 'DATA',
            'KeyId': key,
            'Value': f'Batch Get Test {i}',
            'Category': random.choice(['A', 'B', 'C']),
            'Score': random.randint(1, 100)
        })
        test_keys.append({'PK': f'BATCHGET#{key}', 'SK': 'DATA'})

    print(f"  10件のテストデータを作成")

    # バッチ取得
    print_operation("10件を一括取得")

    start_time = time.time()
    items = db.batch_get_items(test_keys)
    elapsed = time.time() - start_time

    print_result(f"一括取得成功")
    print(f"  ✅ {len(items)}件のアイテムを取得")
    print(f"  ⏱️  実行時間: {elapsed:.3f}秒")
    print(f"  📊 平均: {elapsed/len(items)*1000:.1f}ms/アイテム")

    # カテゴリ別集計
    categories = {}
    for item in items:
        cat = item.get('Category', 'Unknown')
        categories[cat] = categories.get(cat, 0) + 1

    print(f"\n  📊 カテゴリ別集計:")
    for cat, count in sorted(categories.items()):
        print(f"     {cat}: {count}件")

def demonstrate_large_batch():
    """大量データのバッチ処理"""
    print_section("3. 大量データのバッチ処理（100件以上）")

    db = DynamoDBClient()

    print_operation("250件のデータを25件ずつバッチ処理")

    total_items = 250
    batch_size = 25
    batch_count = (total_items + batch_size - 1) // batch_size

    project_id = f"bulk{uuid.uuid4().hex[:8]}"

    start_time = time.time()
    total_written = 0

    for batch_num in range(batch_count):
        batch_items = []
        start_idx = batch_num * batch_size
        end_idx = min(start_idx + batch_size, total_items)

        for i in range(start_idx, end_idx):
            batch_items.append({
                'PK': f'BULK#{project_id}',
                'SK': f'RECORD#{i:05d}',
                'ProjectId': project_id,
                'RecordNumber': i,
                'Status': random.choice(['active', 'pending', 'completed']),
                'Priority': random.choice(['low', 'medium', 'high']),
                'Value': random.randint(1, 1000),
                'CreatedAt': (datetime.now() + timedelta(seconds=i)).isoformat()
            })

        db.batch_write_items(batch_items, operation='put')
        total_written += len(batch_items)

        # 進捗表示
        progress = (batch_num + 1) / batch_count * 100
        print(f"  進捗: {progress:.0f}% ({total_written}/{total_items}件)", end='\r')

    elapsed = time.time() - start_time

    print(f"\n")
    print_result(f"大量データ書き込み完了")
    print(f"  ✅ {total_written}件のアイテムを作成")
    print(f"  📦 {batch_count}バッチで処理")
    print(f"  ⏱️  実行時間: {elapsed:.3f}秒")
    print(f"  ⚡ スループット: {total_written/elapsed:.1f}アイテム/秒")

def demonstrate_batch_delete():
    """バッチ削除"""
    print_section("4. BatchDelete - 一括削除")

    db = DynamoDBClient()

    print_operation("削除用のテストデータ作成")

    delete_batch_id = uuid.uuid4().hex[:8]
    delete_items = []

    for i in range(20):
        item = {
            'PK': f'DELETE#{delete_batch_id}',
            'SK': f'ITEM#{i:03d}',
            'ItemNumber': i,
            'Status': 'to_be_deleted'
        }
        db.put_item(item)
        delete_items.append({'PK': item['PK'], 'SK': item['SK']})

    print(f"  20件のテストデータを作成")

    # バッチ削除
    print_operation("20件を一括削除")

    start_time = time.time()
    db.batch_write_items(delete_items, operation='delete')
    elapsed = time.time() - start_time

    print_result(f"一括削除成功")
    print(f"  ✅ 20件のアイテムを削除")
    print(f"  ⏱️  実行時間: {elapsed:.3f}秒")

    # 削除確認
    remaining = db.query(pk=f'DELETE#{delete_batch_id}')
    print(f"  確認: 残存アイテム数 = {len(remaining)}件")

def demonstrate_error_handling():
    """バッチ処理のエラーハンドリング"""
    print_section("5. エラーハンドリングとリトライ戦略")

    db = DynamoDBClient()

    print_operation("部分的失敗のシミュレーション")

    print(f"\n{Fore.YELLOW}💡 BatchWriteItemの特徴:{Style.RESET_ALL}")
    print(f"  - 一部のアイテムが失敗しても他は成功")
    print(f"  - UnprocessedItemsで失敗したアイテムを返す")
    print(f"  - リトライ処理の実装が必要")

    print(f"\n{Fore.YELLOW}📋 推奨されるリトライ戦略:{Style.RESET_ALL}")
    print(f"  1. Exponential Backoff（指数バックオフ）")
    print(f"     - 1回目: 100ms待機")
    print(f"     - 2回目: 200ms待機")
    print(f"     - 3回目: 400ms待機")
    print(f"  2. Jitter（ランダム遅延）の追加")
    print(f"     - 複数クライアントの衝突を避ける")
    print(f"  3. 最大リトライ回数の設定（通常3-5回）")

    # リトライロジックの例
    print_operation("リトライロジックの実装例")

    def batch_write_with_retry(db, items, max_retries=3):
        """リトライ機能付きバッチ書き込み"""
        unprocessed = items
        retry_count = 0

        while unprocessed and retry_count < max_retries:
            if retry_count > 0:
                # Exponential Backoff + Jitter
                wait_time = (2 ** retry_count) * 0.1 + random.uniform(0, 0.1)
                print(f"  🔄 リトライ {retry_count}/{max_retries} (待機: {wait_time:.2f}秒)")
                time.sleep(wait_time)

            try:
                db.batch_write_items(unprocessed, operation='put')
                unprocessed = []  # 成功
                print(f"  ✅ バッチ書き込み成功")
            except Exception as e:
                # 本来はUnprocessedItemsをチェックして再試行
                retry_count += 1
                if retry_count >= max_retries:
                    print(f"  ❌ 最大リトライ回数到達")
                    raise

        return len(items)

    # テストデータで実行
    test_items = [
        {
            'PK': f'RETRY#test',
            'SK': f'ITEM#{i:03d}',
            'Value': f'Test {i}'
        }
        for i in range(5)
    ]

    try:
        count = batch_write_with_retry(db, test_items)
        print_result(f"{count}件の書き込み完了")
    except Exception as e:
        print_result(f"{Fore.RED}書き込み失敗")

def demonstrate_batch_best_practices():
    """バッチ処理のベストプラクティス"""
    print_section("6. バッチ処理のベストプラクティス")

    print(f"\n{Fore.YELLOW}✅ ベストプラクティス:{Style.RESET_ALL}")

    print(f"\n  1. バッチサイズの最適化")
    print(f"     ❌ 悪い例: 常に最大の25件でバッチ")
    print(f"     ✅ 良い例: データサイズに応じて調整（目安: 16KB/バッチ）")

    print(f"\n  2. パーティション分散")
    print(f"     ❌ 悪い例: すべて同じパーティションキー")
    print(f"     ✅ 良い例: 異なるパーティションに分散")

    print(f"\n  3. エラーハンドリング")
    print(f"     ❌ 悪い例: エラーを無視")
    print(f"     ✅ 良い例: UnprocessedItemsをチェックしてリトライ")

    print(f"\n  4. スループット管理")
    print(f"     ❌ 悪い例: 無制限にバッチ投入")
    print(f"     ✅ 良い例: レート制限を実装")

    print(f"\n  5. モニタリング")
    print(f"     - ThrottledRequestsメトリクスを監視")
    print(f"     - UserErrorsメトリクスを監視")
    print(f"     - SystemErrorsメトリクスを監視")

    print(f"\n{Fore.YELLOW}⚠️  注意点:{Style.RESET_ALL}")
    print(f"  - BatchWriteItemは同一アイテムへの複数操作不可")
    print(f"  - 条件付き書き込みは不可（トランザクションを使用）")
    print(f"  - BatchGetItemは最大100アイテム")
    print(f"  - BatchWriteItemは最大25アイテム")

    print(f"\n{Fore.YELLOW}💰 コスト考慮:{Style.RESET_ALL}")
    print(f"  - バッチ操作でもアイテム単位でWCU/RCUを消費")
    print(f"  - 失敗したアイテムもキャパシティを消費")
    print(f"  - プロビジョニングモードでは事前計算が重要")

def demonstrate_performance_comparison():
    """パフォーマンス比較"""
    print_section("7. パフォーマンス比較: バッチ vs 個別 vs トランザクション")

    db = DynamoDBClient()

    test_count = 10
    test_id = uuid.uuid4().hex[:8]

    # 1. 個別書き込み
    print_operation(f"個別書き込み（{test_count}件）")
    start = time.time()
    for i in range(test_count):
        db.put_item({
            'PK': f'PERF#{test_id}',
            'SK': f'INDIVIDUAL#{i:03d}',
            'Method': 'individual',
            'Value': i
        })
    time_individual = time.time() - start
    print(f"  ⏱️  {time_individual:.3f}秒 ({time_individual/test_count*1000:.1f}ms/アイテム)")

    # 2. バッチ書き込み
    print_operation(f"バッチ書き込み（{test_count}件）")
    batch_items = [
        {
            'PK': f'PERF#{test_id}',
            'SK': f'BATCH#{i:03d}',
            'Method': 'batch',
            'Value': i
        }
        for i in range(test_count)
    ]
    start = time.time()
    db.batch_write_items(batch_items, operation='put')
    time_batch = time.time() - start
    print(f"  ⏱️  {time_batch:.3f}秒 ({time_batch/test_count*1000:.1f}ms/アイテム)")

    # 3. トランザクション書き込み
    print_operation(f"トランザクション書き込み（{test_count}件）")
    txn_items = [
        {
            'Put': {
                'PK': f'PERF#{test_id}',
                'SK': f'TRANSACTION#{i:03d}',
                'Method': 'transaction',
                'Value': i
            }
        }
        for i in range(test_count)
    ]
    start = time.time()
    db.transact_write_items(txn_items)
    time_txn = time.time() - start
    print(f"  ⏱️  {time_txn:.3f}秒 ({time_txn/test_count*1000:.1f}ms/アイテム)")

    # 結果サマリー
    print(f"\n{Fore.CYAN}📊 パフォーマンス比較結果:{Style.RESET_ALL}")
    print(f"  個別書き込み:        {time_individual:.3f}秒 (基準)")
    print(f"  バッチ書き込み:      {time_batch:.3f}秒 ({time_individual/time_batch:.1f}x高速)")
    print(f"  トランザクション:    {time_txn:.3f}秒 ({time_individual/time_txn:.1f}x高速)")

    print(f"\n{Fore.YELLOW}💡 選択のガイドライン:{Style.RESET_ALL}")
    print(f"  - 大量データの投入: バッチ処理")
    print(f"  - ACID保証が必要: トランザクション")
    print(f"  - 単一アイテム操作: 個別操作")
    print(f"  - 関連データの整合性: トランザクション")

def main():
    """メイン処理"""
    print(f"{Fore.MAGENTA}{'=' * 60}")
    print(f"{Fore.MAGENTA}DynamoDB バッチ操作の学習")
    print(f"{Fore.MAGENTA}{'=' * 60}{Style.RESET_ALL}")

    try:
        demonstrate_batch_write()
        demonstrate_batch_get()
        demonstrate_large_batch()
        demonstrate_batch_delete()
        demonstrate_error_handling()
        demonstrate_batch_best_practices()
        demonstrate_performance_comparison()

        print(f"\n{Fore.GREEN}{'=' * 60}")
        print(f"{Fore.GREEN}✅ バッチ操作の学習完了！")
        print(f"{Fore.GREEN}{'=' * 60}{Style.RESET_ALL}")

        print(f"\n{Fore.CYAN}学習のポイント:")
        print(f"  1. BatchWriteItem: 最大25アイテムを一括書き込み")
        print(f"  2. BatchGetItem: 最大100アイテムを一括取得")
        print(f"  3. エラーハンドリング: リトライ戦略の実装")
        print(f"  4. パフォーマンス: 個別操作の数倍高速")
        print(f"  5. コスト効率: 大量データ処理に最適")

        print(f"\n{Fore.YELLOW}🎓 学習完了！")
        print(f"  DynamoDBの基本から応用まで、すべてのサンプルを実行しました。")
        print(f"  次は実際のアプリケーションで実践してみましょう！")

    except Exception as e:
        print(f"\n{Fore.RED}エラーが発生しました: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()