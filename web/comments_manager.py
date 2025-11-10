import sqlite3
import os


class CommentsManager:
    def __init__(self):
        self.db_path = "/root/124/shared_db/taxi_bot.db"

    def get_db_connection(self):
        """Подключение к базе данных"""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def add_comment_to_problem(self, problem_id, author, comment_text):
        """Добавляем комментарий к заявке"""
        conn = self.get_db_connection()
        cursor = conn.cursor()

        cursor.execute('''
            INSERT INTO comments (problem_id, author, comment_text)
            VALUES (?, ?, ?)
        ''', (problem_id, author, comment_text))

        conn.commit()
        comment_id = cursor.lastrowid
        conn.close()
        return comment_id

    def get_problem_comments(self, problem_id):
        """Получаем все комментарии заявки"""
        conn = self.get_db_connection()
        cursor = conn.cursor()

        cursor.execute('''
            SELECT * FROM comments 
            WHERE problem_id = ? 
            ORDER BY created_at DESC
        ''', (problem_id,))

        comments = cursor.fetchall()
        conn.close()
        return comments

    def format_comments_for_display(self, problem_id):
        """Форматируем комментарии для отображения"""
        comments = self.get_problem_comments(problem_id)

        if not comments:
            return "<p class='text-muted'>Нет комментариев</p>"

        comments_html = ""
        for comment in comments:
            comments_html += f"""
            <div class="comment-card border rounded p-3 mb-2">
                <div class="d-flex justify-content-between align-items-start">
                    <div>
                        <strong>{comment['author']}</strong>
                        <small class="text-muted ms-2">{comment['created_at']}</small>
                    </div>
                    <button class="btn btn-sm btn-outline-danger delete-comment" 
                            data-comment-id="{comment['id']}">
                        <i class="fas fa-trash"></i>
                    </button>
                </div>
                <p class="mt-2 mb-0">{comment['comment_text']}</p>
            </div>
            """

        return comments_html

    def delete_comment(self, comment_id):
        """Удаляем комментарий"""
        conn = self.get_db_connection()
        cursor = conn.cursor()

        cursor.execute('DELETE FROM comments WHERE id = ?', (comment_id,))
        conn.commit()
        conn.close()