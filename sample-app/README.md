# DynamoDB学習用タスク管理システム

このプロジェクトは、DynamoDBの基本概念から応用パターンまでを段階的に学習できるサンプルアプリケーションです。

## 📚 プロジェクト概要

タスク管理システムを題材に、以下のDynamoDBの重要な概念を実践的に学習します：

- **NoSQL設計パターン**: 単一テーブル設計、階層的キー構造
- **アクセスパターンファースト設計**: クエリパターンに基づいたテーブル設計
- **インデックス戦略**: GSI/LSIの効果的な活用
- **トランザクション処理**: ACID保証を必要とする操作の実装
- **バッチ処理**: 効率的な一括操作

## 🏗️ アーキテクチャ

### テーブル設計

#### 単一テーブル設計の採用

このアプリケーションでは、DynamoDBのベストプラクティスである**単一テーブル設計**を採用しています。

```
Table: TaskManagement
----------------------------------------
PK (Partition Key)     | SK (Sort Key)           | Attributes
-----------------------|------------------------|------------------
USER#user123          | PROFILE                | name, email, created_at
USER#user123          | PROJECT#proj001        | project_name, status
PROJECT#proj001       | INFO                   | name, description, created_by
PROJECT#proj001       | TASK#task001          | title, status, priority
TASK#task001          | DETAIL                | description, due_date, assigned_to
TASK#task001          | COMMENT#2024-01-20#01 | comment_text, author
```

#### なぜこのような設計にしているのか？

##### 1. **単一テーブル設計のメリット**

**リレーショナルDBとの違い:**
- **リレーショナルDB**: Users、Projects、Tasksの3テーブルに分割してJOINで結合
- **DynamoDB**: 1つのテーブルにすべてのエンティティを格納

**利点:**
- ✅ **単一のクエリで関連データを取得**: JOINが不要
- ✅ **トランザクションの簡素化**: 同一テーブル内なので整合性を保ちやすい
- ✅ **コスト削減**: 複数テーブルへのアクセスが不要
- ✅ **スケーラビリティ**: パーティション分散が効率的

##### 2. **階層的キー構造の理由**

**PKとSKにプレフィックスを使用:**
```
USER#user123    | PROFILE           → ユーザー情報
USER#user123    | PROJECT#proj001   → ユーザーのプロジェクト関連
PROJECT#proj001 | INFO              → プロジェクト情報
PROJECT#proj001 | TASK#task001     → プロジェクト内のタスク
TASK#task001    | DETAIL            → タスク詳細
TASK#task001    | COMMENT#2024-01   → タスクのコメント（時系列）
```

**この設計により実現できること:**

1. **効率的な1対多の関係表現**
   ```python
   # ユーザーの全プロジェクトを1クエリで取得
   query(PK='USER#user123', SK begins_with 'PROJECT#')

   # プロジェクト内の全タスクを1クエリで取得
   query(PK='PROJECT#proj001', SK begins_with 'TASK#')

   # タスクの全コメントを時系列順に取得
   query(PK='TASK#task001', SK begins_with 'COMMENT#')
   ```

2. **エンティティの識別**
   - PKの接頭辞（USER#、PROJECT#、TASK#）でエンティティタイプを判別
   - SKで関連データや詳細情報を区別

3. **データの局所性**
   - 関連するデータが同じパーティションに配置される
   - 読み込み効率が向上（ホットデータのキャッシュ効果）

##### 3. **隣接リストパターン（Adjacency List Pattern）**

このテーブル設計は、DynamoDB公式推奨の「隣接リストパターン」に基づいています。

```
USER#user123 → PROJECT#proj001  （ユーザーとプロジェクトの関連）
PROJECT#proj001 → TASK#task001  （プロジェクトとタスクの関連）
```

**メリット:**
- 多対多の関係を効率的に表現
- 双方向のクエリが可能（ユーザー→プロジェクト、プロジェクト→タスク）
- JOINを使わずに関連データを取得

##### 4. **時系列データの管理**

コメントのSKに日時を含める設計:
```
TASK#task001 | COMMENT#2024-01-20#001
TASK#task001 | COMMENT#2024-01-21#001
TASK#task001 | COMMENT#2024-01-21#002
```

