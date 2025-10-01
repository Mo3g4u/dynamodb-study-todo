"""
プロジェクトモデル
DynamoDBのアイテム構造を定義
"""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional, Dict, Any

@dataclass
class Project:
    """プロジェクトエンティティ"""
    project_id: str
    name: str
    description: str
    created_by: str
    status: str = 'active'  # active, completed, archived, planning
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
        return {
            'PK': f'PROJECT#{self.project_id}',
            'SK': 'INFO',
            'EntityType': 'Project',
            'ProjectId': self.project_id,
            'Name': self.name,
            'Description': self.description,
            'CreatedBy': self.created_by,
            'Status': self.status,
            'CreatedAt': self.created_at,
            'UpdatedAt': self.updated_at
        }

    @classmethod
    def from_dynamodb_item(cls, item: Dict[str, Any]) -> 'Project':
        """DynamoDBアイテムからProjectオブジェクトを作成"""
        return cls(
            project_id=item.get('ProjectId'),
            name=item.get('Name'),
            description=item.get('Description'),
            created_by=item.get('CreatedBy'),
            status=item.get('Status', 'active'),
            created_at=item.get('CreatedAt'),
            updated_at=item.get('UpdatedAt')
        )

    def get_pk(self) -> str:
        """パーティションキーを取得"""
        return f'PROJECT#{self.project_id}'

    def get_sk(self) -> str:
        """ソートキーを取得"""
        return 'INFO'

    def create_user_project_link(self, user_id: str, role: str = 'member') -> Dict[str, Any]:
        """ユーザーとプロジェクトの関連アイテムを作成"""
        return {
            'PK': f'USER#{user_id}',
            'SK': f'PROJECT#{self.project_id}',
            'EntityType': 'UserProject',
            'ProjectId': self.project_id,
            'ProjectName': self.name,
            'Role': role,
            'JoinedAt': datetime.now().isoformat()
        }