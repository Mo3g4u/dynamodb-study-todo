# DynamoDB 学習用サンプルコード解説

このディレクトリには、DynamoDBの基礎から応用まで段階的に学習できる5つのサンプルプログラムが含まれています。

## 📚 学習の流れ

各サンプルは前のPhaseで学んだ知識を前提としているため、**順番に実行することを強く推奨**します。

```
Phase 1: 基本操作
    ↓
Phase 2: クエリパターン
    ↓
Phase 3: インデックス活用
    ↓
Phase 4: トランザクション
    ↓
Phase 5: バッチ操作
```

---

## 📖 Phase 1: 基本的なCRUD操作

**ファイル**: `01_basic_operations.py`

**学習目標**: DynamoDBの基本的な4つの操作（CRUD）をマスターする

### 📋 学習内容

#### 1. PutItem - アイテムの作成・上書き

```python
# 基本的な書き込み
db.put_item({
    'PK': 'USER#user123',
    'SK': 'PROFILE',
    'Name': 'テストユーザー',
    'Email': 'test@example.com'
})
```

**学ぶポイント**:
- アイテムの作成方法
- 複雑なデータ構造（ネスト、リスト）の保存
- 上書き動作の理解

#### 2. GetItem - アイテムの取得

```python
# PKとSKで直接取得（最速）
item = db.get_item('USER#user123', 'PROFILE')
```

**学ぶポイント**:
- プライマリキーによる高速取得
- 存在しないアイテムの処理
- 一貫性のある読み込み vs 結果整合性

#### 3. UpdateItem - アイテムの部分更新

```python
# 特定の属性のみ更新
db.update_item(
    pk='USER#user123',
    sk='PROFILE',
    update_expression='SET Email = :email',
    expression_attribute_values={':email': 'new@example.com'}
)
```

**学ぶポイント**:
- 部分更新の効率性
- UpdateExpressionの構文
- アトミックカウンター（ADD操作）
- 属性の追加・削除

#### 4. DeleteItem - アイテムの削除

```python
# アイテムを削除
db.delete_item('USER#user123', 'PROFILE')
```

**学ぶポイント**:
- 削除操作の基本
- 削除されたアイテムの取得
- 条件付き削除

#### 5. 条件付き書き込み（Conditional Writes）

```python
# 存在しない場合のみ作成
db.put_item(
    item,
    condition_expression='attribute_not_exists(PK)'
)

# バージョン番号チェック（楽観的ロック）
db.update_item(
    pk='CONFIG#app',
    sk='SETTINGS',
    update_expression='SET Value = :val, Version = :new_ver',
    condition_expression='Version = :old_ver',
    expression_attribute_values={
        ':val': 'new_value',
        ':old_ver': 1,
        ':new_ver': 2
    }
)
```

**学ぶポイント**:
- データの一意性保証
- Compare and Swap（CAS）パターン
- 楽観的ロッキング
- 競合検出

#### 6. アトミック操作

```python
# カウンターの増減（スレッドセーフ）
db.update_item(
    pk='COUNTER#page',
    sk='STATS',
    update_expression='ADD ViewCount :incr',
    expression_attribute_values={':incr': 1}
)
```

**学ぶポイント**:
- アトミックカウンターの実装
- SET型への要素追加・削除
- 同時実行の安全性

### 🎯 実践例

- ユーザー登録システム
- ページビューカウンター
- 設定値の管理
- 在庫数の管理

### ⚠️ 注意点

- PutItemは既存データを上書きする
- GetItemは最大400KBまで
- UpdateItemの方がPutItemより効率的（部分更新）
- 条件式の失敗は例外をスローする

---

## 🔍 Phase 2: クエリパターン

**ファイル**: `02_query_patterns.py`

**学習目標**: 効率的なデータ取得方法を理解する

### 📋 学習内容

#### 1. Query vs Scan

| 操作 | Query | Scan |
|------|-------|------|
| 検索方法 | PKで絞り込み | 全テーブルスキャン |
| 速度 | 高速 | 低速 |
| コスト | 低い | 高い |
| 用途 | 通常のデータ取得 | 全件検索・分析 |

**Query（推奨）**:
```python
# PKが一致するアイテムを取得
items = db.query(pk='USER#user123')

# PKとSKの範囲で絞り込み
items = db.query(
    pk='PROJECT#proj001',
    sk_begins_with='TASK#'
)
```

**Scan（使用注意）**:
```python
# 全テーブルをスキャン（コスト高）
items = db.scan(
    filter_expression=Attr('Status').eq('active')
)
```

