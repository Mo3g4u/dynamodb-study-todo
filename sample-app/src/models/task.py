"""
タスクモデル
DynamoDBのアイテム構造を定義
"""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional, Dict, Any

@dataclass
class Task:
    """タスクエンティティ"""
    task_id: str
    project_id: str
    title: str
    description: str
    assigned_to: str
    status: str = 'todo'  # todo, in_progress, completed, cancelled
    priority: str = 'medium'  # low, medium, high, urgent
    due_date: Optional[str] = None
    created_at: Optional[str] = None
    updated_at: Optional[str] = None

    def __post_init__(self):
        """初期化後の処理"""
        now = datetime.now().isoformat()
        if not self.created_at:
            self.created_at = now
        if not self.updated_at:
            self.updated_at = now

    def to_dynamodb_item(self) -> Dict[str, Any]:
        """DynamoDB用のアイテム形式に変換"""
        item = {
            'PK': f'TASK#{self.task_id}',
            'SK': 'DETAIL',
            'EntityType': 'Task',
            'TaskId': self.task_id,
            'ProjectId': self.project_id,
            'Title': self.title,
            'Description': self.description,
            'AssignedTo': self.assigned_to,
            'Status': self.status,
            'Priority': self.priority,
            'CreatedAt': self.created_at,
            'UpdatedAt': self.updated_at,
            # GSI用の属性
            'GSI1PK': f'STATUS#{self.status}',
            'GSI1SK': self.created_at,
            'GSI2PK': f'USER#{self.assigned_to}',
            'GSI2SK': self.due_date or self.created_at
        }

        if self.due_date:
            item['DueDate'] = self.due_date

        return item

    @classmethod
    def from_dynamodb_item(cls, item: Dict[str, Any]) -> 'Task':
        """DynamoDBアイテムからTaskオブジェクトを作成"""
        return cls(
            task_id=item.get('TaskId'),
            project_id=item.get('ProjectId'),
            title=item.get('Title'),
            description=item.get('Description'),
            assigned_to=item.get('AssignedTo'),
            status=item.get('Status', 'todo'),
            priority=item.get('Priority', 'medium'),
            due_date=item.get('DueDate'),
            created_at=item.get('CreatedAt'),
            updated_at=item.get('UpdatedAt')
        )

    def get_pk(self) -> str:
        """パーティションキーを取得"""
        return f'TASK#{self.task_id}'

    def get_sk(self) -> str:
        """ソートキーを取得"""
        return 'DETAIL'

    def create_project_task_link(self) -> Dict[str, Any]:
        """プロジェクトとタスクの関連アイテムを作成"""
        return {
            'PK': f'PROJECT#{self.project_id}',
            'SK': f'TASK#{self.task_id}',
            'EntityType': 'ProjectTask',
            'TaskId': self.task_id,
            'Title': self.title,
            'Status': self.status,
            'Priority': self.priority,
            'AssignedTo': self.assigned_to,
            'DueDate': self.due_date
        }

    def create_comment(self, author: str, text: str) -> Dict[str, Any]:
        """タスクへのコメントアイテムを作成"""
        now = datetime.now()
        comment_id = f"{now.strftime('%Y-%m-%d')}#{now.strftime('%H%M%S')}"

        return {
            'PK': f'TASK#{self.task_id}',
            'SK': f'COMMENT#{comment_id}',
            'EntityType': 'Comment',
            'CommentId': comment_id,
            'Author': author,
            'Text': text,
            'CreatedAt': now.isoformat()
        }