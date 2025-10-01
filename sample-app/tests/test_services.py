"""
サービスクラスのユニットテスト
"""

import pytest
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from unittest.mock import Mock, MagicMock, patch
from src.services.task_service import TaskService
from src.models.user import User
from src.models.project import Project
from src.models.task import Task
from datetime import datetime

class TestTaskService:
    """TaskServiceのテスト"""

    @pytest.fixture
    def mock_db_client(self):
        """モックのDynamoDBクライアント"""
        return Mock()

    @pytest.fixture
    def task_service(self, mock_db_client):
        """テスト用のTaskServiceインスタンス"""
        return TaskService(db_client=mock_db_client)

    def test_create_user(self, task_service, mock_db_client):
        """ユーザー作成のテスト"""
        # Arrange
        mock_db_client.put_item.return_value = {'ResponseMetadata': {'HTTPStatusCode': 200}}

        # Act
        user = task_service.create_user('Test User', 'test@example.com')

        # Assert
        assert user.name == 'Test User'
        assert user.email == 'test@example.com'
        assert user.user_id.startswith('user')
        mock_db_client.put_item.assert_called_once()

    def test_get_user(self, task_service, mock_db_client):
        """ユーザー取得のテスト"""
        # Arrange
        mock_db_client.get_item.return_value = {
            'UserId': 'user123',
            'Name': 'Test User',
            'Email': 'test@example.com',
            'CreatedAt': '2024-01-01T00:00:00',
            'UpdatedAt': '2024-01-01T00:00:00'
        }

        # Act
        user = task_service.get_user('user123')

        # Assert
        assert user.user_id == 'user123'
        assert user.name == 'Test User'
        mock_db_client.get_item.assert_called_with('USER#user123', 'PROFILE')

    def test_create_project(self, task_service, mock_db_client):
        """プロジェクト作成のテスト"""
        # Arrange
        mock_db_client.transact_write_items.return_value = {'ResponseMetadata': {'HTTPStatusCode': 200}}

        # Act
        project = task_service.create_project(
            name='Test Project',
            description='Test Description',
            created_by='user123'
        )

        # Assert
        assert project.name == 'Test Project'
        assert project.description == 'Test Description'
        assert project.created_by == 'user123'
        assert project.project_id.startswith('proj')
        mock_db_client.transact_write_items.assert_called_once()

    def test_create_task(self, task_service, mock_db_client):
        """タスク作成のテスト"""
        # Arrange
        mock_db_client.transact_write_items.return_value = {'ResponseMetadata': {'HTTPStatusCode': 200}}

        # Act
        task = task_service.create_task(
            project_id='proj123',
            title='Test Task',
            description='Test Description',
            assigned_to='user123',
            priority='high'
        )

        # Assert
        assert task.title == 'Test Task'
        assert task.project_id == 'proj123'
        assert task.assigned_to == 'user123'
        assert task.priority == 'high'
        assert task.task_id.startswith('task')
        mock_db_client.transact_write_items.assert_called_once()

    def test_update_task_status(self, task_service, mock_db_client):
        """タスクステータス更新のテスト"""
        # Arrange
        mock_db_client.update_item.return_value = {
            'TaskId': 'task123',
            'Title': 'Test Task',
            'Status': 'completed',
            'Priority': 'high',
            'ProjectId': 'proj123',
            'AssignedTo': 'user123',
            'Description': 'Test'
        }

        # Act
        updated_task = task_service.update_task_status('task123', 'completed')

        # Assert
        assert updated_task.status == 'completed'
        mock_db_client.update_item.assert_called_once()

    def test_get_tasks_by_status(self, task_service, mock_db_client):
        """ステータス別タスク取得のテスト"""
        # Arrange
        mock_db_client.query.return_value = [
            {
                'TaskId': 'task1',
                'Title': 'Task 1',
                'Status': 'todo',
                'Priority': 'high',
                'ProjectId': 'proj1',
                'AssignedTo': 'user1',
                'Description': 'Test'
            },
            {
                'TaskId': 'task2',
                'Title': 'Task 2',
                'Status': 'todo',
                'Priority': 'medium',
                'ProjectId': 'proj1',
                'AssignedTo': 'user2',
                'Description': 'Test'
            }
        ]

        # Act
        tasks = task_service.get_tasks_by_status('todo')

        # Assert
        assert len(tasks) == 2
        assert all(isinstance(task, Task) for task in tasks)
        assert tasks[0].status == 'todo'
        mock_db_client.query.assert_called_with(
            index_name='StatusIndex',
            pk='STATUS#todo',
            limit=None
        )

    def test_add_comment_to_task(self, task_service, mock_db_client):
        """タスクへのコメント追加のテスト"""
        # Arrange
        # get_taskのモック
        with patch.object(task_service, 'get_task') as mock_get_task:
            mock_task = Task(
                task_id='task123',
                project_id='proj123',
                title='Test Task',
                description='Test',
                assigned_to='user123'
            )
            mock_get_task.return_value = mock_task
            mock_db_client.put_item.return_value = {'ResponseMetadata': {'HTTPStatusCode': 200}}

            # Act
            comment = task_service.add_comment_to_task('task123', 'user456', 'Test comment')

            # Assert
            assert comment['Author'] == 'user456'
            assert comment['Text'] == 'Test comment'
            assert 'COMMENT#' in comment['SK']
            mock_db_client.put_item.assert_called_once()

    def test_delete_task(self, task_service, mock_db_client):
        """タスク削除のテスト"""
        # Arrange
        mock_db_client.transact_write_items.return_value = {'ResponseMetadata': {'HTTPStatusCode': 200}}

        # Act
        result = task_service.delete_task('task123', 'proj123')

        # Assert
        assert result is True
        mock_db_client.transact_write_items.assert_called_once()

    def test_delete_task_failure(self, task_service, mock_db_client):
        """タスク削除失敗のテスト"""
        # Arrange
        mock_db_client.transact_write_items.side_effect = Exception("Transaction failed")

        # Act
        result = task_service.delete_task('task123', 'proj123')

        # Assert
        assert result is False

if __name__ == "__main__":
    pytest.main([__file__, "-v"])