**利点:**
- 自動的に時系列でソートされる
- 特定期間のコメント取得が容易
- ページネーションが簡単

### GSIの設計とその理由

#### GSI1 (StatusIndex): ステータス別のタスク検索

```
GSI1PK: STATUS#<status>    （例: STATUS#todo, STATUS#in_progress）
GSI1SK: <created_at>        （作成日時）
```

**なぜ必要か？**
- メインテーブルのPKは`TASK#taskId`なので、ステータス別の検索ができない
- 「すべてのTODOタスク」「完了済みタスク」を取得する要件に対応

**使用例:**
```python
# 進行中のタスクを作成日順に取得
query(IndexName='StatusIndex',
      GSI1PK='STATUS#in_progress',
      SortOrder='ASC')
```

**設計のポイント:**
- GSI1SKに作成日時を使うことで、古い順・新しい順の並び替えが可能
- スパースインデックスとしても活用可能（特定ステータスのみインデックス化）

#### GSI2 (UserTaskIndex): ユーザー別のタスク管理

```
GSI2PK: USER#<user_id>     （例: USER#user001）
GSI2SK: <due_date>          （期限日）
```

**なぜ必要か？**
- メインテーブルでは「特定ユーザーに割り当てられた全タスク」を効率的に取得できない
- 「自分のタスク一覧」「期限が近いタスク」を取得する要件に対応

**使用例:**
```python
# ユーザーのタスクを期限順に取得
query(IndexName='UserTaskIndex',
      GSI2PK='USER#user001',
      SortOrder='ASC')  # 期限が近い順

# 特定期間のタスクを取得
query(IndexName='UserTaskIndex',
      GSI2PK='USER#user001',
      GSI2SK between '2024-01-01' and '2024-01-31')
```

**設計のポイント:**
- GSI2SKに期限を使うことで、緊急度順のソートが可能
- 期限切れタスクの検出が容易

### アクセスパターンファースト設計

この設計は、以下のアクセスパターンを最初に定義してから構築されています：

| アクセスパターン | 実装方法 |
|----------------|---------|
| ユーザー情報取得 | `GetItem(PK=USER#userId, SK=PROFILE)` |
| ユーザーの全プロジェクト | `Query(PK=USER#userId, SK begins_with PROJECT#)` |
| プロジェクト内の全タスク | `Query(PK=PROJECT#projId, SK begins_with TASK#)` |
| タスク詳細取得 | `GetItem(PK=TASK#taskId, SK=DETAIL)` |
| ステータス別タスク | `Query(IndexName=StatusIndex, GSI1PK=STATUS#status)` |
| ユーザーの担当タスク | `Query(IndexName=UserTaskIndex, GSI2PK=USER#userId)` |
| タスクのコメント履歴 | `Query(PK=TASK#taskId, SK begins_with COMMENT#)` |

**重要:** DynamoDBではスキーマを先に決めるのではなく、**必要なクエリパターンを先に定義**してからテーブル構造を設計します。これが「NoSQL設計の第一原則」です。

## 🚀 セットアップ

### 前提条件

- Docker & Docker Compose
- Python 3.9以上
- pip (Pythonパッケージマネージャー)

### 1. DynamoDB Localの起動

```bash
# Docker Composeでローカル環境を起動
docker-compose up -d

# 起動確認
curl http://localhost:8000
```

### 2. Python環境のセットアップ

```bash
# 仮想環境の作成と有効化
python -m venv venv

# Mac/Linux
source venv/bin/activate

# Windows
venv\Scripts\activate

# 依存関係のインストール
pip install -r requirements.txt
```

### 3. テーブルとサンプルデータの作成

```bash
# テーブル作成
python setup/create_tables.py

# サンプルデータの投入
python setup/seed_data.py
```

## 📖 学習ガイド

### Phase 1: 基本操作（初級）

```bash
# 1. 基本的なCRUD操作を学ぶ
python src/examples/01_basic_operations.py
```

- PutItem、GetItem、UpdateItem、DeleteItemの基本
- 条件付き書き込み（Conditional Writes）
- アトミックカウンター