#### 2. キー条件式（KeyConditionExpression）

```python
# パーティションキーのみ
query(PK = 'USER#user123')

# ソートキーのプレフィックス
query(PK = 'USER#user123' AND SK begins_with 'PROJECT#')

# ソートキーの範囲
query(PK = 'TASK#task001' AND SK BETWEEN 'COMMENT#2024-01-01' AND 'COMMENT#2024-12-31')

# ソートキーの比較
query(PK = 'PROJECT#proj001' AND SK > 'TASK#task100')
```

#### 3. フィルター式（FilterExpression）

```python
# クエリ後にフィルター（注意: RCUは消費済み）
items = db.query(
    pk='PROJECT#proj001',
    filter_expression=Attr('Priority').eq('high') & Attr('Status').eq('todo')
)
```

**重要**: フィルターは取得**後**に適用されるため、RCUは消費される

#### 4. ページネーション

```python
# 1ページ目
items, next_key = query_with_pagination(pk='USER#user123', page_size=10)

# 2ページ目
if next_key:
    items, next_key = query_next_page(pk='USER#user123', last_key=next_key)
```

**学ぶポイント**:
- LastEvaluatedKeyの使い方
- 無限スクロールの実装
- メモリ効率的なデータ取得

#### 5. プロジェクション式

```python
# 必要な属性のみ取得してデータ転送量を削減
response = table.query(
    KeyConditionExpression=Key('PK').eq('USER#user123'),
    ProjectionExpression='UserId, Name, Email'
)
```

### 🎯 実践例

- ユーザーのプロジェクト一覧
- プロジェクト内のタスク検索
- タイムライン表示（時系列データ）
- ページネーション付き一覧表示

### 💡 ベストプラクティス

✅ **推奨**:
- Queryを優先的に使用
- KeyConditionExpressionで絞り込み
- ページネーションを実装

❌ **非推奨**:
- Scanの多用（特に大規模テーブル）
- FilterExpressionへの過度な依存
- 全件取得してアプリ側でフィルター

---

## 📇 Phase 3: インデックス活用

**ファイル**: `03_index_usage.py`

**学習目標**: GSI/LSIを使った柔軟なデータアクセスパターンの実現

### 📋 学習内容

#### 1. GSI（Global Secondary Index）の基本

GSIは「別のテーブル」として機能する追加のインデックス。

```python
# GSI1でステータス別にタスクを検索
items = db.query(
    index_name='StatusIndex',
    pk='STATUS#in_progress'
)

# GSI2でユーザーのタスクを期限順に取得
items = db.query(
    index_name='UserTaskIndex',
    pk='USER#user123'
)
```

**GSIの特徴**:
- メインテーブルと異なるPK/SKを持てる
- 非同期で更新される（結果整合性）
- 独自のキャパシティ設定
- いつでも追加・削除可能

#### 2. LSI（Local Secondary Index）の基本

LSIはメインテーブルと同じパーティションキーを持つが、異なるソートキーを持つ。

**LSIの特徴**:
- メインテーブルと同じPKを使用
- テーブル作成時のみ定義可能
- 強い整合性読み込みに対応
- メインテーブルのキャパシティを共有

#### 3. スパースインデックス

特定の条件を持つアイテムのみインデックス化する効率的なパターン。

```python
# 緊急タスクのみGSI1PKを設定
if priority == 'urgent':
    item['GSI1PK'] = 'URGENT#2024'
    item['GSI1SK'] = created_at
# それ以外はGSI属性を持たない → インデックスに含まれない
```

**利点**:
- インデックスサイズの削減
- ストレージコストの削減
- 特定条件のデータの高速検索

#### 4. インデックスオーバーローディング

1つのGSIで複数のアクセスパターンを実現する高度なテクニック。

```python
# パターン1: ステータス別タスク
GSI1PK = 'STATUS#in_progress'
GSI1SK = '2024-01-15'

# パターン2: 月別統計
GSI1PK = 'MONTHLY#2024-01'
GSI1SK = 'PROJECT#proj001'

# パターン3: 日別アクティビティ
GSI1PK = 'DAILY#2024-01-15'
GSI1SK = 'USER#user123'
```

**学ぶポイント**:
- GSIの再利用による効率化
- プレフィックスパターンの活用
- EntityTypeで区別

#### 5. プロジェクション戦略

