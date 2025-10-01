"""
クエリパターン実装
DynamoDBの様々なクエリパターンを学習するための実装例
"""

from typing import List, Dict, Any, Optional
from datetime import datetime, timedelta
from boto3.dynamodb.conditions import Key, Attr
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from repository.dynamodb_client import DynamoDBClient

class QueryPatterns:
    """DynamoDBのクエリパターンを実装するクラス"""

    def __init__(self, db_client: DynamoDBClient = None):
        """
        初期化

        Args:
            db_client: DynamoDBクライアント
        """
        self.db = db_client or DynamoDBClient()

    # ==================== 基本的なクエリパターン ====================

    def query_with_partition_key_only(self, pk_value: str) -> List[Dict[str, Any]]:
        """
        パーティションキーのみでクエリ

        Args:
            pk_value: パーティションキー値

        Returns:
            クエリ結果
        """
        print(f"\n📌 クエリパターン: パーティションキーのみ")
        print(f"   PK = '{pk_value}'")

        items = self.db.query(pk=pk_value)

        print(f"   結果: {len(items)} 件")
        return items

    def query_with_sort_key_prefix(self, pk_value: str, sk_prefix: str) -> List[Dict[str, Any]]:
        """
        ソートキーのプレフィックスでクエリ

        Args:
            pk_value: パーティションキー値
            sk_prefix: ソートキーのプレフィックス

        Returns:
            クエリ結果
        """
        print(f"\n📌 クエリパターン: ソートキープレフィックス")
        print(f"   PK = '{pk_value}' AND SK begins_with '{sk_prefix}'")

        items = self.db.query(
            pk=pk_value,
            sk_begins_with=sk_prefix
        )

        print(f"   結果: {len(items)} 件")
        return items

    def query_with_sort_key_range(self, pk_value: str, sk_start: str, sk_end: str) -> List[Dict[str, Any]]:
        """
        ソートキーの範囲でクエリ

        Args:
            pk_value: パーティションキー値
            sk_start: ソートキーの開始値
            sk_end: ソートキーの終了値

        Returns:
            クエリ結果
        """
        print(f"\n📌 クエリパターン: ソートキー範囲")
        print(f"   PK = '{pk_value}' AND SK BETWEEN '{sk_start}' AND '{sk_end}'")

        items = self.db.query(
            key_condition=Key('PK').eq(pk_value) & Key('SK').between(sk_start, sk_end)
        )

        print(f"   結果: {len(items)} 件")
        return items

    # ==================== GSIを使用したクエリ ====================

    def query_gsi_by_status(self, status: str, limit: int = 10) -> List[Dict[str, Any]]:
        """
        GSIを使用してステータス別にクエリ

        Args:
            status: ステータス値
            limit: 取得件数制限

        Returns:
            クエリ結果
        """
        print(f"\n📌 クエリパターン: GSI（StatusIndex）を使用")
        print(f"   GSI1PK = 'STATUS#{status}'")

        items = self.db.query(
            index_name='StatusIndex',
            pk=f'STATUS#{status}',
            limit=limit
        )

        print(f"   結果: {len(items)} 件")
        return items

    def query_gsi_with_sort_key_range(self, user_id: str, start_date: str, end_date: str) -> List[Dict[str, Any]]:
        """
        GSIを使用してユーザーのタスクを期間で絞り込み

        Args:
            user_id: ユーザーID
            start_date: 開始日
            end_date: 終了日

        Returns:
            クエリ結果
        """
        print(f"\n📌 クエリパターン: GSI（UserTaskIndex）で期間指定")
        print(f"   GSI2PK = 'USER#{user_id}' AND GSI2SK BETWEEN '{start_date}' AND '{end_date}'")

        items = self.db.query(
            index_name='UserTaskIndex',
            key_condition=Key('GSI2PK').eq(f'USER#{user_id}') & Key('GSI2SK').between(start_date, end_date)
        )

        print(f"   結果: {len(items)} 件")
        return items

    # ==================== フィルター式を使用したクエリ ====================

    def query_with_filter(self, pk_value: str, priority: str) -> List[Dict[str, Any]]:
        """
        フィルター式を使用したクエリ

        Args:
            pk_value: パーティションキー値
            priority: 優先度フィルター

        Returns:
            クエリ結果
        """
        print(f"\n📌 クエリパターン: フィルター式付きクエリ")
        print(f"   PK = '{pk_value}' AND Priority = '{priority}'")

        items = self.db.query(
            pk=pk_value,
            filter_expression=Attr('Priority').eq(priority)
        )

        print(f"   結果: {len(items)} 件")
        print("   ※フィルターは読み込み後に適用されるため、読み込みキャパシティを消費します")
        return items

    def query_with_multiple_filters(self, pk_value: str, status: str, priority: str) -> List[Dict[str, Any]]:
        """
        複数のフィルター条件を使用したクエリ

        Args:
            pk_value: パーティションキー値
            status: ステータスフィルター
            priority: 優先度フィルター

        Returns:
            クエリ結果
        """
        print(f"\n📌 クエリパターン: 複数フィルター式")
        print(f"   PK = '{pk_value}' AND Status = '{status}' AND Priority = '{priority}'")

        items = self.db.query(
            pk=pk_value,
            filter_expression=Attr('Status').eq(status) & Attr('Priority').eq(priority)
        )

        print(f"   結果: {len(items)} 件")
        return items

    # ==================== スキャンパターン ====================

    def scan_with_filter(self, entity_type: str) -> List[Dict[str, Any]]:
        """
        フィルター付きスキャン（注意：コストが高い操作）

        Args:
            entity_type: エンティティタイプ

        Returns:
            スキャン結果
        """
        print(f"\n⚠️  スキャンパターン: フィルター付きスキャン（高コスト）")
        print(f"   EntityType = '{entity_type}'")

        items = self.db.scan(
            filter_expression=Attr('EntityType').eq(entity_type)
        )

        print(f"   結果: {len(items)} 件")
        print("   ※スキャンは全データを読み込むため、大規模なテーブルでは非推奨")
        return items

    def parallel_scan_simulation(self, total_segments: int = 3, segment: int = 0) -> List[Dict[str, Any]]:
        """
        並列スキャンのシミュレーション

        Args:
            total_segments: 総セグメント数
            segment: 対象セグメント番号

        Returns:
            スキャン結果
        """
        print(f"\n📌 スキャンパターン: 並列スキャン（セグメント {segment}/{total_segments}）")

        # 実際の並列スキャンでは、各セグメントを別スレッドで実行
        items = self.db.table.scan(
            Segment=segment,
            TotalSegments=total_segments
        )

        print(f"   セグメント {segment} の結果: {items['Count']} 件")
        return items.get('Items', [])

    # ==================== 高度なクエリパターン ====================

    def query_sparse_index(self, status: str = 'urgent') -> List[Dict[str, Any]]:
        """
        スパースインデックスの活用例

        Args:
            status: 特定のステータス（urgentタスクなど）

        Returns:
            クエリ結果
        """
        print(f"\n📌 高度なパターン: スパースインデックス")
        print(f"   特定の条件を持つアイテムのみインデックス化")

        # Priority = 'urgent' のタスクのみGSI1に含まれると仮定
        items = self.db.query(
            index_name='StatusIndex',
            filter_expression=Attr('Priority').eq('urgent')
        )

        print(f"   緊急タスク: {len(items)} 件")
        return items

    def query_with_projection(self, pk_value: str) -> List[Dict[str, str]]:
        """
        プロジェクション式を使用した属性の選択取得

        Args:
            pk_value: パーティションキー値

        Returns:
            必要な属性のみを含む結果
        """
        print(f"\n📌 高度なパターン: プロジェクション式")
        print(f"   必要な属性のみ取得してデータ転送量を削減")

        response = self.db.table.query(
            KeyConditionExpression=Key('PK').eq(pk_value),
            ProjectionExpression='TaskId, Title, #status, Priority',
            ExpressionAttributeNames={
                '#status': 'Status'  # 予約語の場合
            }
        )

        items = response.get('Items', [])
        print(f"   結果: {len(items)} 件（軽量データ）")
        return items

    def query_recent_items(self, pk_value: str, days: int = 7) -> List[Dict[str, Any]]:
        """
        最近のアイテムを取得（時系列データの例）

        Args:
            pk_value: パーティションキー値
            days: 過去何日分を取得するか

        Returns:
            最近のアイテム
        """
        print(f"\n📌 時系列パターン: 過去 {days} 日間のアイテム")

        # 日付をソートキーに含む設計を想定
        end_date = datetime.now().isoformat()
        start_date = (datetime.now() - timedelta(days=days)).isoformat()

        items = self.db.query(
            key_condition=Key('PK').eq(pk_value) & Key('SK').between(f'COMMENT#{start_date}', f'COMMENT#{end_date}')
        )

        print(f"   期間: {start_date} ～ {end_date}")
        print(f"   結果: {len(items)} 件")
        return items

    # ==================== ページネーション ====================

    def query_with_pagination(self, pk_value: str, page_size: int = 5) -> tuple:
        """
        ページネーションを使用したクエリ

        Args:
            pk_value: パーティションキー値
            page_size: 1ページあたりのアイテム数

        Returns:
            (アイテムリスト, 次ページのキー)
        """
        print(f"\n📌 ページネーション: {page_size} 件ずつ取得")

        response = self.db.table.query(
            KeyConditionExpression=Key('PK').eq(pk_value),
            Limit=page_size
        )

        items = response.get('Items', [])
        next_key = response.get('LastEvaluatedKey')

        print(f"   1ページ目: {len(items)} 件")
        if next_key:
            print(f"   次ページあり（LastEvaluatedKey: {next_key}）")

        return items, next_key

    def query_next_page(self, pk_value: str, last_key: Dict[str, Any], page_size: int = 5) -> tuple:
        """
        次ページを取得

        Args:
            pk_value: パーティションキー値
            last_key: 前回のLastEvaluatedKey
            page_size: 1ページあたりのアイテム数

        Returns:
            (アイテムリスト, 次ページのキー)
        """
        print(f"\n📌 ページネーション: 次ページ取得")

        response = self.db.table.query(
            KeyConditionExpression=Key('PK').eq(pk_value),
            Limit=page_size,
            ExclusiveStartKey=last_key
        )

        items = response.get('Items', [])
        next_key = response.get('LastEvaluatedKey')

        print(f"   取得: {len(items)} 件")
        if next_key:
            print(f"   さらに次ページあり")

        return items, next_key