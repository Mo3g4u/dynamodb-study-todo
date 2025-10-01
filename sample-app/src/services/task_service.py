"""
タスクサービス
タスク管理に関するビジネスロジックを実装
"""

from typing import List, Dict, Any, Optional
from datetime import datetime
import uuid
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from repository.dynamodb_client import DynamoDBClient
from models.user import User
from models.project import Project
from models.task import Task
from boto3.dynamodb.conditions import Key, Attr

class TaskService:
    """タスク管理サービス"""

    def __init__(self, db_client: DynamoDBClient = None):
        """
        サービスを初期化

        Args:
            db_client: DynamoDBクライアント
        """
        self.db = db_client or DynamoDBClient()

    # ==================== ユーザー操作 ====================

    def create_user(self, name: str, email: str) -> User:
        """
        新規ユーザーを作成

        Args:
            name: ユーザー名
            email: メールアドレス

        Returns:
            作成されたユーザーオブジェクト
        """
        user = User(
            user_id=f"user{uuid.uuid4().hex[:8]}",
            name=name,
            email=email
        )

        # DynamoDBに保存
        self.db.put_item(
            user.to_dynamodb_item(),
            condition_expression='attribute_not_exists(PK)'
        )

        return user

    def get_user(self, user_id: str) -> Optional[User]:
        """
        ユーザーを取得

        Args:
            user_id: ユーザーID

        Returns:
            ユーザーオブジェクト、存在しない場合はNone
        """
        item = self.db.get_item(f'USER#{user_id}', 'PROFILE')

        if item:
            return User.from_dynamodb_item(item)
        return None

    def update_user(self, user_id: str, name: str = None, email: str = None) -> Optional[User]:
        """
        ユーザー情報を更新

        Args:
            user_id: ユーザーID
            name: 新しい名前（オプション）
            email: 新しいメールアドレス（オプション）

        Returns:
            更新されたユーザーオブジェクト
        """
        update_expressions = []
        expression_values = {}

        if name:
            update_expressions.append('Name = :name')
            expression_values[':name'] = name

        if email:
            update_expressions.append('Email = :email')
            expression_values[':email'] = email

        if update_expressions:
            update_expressions.append('UpdatedAt = :updated_at')
            expression_values[':updated_at'] = datetime.now().isoformat()

            updated_item = self.db.update_item(
                pk=f'USER#{user_id}',
                sk='PROFILE',
                update_expression=f"SET {', '.join(update_expressions)}",
                expression_attribute_values=expression_values
            )

            if updated_item:
                return User.from_dynamodb_item(updated_item)

        return None

    # ==================== プロジェクト操作 ====================

    def create_project(self, name: str, description: str, created_by: str) -> Project:
        """
        新規プロジェクトを作成

        Args:
            name: プロジェクト名
            description: プロジェクトの説明
            created_by: 作成者のユーザーID

        Returns:
            作成されたプロジェクトオブジェクト
        """
        project = Project(
            project_id=f"proj{uuid.uuid4().hex[:8]}",
            name=name,
            description=description,
            created_by=created_by
        )

        # トランザクションでプロジェクトとユーザー関連を同時に作成
        transact_items = [
            {'Put': project.to_dynamodb_item()},
            {'Put': project.create_user_project_link(created_by, 'owner')}
        ]

        self.db.transact_write_items(transact_items)

        return project

    def get_project(self, project_id: str) -> Optional[Project]:
        """
        プロジェクトを取得

        Args:
            project_id: プロジェクトID

        Returns:
            プロジェクトオブジェクト、存在しない場合はNone
        """
        item = self.db.get_item(f'PROJECT#{project_id}', 'INFO')

        if item:
            return Project.from_dynamodb_item(item)
        return None

    def get_user_projects(self, user_id: str) -> List[Dict[str, Any]]:
        """
        ユーザーが参加しているプロジェクト一覧を取得

        Args:
            user_id: ユーザーID

        Returns:
            プロジェクト一覧
        """
        items = self.db.query(
            pk=f'USER#{user_id}',
            sk_begins_with='PROJECT#'
        )

        return items

    # ==================== タスク操作 ====================

    def create_task(self,
                   project_id: str,
                   title: str,
                   description: str,
                   assigned_to: str,
                   priority: str = 'medium',
                   due_date: str = None) -> Task:
        """
        新規タスクを作成

        Args:
            project_id: プロジェクトID
            title: タスクタイトル
            description: タスクの説明
            assigned_to: 担当者のユーザーID
            priority: 優先度
            due_date: 期限（ISO形式の日付文字列）

        Returns:
            作成されたタスクオブジェクト
        """
        task = Task(
            task_id=f"task{uuid.uuid4().hex[:8]}",
            project_id=project_id,
            title=title,
            description=description,
            assigned_to=assigned_to,
            priority=priority,
            due_date=due_date
        )

        # トランザクションでタスクと関連を同時に作成
        transact_items = [
            {'Put': task.to_dynamodb_item()},
            {'Put': task.create_project_task_link()}
        ]

        self.db.transact_write_items(transact_items)

        return task

    def get_task(self, task_id: str) -> Optional[Task]:
        """
        タスクを取得

        Args:
            task_id: タスクID

        Returns:
            タスクオブジェクト、存在しない場合はNone
        """
        item = self.db.get_item(f'TASK#{task_id}', 'DETAIL')

        if item:
            return Task.from_dynamodb_item(item)
        return None

    def update_task_status(self, task_id: str, new_status: str) -> Optional[Task]:
        """
        タスクのステータスを更新

        Args:
            task_id: タスクID
            new_status: 新しいステータス

        Returns:
            更新されたタスクオブジェクト
        """
        now = datetime.now().isoformat()

        # タスク詳細の更新
        updated_item = self.db.update_item(
            pk=f'TASK#{task_id}',
            sk='DETAIL',
            update_expression='SET #status = :status, UpdatedAt = :updated_at, GSI1PK = :gsi1pk',
            expression_attribute_values={
                ':status': new_status,
                ':updated_at': now,
                ':gsi1pk': f'STATUS#{new_status}'
            },
            expression_attribute_names={
                '#status': 'Status'
            }
        )

        if updated_item:
            return Task.from_dynamodb_item(updated_item)
        return None

    def get_tasks_by_status(self, status: str, limit: int = None) -> List[Task]:
        """
        ステータス別にタスクを取得（GSI使用）

        Args:
            status: タスクのステータス
            limit: 取得する最大数

        Returns:
            タスクオブジェクトのリスト
        """
        items = self.db.query(
            index_name='StatusIndex',
            pk=f'STATUS#{status}',
            limit=limit
        )

        return [Task.from_dynamodb_item(item) for item in items]

    def get_user_tasks(self, user_id: str, limit: int = None) -> List[Task]:
        """
        ユーザーに割り当てられたタスク一覧を取得（GSI使用）

        Args:
            user_id: ユーザーID
            limit: 取得する最大数

        Returns:
            タスクオブジェクトのリスト
        """
        items = self.db.query(
            index_name='UserTaskIndex',
            pk=f'USER#{user_id}',
            limit=limit
        )

        return [Task.from_dynamodb_item(item) for item in items]

    def get_project_tasks(self, project_id: str) -> List[Dict[str, Any]]:
        """
        プロジェクト内のタスク一覧を取得

        Args:
            project_id: プロジェクトID

        Returns:
            タスク一覧
        """
        items = self.db.query(
            pk=f'PROJECT#{project_id}',
            sk_begins_with='TASK#'
        )

        return items

    # ==================== コメント操作 ====================

    def add_comment_to_task(self, task_id: str, author: str, text: str) -> Dict[str, Any]:
        """
        タスクにコメントを追加

        Args:
            task_id: タスクID
            author: コメント作成者のユーザーID
            text: コメント内容

        Returns:
            作成されたコメント
        """
        # タスクの存在確認
        task = self.get_task(task_id)
        if not task:
            raise ValueError(f"Task {task_id} not found")

        comment = task.create_comment(author, text)
        self.db.put_item(comment)

        return comment

    def get_task_comments(self, task_id: str) -> List[Dict[str, Any]]:
        """
        タスクのコメント一覧を取得

        Args:
            task_id: タスクID

        Returns:
            コメント一覧（時系列順）
        """
        items = self.db.query(
            pk=f'TASK#{task_id}',
            sk_begins_with='COMMENT#'
        )

        # 時系列順にソート
        items.sort(key=lambda x: x.get('CreatedAt', ''))

        return items

    # ==================== 削除操作 ====================

    def delete_task(self, task_id: str, project_id: str) -> bool:
        """
        タスクを削除

        Args:
            task_id: タスクID
            project_id: プロジェクトID

        Returns:
            削除成功時True
        """
        # トランザクションでタスクと関連を同時に削除
        transact_items = [
            {'Delete': {'PK': f'TASK#{task_id}', 'SK': 'DETAIL'}},
            {'Delete': {'PK': f'PROJECT#{project_id}', 'SK': f'TASK#{task_id}'}}
        ]

        try:
            self.db.transact_write_items(transact_items)
            return True
        except Exception as e:
            print(f"Error deleting task: {e}")
            return False