| タイプ | 含まれる属性 | ストレージ | 用途 |
|--------|------------|-----------|------|
| KEYS_ONLY | PK, SK のみ | 最小 | 存在確認、カウント |
| INCLUDE | 指定属性 | 中 | よく使う属性のみ |
| ALL | すべて | 最大 | 全属性が必要 |

```python
# INCLUDEの例（create_table時）
GlobalSecondaryIndexes=[{
    'IndexName': 'StatusIndex',
    'KeySchema': [...],
    'Projection': {
        'ProjectionType': 'INCLUDE',
        'NonKeyAttributes': ['Title', 'Priority', 'AssignedTo']
    }
}]
```

#### 6. Write Sharding（ホットパーティション対策）

```python
# 問題のある設計
GSI1PK = 'STATUS#active'  # すべてのアクティブタスクが1パーティション

# 改善された設計（10個のパーティションに分散）
shard = random.randint(0, 9)
GSI1PK = f'STATUS#active#{shard}'

# クエリ時は全シャードから取得
all_items = []
for shard in range(10):
    items = query(GSI1PK=f'STATUS#active#{shard}')
    all_items.extend(items)
```

### 🎯 実践例

- ステータス別タスク管理（StatusIndex）
- ユーザー別タスク一覧（UserTaskIndex）
- タグ検索システム
- カテゴリ別商品検索

### 💰 コスト最適化

1. **最小限のGSI数**
   - オーバーローディングで再利用
   - 本当に必要なGSIのみ作成

2. **適切なプロジェクション**
   - KEYS_ONLYで十分な場合はそれを使用
   - 必要な属性のみINCLUDE

3. **スパースインデックス**
   - 全アイテムをインデックス化しない
   - 必要なアイテムのみGSI属性を設定

### ⚠️ 注意点

- GSIの追加・削除は時間がかかる（大規模テーブル）
- GSIは結果整合性（最新データでない可能性）
- LSIは作成後に変更不可
- GSIごとに追加のストレージコスト

---

## 🔄 Phase 4: トランザクション処理

**ファイル**: `04_transactions.py`

**学習目標**: ACID保証が必要な操作の実装方法を学ぶ

### 📋 学習内容

#### 1. TransactWriteItems の基本

最大25アイテムをアトミック（All or Nothing）に操作。

```python
transaction_items = [
    {'Put': {item1}},
    {'Update': {key, update_expression, ...}},
    {'Delete': {key}},
    {'ConditionCheck': {key, condition_expression}}
]

db.transact_write_items(transaction_items)
```

**ACID特性**:
- **Atomicity（原子性）**: すべて成功 or すべて失敗
- **Consistency（一貫性）**: データの整合性を保証
- **Isolation（分離性）**: 他のトランザクションから隔離
- **Durability（永続性）**: コミット後は永続化

#### 2. 在庫管理システムの実装

```python
# 在庫チェック付き注文処理
[
    {
        'Update': {
            'Key': {'PK': 'PRODUCT#prod001', 'SK': 'INVENTORY'},
            'UpdateExpression': 'SET Stock = Stock - :qty',
            'ConditionExpression': 'Stock >= :qty',  # 在庫不足時は失敗
            'ExpressionAttributeValues': {':qty': 2}
        }
    },
    {
        'Put': {
            'PK': 'ORDER#order123',
            'SK': 'DETAIL',
            'Quantity': 2,
            'Status': 'confirmed'
        }
    }
]
```

**学ぶポイント**:
- 在庫の減算と注文の作成を同時に実行
- 在庫不足の場合は両方ロールバック
- データの不整合を防止

#### 3. 銀行振込のシミュレーション

```python
# 口座A → 口座B へ送金
[
    {
        'Update': {
            'Key': {'PK': 'ACCOUNT#A', 'SK': 'BALANCE'},
            'UpdateExpression': 'SET Balance = Balance - :amount',
            'ConditionExpression': 'Balance >= :amount'
        }
    },
    {
        'Update': {
            'Key': {'PK': 'ACCOUNT#B', 'SK': 'BALANCE'},
            'UpdateExpression': 'SET Balance = Balance + :amount'
        }
    },
    {
        'Put': {
            'PK': 'TRANSFER#txn123',
            'SK': 'RECORD',
            'FromAccount': 'A',
            'ToAccount': 'B',
            'Amount': 3000
        }
    }
]
```

**学ぶポイント**:
- 複数アカウントの同時更新
- 送金履歴の記録
- 残高不足時の全体ロールバック

#### 4. 楽観的ロック（Optimistic Locking）

バージョン番号を使った同時更新の制御。