### Phase 2: クエリパターン（中級）

```bash
# 2. クエリとスキャンの使い分け
python src/examples/02_query_patterns.py
```

- Query vs Scan の違い
- フィルター式の活用
- ページネーション処理

### Phase 3: インデックス活用（中級）

```bash
# 3. GSI/LSIの効果的な使い方
python src/examples/03_index_usage.py
```

- グローバルセカンダリインデックス（GSI）の設計
- スパースインデックスの活用
- インデックスオーバーローディング

### Phase 4: トランザクション（上級）

```bash
# 4. トランザクション処理の実装
python src/examples/04_transactions.py
```

- TransactWriteItems による複数項目の一括更新
- ACID保証の実現
- 楽観的ロック（Optimistic Locking）

### Phase 5: バッチ処理（上級）

```bash
# 5. 効率的なバッチ操作
python src/examples/05_batch_operations.py
```

- BatchWriteItem による大量データの投入
- BatchGetItem による複数項目の取得
- エラーハンドリングとリトライ戦略

## 🔍 主なアクセスパターン

1. **ユーザー管理**
   - ユーザープロフィールの取得/更新
   - ユーザーの全プロジェクト一覧

2. **プロジェクト管理**
   - プロジェクト情報の取得/更新
   - プロジェクト内の全タスク一覧

3. **タスク操作**
   - タスクの作成/更新/削除
   - ステータス別タスク検索（GSI1使用）
   - ユーザー別タスク一覧（GSI2使用）
   - 期限順タスクの取得

4. **コメント機能**
   - タスクへのコメント追加
   - コメント履歴の時系列表示

## 🧪 テストの実行

```bash
# ユニットテストの実行
pytest tests/

# カバレッジレポート付きテスト
pytest tests/ --cov=src --cov-report=html
```

## 📚 ディレクトリ構成

```
sample-app/
├── README.md                # このファイル
├── requirements.txt         # Python依存関係
├── docker-compose.yml       # DynamoDB Local設定
├── setup/
│   ├── create_tables.py    # テーブル作成スクリプト
│   └── seed_data.py        # サンプルデータ投入
├── src/
│   ├── models/             # データモデル定義
│   ├── repository/         # DynamoDB接続層
│   ├── services/           # ビジネスロジック層
│   └── examples/           # 学習用サンプルコード
└── tests/                  # テストコード
```

## 🎯 学習のポイント

### 1. NoSQL設計の基本原則

- **アクセスパターンファースト**: スキーマ設計前にクエリパターンを明確化
- **単一テーブル設計**: 関連データを1つのテーブルに集約
- **階層的キー設計**: PKとSKを使った効率的なデータ構造

### 2. パフォーマンス最適化

- **ホットパーティション対策**: Write Shardingの実装
- **適切なインデックス設計**: 必要最小限のGSI/LSI
- **プロジェクション戦略**: 必要な属性のみをインデックスに含める

### 3. コスト最適化

- **読み込み/書き込みキャパシティの適切な設定**
- **オンデマンドモード vs プロビジョンドモード の選択**
- **TTL（Time to Live）による自動データ削除**

## 📝 参考資料

- [DynamoDB Developer Guide](https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/)
- [DynamoDB Best Practices](https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/best-practices.html)
- [NoSQL Design for DynamoDB](https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/bp-general-nosql-design.html)
- [AWS Well-Architected Framework](https://aws.amazon.com/architecture/well-architected/)

## 🤝 トラブルシューティング

### DynamoDB Localが起動しない場合

```bash
# Dockerが起動しているか確認
docker ps

# ポート8000が使用されていないか確認
lsof -i :8000

# ログを確認
docker-compose logs dynamodb-local
```

### boto3接続エラーの場合

```bash
# AWS CLIの設定を確認
aws configure list

# ダミーのクレデンシャルを設定
aws configure set aws_access_key_id dummy
aws configure set aws_secret_access_key dummy
aws configure set region us-east-1
```

## 📄 ライセンス

このプロジェクトは学習目的で作成されています。自由に使用・改変してください。