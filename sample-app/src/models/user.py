"""
ユーザーモデル
DynamoDBのアイテム構造を定義
"""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional, Dict, Any

@dataclass
class User:
    """ユーザーエンティティ"""
    user_id: str
    name: str
    email: str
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
            'PK': f'USER#{self.user_id}',
            'SK': 'PROFILE',
            'EntityType': 'User',
            'UserId': self.user_id,
            'Name': self.name,
            'Email': self.email,
            'CreatedAt': self.created_at,
            'UpdatedAt': self.updated_at
        }

    @classmethod
    def from_dynamodb_item(cls, item: Dict[str, Any]) -> 'User':
        """DynamoDBアイテムからUserオブジェクトを作成"""
        return cls(
            user_id=item.get('UserId'),
            name=item.get('Name'),
            email=item.get('Email'),
            created_at=item.get('CreatedAt'),
            updated_at=item.get('UpdatedAt')
        )

    def get_pk(self) -> str:
        """パーティションキーを取得"""
        return f'USER#{self.user_id}'

    def get_sk(self) -> str:
        """ソートキーを取得"""
        return 'PROFILE'