```python
# ドキュメントの更新
{
    'Update': {
        'Key': {'PK': 'DOC#doc123', 'SK': 'CONTENT'},
        'UpdateExpression': 'SET Content = :content, Version = :new_ver',
        'ConditionExpression': 'Version = :current_ver',
        'ExpressionAttributeValues': {
            ':content': '更新内容',
            ':current_ver': 5,  # 期待するバージョン
            ':new_ver': 6
        }
    }
}
```

**学ぶポイント**:
- バージョン不一致の検出
- 同時更新による競合の防止
- 失敗時の再取得と再試行

#### 5. 複数エンティティの整合性保証

```python
# プロジェクト削除時に関連データも削除
[
    {'Delete': {'PK': 'PROJECT#proj001', 'SK': 'INFO'}},
    {'Delete': {'PK': 'PROJECT#proj001', 'SK': 'TASK#task001'}},
    {'Delete': {'PK': 'TASK#task001', 'SK': 'DETAIL'}},
    {'Delete': {'PK': 'USER#user123', 'SK': 'PROJECT#proj001'}}
]
```

**学ぶポイント**:
- 関連データの一括削除
- 孤立データの防止
- データの整合性維持

### 🎯 実践例

- ECサイトの注文処理
- 銀行システムの送金処理
- チケット予約システム
- ドキュメント編集の競合管理

### 📊 制限事項

| 項目 | 制限 |
|------|------|
| 最大アイテム数 | 25アイテム/トランザクション |
| 最大データサイズ | 4MB/トランザクション |
| 同一アイテムへの操作 | 1回のみ |
| リージョン | 同一リージョンのみ |
| コスト | 通常の書き込みの2倍のWCU |

### 💡 ベストプラクティス

✅ **推奨**:
- トランザクションサイズは最小限に
- べき等性を考慮した設計
- バージョン管理で楽観的ロック
- エラーハンドリングとリトライ

❌ **非推奨**:
- 単一アイテム更新でのトランザクション使用
- 大量データの一括処理（25件制限）
- トランザクション内での複雑なロジック

---

## 📦 Phase 5: バッチ操作

**ファイル**: `05_batch_operations.py`

**学習目標**: 大量データの効率的な処理方法を習得する

### 📋 学習内容

#### 1. BatchWriteItem - 一括書き込み

最大25アイテムを一度に書き込み。

```python
items = [
    {'PK': 'BATCH#001', 'SK': f'ITEM#{i:03d}', 'Value': i}
    for i in range(25)
]

db.batch_write_items(items, operation='put')
```

**特徴**:
- 個別書き込みより高速（数倍）
- ネットワークラウンドトリップの削減
- スループットの向上

**パフォーマンス比較**:
```
個別書き込み: 25件 = 2.5秒
バッチ書き込み: 25件 = 0.5秒（5倍高速）
```

#### 2. BatchGetItem - 一括取得

最大100アイテムを一度に取得。

```python
keys = [
    {'PK': f'USER#{i}', 'SK': 'PROFILE'}
    for i in range(100)
]

items = db.batch_get_items(keys)
```

**特徴**:
- 最大100アイテム
- 最大16MBまで
- 異なるテーブルからも取得可能

#### 3. 大量データの処理（100件以上）

```python
total_items = 250
batch_size = 25

for batch_num in range(0, total_items, batch_size):
    batch = items[batch_num:batch_num + batch_size]
    db.batch_write_items(batch)
```

**学ぶポイント**:
- バッチ分割の実装
- 進捗管理
- スループット計測

#### 4. バッチ削除

```python
keys_to_delete = [
    {'PK': f'TEMP#{i}', 'SK': 'DATA'}
    for i in range(20)
]

db.batch_write_items(keys_to_delete, operation='delete')
```

#### 5. エラーハンドリングとリトライ

バッチ操作は部分的に失敗する可能性がある。

```python
def batch_write_with_retry(items, max_retries=3):
    unprocessed = items
    retry_count = 0

    while unprocessed and retry_count < max_retries:
        if retry_count > 0:
            # Exponential Backoff + Jitter
            wait_time = (2 ** retry_count) * 0.1 + random.uniform(0, 0.1)
            time.sleep(wait_time)

        try:
            response = db.batch_write_items(unprocessed)
            # 実際にはUnprocessedItemsをチェックして再試行
            unprocessed = response.get('UnprocessedItems', [])
        except Exception as e:
            retry_count += 1
            if retry_count >= max_retries:
                raise
```

**学ぶポイント**:
- Exponential Backoff（指数バックオフ）
- Jitter（ランダム遅延）の追加
- UnprocessedItemsの処理
- 最大リトライ回数の設定

### 🎯 実践例

- データマイグレーション
- ログデータの一括投入
- レポート生成時の大量読み込み
- キャッシュウォームアップ

### 📊 パフォーマンス比較

| 操作 | 10件の処理時間 | 相対速度 |
|------|---------------|---------|
| 個別操作 | 1.5秒 | 1x（基準） |
| バッチ操作 | 0.3秒 | 5x高速 |
| トランザクション | 0.5秒 | 3x高速 |

### 💡 ベストプラクティス

✅ **推奨**:
1. **バッチサイズの最適化**
   - データサイズに応じて調整（目安: 16KB/バッチ）

2. **パーティション分散**
   - 異なるパーティションキーに分散
   - ホットパーティションの回避

3. **エラーハンドリング**
   - UnprocessedItemsのチェック
   - リトライロジックの実装

4. **レート制限**
   - 段階的なスループット増加
   - ThrottlingErrorsの監視

❌ **非推奨**:
- 同じパーティションへの集中書き込み
- エラー処理の省略
- 無制限のバッチ投入

### 💰 コスト考慮

```
コスト = 処理アイテム数 × WCU/RCU単価

例: 1,000件のバッチ書き込み
- 1件 = 1KB = 1 WCU
- 1,000件 = 1,000 WCU
- コスト = 1,000 WCU × 単価
```

**注意**: 失敗したアイテムもキャパシティを消費する

### ⚠️ 制限事項

| 項目 | BatchWriteItem | BatchGetItem |
|------|----------------|--------------|
| 最大アイテム数 | 25 | 100 |
| 最大リクエストサイズ | 16MB | 16MB |
| 条件付き書き込み | 不可 | N/A |
| トランザクション | 不可 | N/A |
| 同一アイテムへの複数操作 | 不可 | N/A |

---

## 🎓 学習の進め方

### 1. 順番に実行

```bash
# Phase 1から順番に
python src/examples/01_basic_operations.py
python src/examples/02_query_patterns.py
python src/examples/03_index_usage.py
python src/examples/04_transactions.py
python src/examples/05_batch_operations.py
```

### 2. コードを読む

- 各サンプルのコメントを確認
- 実装パターンを理解
- なぜそのように書いているかを考える

### 3. 実験する

- パラメータを変更して実行
- エラーケースを試す
- パフォーマンスを計測

### 4. 応用する

- 自分のユースケースに適用
- 組み合わせて使う
- 最適化を試みる

---

## 📚 参考資料

### AWS公式ドキュメント

- [DynamoDB Developer Guide](https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/)
- [DynamoDB Best Practices](https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/best-practices.html)
- [NoSQL Design for DynamoDB](https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/bp-general-nosql-design.html)

### 学習リソース

- `../DynamoDBStudy/` - 体系的な学習ガイド
- `../README.md` - プロジェクト全体の説明
- AWS Well-Architected Framework

---

## 💡 よくある質問

### Q1: どのPhaseから始めればいい？

**A**: Phase 1から順番に実行してください。後のPhaseは前の知識を前提としています。

### Q2: エラーが出た場合は？

**A**: 以下を確認してください：
1. DynamoDB Localが起動しているか（`docker-compose ps`）
2. テーブルが作成されているか（`python setup/create_tables.py`）
3. サンプルデータが投入されているか（`python setup/seed_data.py`）

### Q3: 本番環境での使用は？

**A**: これらのサンプルは学習用です。本番環境では以下を追加してください：
- エラーハンドリングの強化
- ロギング
- メトリクス監視
- セキュリティ対策
- コスト最適化

### Q4: パフォーマンスが遅い場合は？

**A**: 以下を確認してください：
- DynamoDB Localのリソース
- ネットワーク遅延
- バッチサイズの調整
- インデックスの有無

---

## 🚀 次のステップ

すべてのサンプルを実行したら：

1. **実践プロジェクトの構築**
   - 学んだパターンを組み合わせる
   - 実際のユースケースで試す

2. **AWS公式ガイドの深掘り**
   - より高度なパターンの学習
   - パフォーマンスチューニング

3. **NoSQL Workbenchの活用**
   - データモデルの視覚化
   - クエリのテスト

4. **本番環境への適用**
   - CloudWatchでの監視設定
   - Auto Scalingの設定
   - バックアップ戦略の構築

頑張ってください！🎉