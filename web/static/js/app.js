class TaxiAdminPanel {
    constructor() {
        this.currentFilter = 'all';
        this.currentProblemId = null;
        this.filterOptions = {};
        this.init();
    }

    init() {
        this.loadStats();
        this.loadProblems();
        this.loadFilterOptions();
        this.setupEventListeners();

        // Автообновление каждые 30 секунд
        setInterval(() => {
            this.loadStats();
            this.loadProblems();
        }, 30000);
    }

    setupEventListeners() {
        // Фильтры по статусу
        document.querySelectorAll('[data-filter]').forEach(btn => {
            btn.addEventListener('click', (e) => {
                document.querySelectorAll('[data-filter]').forEach(b => b.classList.remove('active'));
                e.target.classList.add('active');
                this.currentFilter = e.target.dataset.filter;
                this.loadProblems();
            });
        });

        // Кнопка обновления
        document.getElementById('refresh-btn').addEventListener('click', () => {
            this.loadStats();
            this.loadProblems();
        });

        // Кнопка создания заявки
        document.getElementById('create-problem-btn').addEventListener('click', () => {
            this.showCreateProblemModal();
        });

        // Применение фильтров
        document.getElementById('apply-filters').addEventListener('click', () => {
            this.applyAdvancedFilters();
        });

        // Сброс фильтров
        document.getElementById('clear-filters').addEventListener('click', () => {
            this.clearFilters();
        });

        // Создание заявки
        document.getElementById('submit-problem-btn').addEventListener('click', () => {
            this.createProblem();
        });

        // Добавление комментария
        document.getElementById('add-comment-form').addEventListener('submit', (e) => {
            e.preventDefault();
            this.addComment();
        });

        // Кнопки модального окна заявки
        document.getElementById('resolve-btn').addEventListener('click', () => this.updateProblemStatus('решено'));
        document.getElementById('activate-btn').addEventListener('click', () => this.updateProblemStatus('актуально'));
        document.getElementById('delete-btn').addEventListener('click', () => this.deleteProblem());
    }

    async loadFilterOptions() {
        try {
            const response = await fetch('/api/filter-options');
            this.filterOptions = await response.json();
            this.populateFilterOptions();
        } catch (error) {
            console.error('Error loading filter options:', error);
        }
    }

    populateFilterOptions() {
        // Заполняем фильтр машин
        const carSelect = document.getElementById('filter-car');
        carSelect.innerHTML = '<option value="">Все машины</option>';
        this.filterOptions.cars.forEach(car => {
            const option = document.createElement('option');
            option.value = car;
            option.textContent = car;
            carSelect.appendChild(option);
        });

        // Заполняем фильтр водителей
        const driverSelect = document.getElementById('filter-driver');
        driverSelect.innerHTML = '<option value="">Все водители</option>';
        this.filterOptions.drivers.forEach(driver => {
            const option = document.createElement('option');
            option.value = driver;
            option.textContent = driver;
            driverSelect.appendChild(option);
        });
    }

    async loadStats() {
        try {
            const response = await fetch('/api/stats');
            const stats = await response.json();

            document.getElementById('total-problems').textContent = stats.total;
            document.getElementById('active-problems').textContent = stats.active;
            document.getElementById('resolved-problems').textContent = stats.resolved;
            document.getElementById('resolved-percentage').textContent = stats.resolved_percentage + '%';
        } catch (error) {
            console.error('Error loading stats:', error);
        }
    }

    async loadProblems() {
        try {
            const response = await fetch(`/api/problems?status=${this.currentFilter}`);
            const problems = await response.json();
            this.renderProblems(problems);
        } catch (error) {
            console.error('Error loading problems:', error);
        }
    }

    async applyAdvancedFilters() {
        const filters = {
            car: document.getElementById('filter-car').value,
            driver: document.getElementById('filter-driver').value,
            problem_type: document.getElementById('filter-problem-type').value,
            date_from: document.getElementById('filter-date-from').value,
            date_to: document.getElementById('filter-date-to').value
        };

        // Строим URL с параметрами
        const params = new URLSearchParams();
        Object.entries(filters).forEach(([key, value]) => {
            if (value) params.append(key, value);
        });

        try {
            const response = await fetch(`/api/problems?${params}`);
            const problems = await response.json();
            this.renderProblems(problems);
        } catch (error) {
            console.error('Error applying filters:', error);
        }
    }

    clearFilters() {
        document.getElementById('filter-car').value = '';
        document.getElementById('filter-driver').value = '';
        document.getElementById('filter-problem-type').value = '';
        document.getElementById('filter-date-from').value = '';
        document.getElementById('filter-date-to').value = '';
        this.loadProblems();
    }

    renderProblems(problems) {
        const container = document.getElementById('problems-list');

        if (problems.length === 0) {
            container.innerHTML = `
                <div class="alert alert-info">
                    <i class="fas fa-info-circle"></i> Нет заявок для отображения
                </div>
            `;
            return;
        }

        container.innerHTML = problems.map(problem => `
            <div class="card mb-3 problem-card ${problem.status === 'решено' ? 'resolved' : ''}" 
                 onclick="adminPanel.showProblemDetails(${problem.id})" style="cursor: pointer;">
                <div class="card-body">
                    <div class="d-flex justify-content-between align-items-start">
                        <div>
                            <h5 class="card-title">
                                ${problem.car_brand} ${problem.car_number}
                                <span class="badge ${problem.status === 'актуально' ? 'bg-warning' : 'bg-success'} status-badge">
                                    ${problem.status === 'актуально' ? 'АКТУАЛЬНО' : 'РЕШЕНО'}
                                </span>
                            </h5>
                            <h6 class="card-subtitle mb-2 text-muted">
                                <i class="fas fa-user"></i> ${problem.driver_name}
                            </h6>
                            <p class="card-text">
                                <strong>${problem.problem_type}:</strong> ${problem.description}
                            </p>
                            <small class="text-muted">
                                <i class="fas fa-clock"></i> Создана: ${new Date(problem.created_at).toLocaleString()}
                            </small>
                            ${problem.resolved_at ? `
                                <br><small class="text-success">
                                    <i class="fas fa-check"></i> Решена: ${new Date(problem.resolved_at).toLocaleString()}
                                </small>
                            ` : ''}
                        </div>
                        <div>
                            <span class="badge bg-primary">#${problems.indexOf(problem) + 1}</span>
                        </div>
                    </div>
                </div>
            </div>
        `).join('');
    }

    async showProblemDetails(problemId) {
        this.currentProblemId = problemId;

        try {
            const response = await fetch(`/api/problems/${problemId}`);
            const problem = await response.json();

            document.getElementById('modal-problem-id').textContent = problem.id;

            const detailsHtml = `
                <div class="row">
                    <div class="col-md-6">
                        <p><strong>Водитель:</strong> ${problem.driver_name}</p>
                        <p><strong>Автомобиль:</strong> ${problem.car_brand} ${problem.car_number}</p>
                        <p><strong>Тип проблемы:</strong> ${problem.problem_type}</p>
                    </div>
                    <div class="col-md-6">
                        <p><strong>Статус:</strong> 
                            <span class="badge ${problem.status === 'актуально' ? 'bg-warning' : 'bg-success'}">
                                ${problem.status === 'актуально' ? 'АКТУАЛЬНО' : 'РЕШЕНО'}
                            </span>
                        </p>
                        <p><strong>Создана:</strong> ${new Date(problem.created_at).toLocaleString()}</p>
                        ${problem.resolved_at ? `
                            <p><strong>Решена:</strong> ${new Date(problem.resolved_at).toLocaleString()}</p>
                        ` : ''}
                    </div>
                </div>
                <div class="row mt-3">
                    <div class="col-12">
                        <p><strong>Описание:</strong></p>
                        <div class="alert alert-light">${problem.description}</div>
                    </div>
                </div>
            `;

            document.getElementById('modal-problem-details').innerHTML = detailsHtml;

            // Загружаем комментарии
            await this.loadComments(problemId);

            // Показываем/скрываем кнопки в зависимости от статуса
            document.getElementById('resolve-btn').style.display = problem.status === 'актуально' ? 'block' : 'none';
            document.getElementById('activate-btn').style.display = problem.status === 'решено' ? 'block' : 'none';

            const modal = new bootstrap.Modal(document.getElementById('problemModal'));
            modal.show();

        } catch (error) {
            console.error('Error loading problem details:', error);
            alert('Ошибка при загрузке деталей заявки');
        }
    }

    async loadComments(problemId) {
        try {
            const response = await fetch(`/api/problems/${problemId}/comments`);
            const data = await response.json();
            document.getElementById('modal-comments').innerHTML = data.comments_html;

            // Добавляем обработчики для кнопок удаления комментариев
            document.querySelectorAll('.delete-comment').forEach(btn => {
                btn.addEventListener('click', (e) => {
                    e.stopPropagation();
                    const commentId = btn.dataset.commentId;
                    this.deleteComment(commentId);
                });
            });
        } catch (error) {
            console.error('Error loading comments:', error);
            document.getElementById('modal-comments').innerHTML = '<p class="text-danger">Ошибка загрузки комментариев</p>';
        }
    }

    async addComment() {
        const author = document.getElementById('comment-author').value;
        const commentText = document.getElementById('comment-text').value;

        if (!author || !commentText) {
            alert('Заполните все поля');
            return;
        }

        try {
            const response = await fetch(`/api/problems/${this.currentProblemId}/comments`, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({
                    author: author,
                    comment_text: commentText
                })
            });

            if (response.ok) {
                // Очищаем форму
                document.getElementById('comment-author').value = '';
                document.getElementById('comment-text').value = '';

                // Перезагружаем комментарии
                await this.loadComments(this.currentProblemId);
            } else {
                alert('Ошибка при добавлении комментария');
            }
        } catch (error) {
            console.error('Error adding comment:', error);
            alert('Ошибка при добавлении комментария');
        }
    }

    async deleteComment(commentId) {
        if (!confirm('Удалить этот комментарий?')) return;

        try {
            const response = await fetch(`/api/comments/${commentId}`, {
                method: 'DELETE'
            });

            if (response.ok) {
                await this.loadComments(this.currentProblemId);
            } else {
                alert('Ошибка при удалении комментария');
            }
        } catch (error) {
            console.error('Error deleting comment:', error);
            alert('Ошибка при удалении комментария');
        }
    }

    showCreateProblemModal() {
        const modal = new bootstrap.Modal(document.getElementById('createProblemModal'));
        modal.show();
    }

    async createProblem() {
        const formData = {
            car_brand: document.getElementById('new-car-brand').value,
            car_number: document.getElementById('new-car-number').value,
            problem_type: document.getElementById('new-problem-type').value,
            description: document.getElementById('new-description').value,
            driver_name: document.getElementById('new-driver-name').value || 'Администратор'
        };

        // Проверяем обязательные поля
        if (!formData.car_brand || !formData.car_number || !formData.problem_type || !formData.description) {
            alert('Заполните все обязательные поля');
            return;
        }

        try {
            const response = await fetch('/api/problems/create', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify(formData)
            });

            const result = await response.json();

            if (result.success) {
                // Закрываем модальное окно
                const modal = bootstrap.Modal.getInstance(document.getElementById('createProblemModal'));
                modal.hide();

                // Очищаем форму
                document.getElementById('create-problem-form').reset();

                // Обновляем данные
                this.loadStats();
                this.loadProblems();

                alert(`Заявка #${result.problem_id} успешно создана!`);
            } else {
                alert('Ошибка при создании заявки: ' + result.error);
            }
        } catch (error) {
            console.error('Error creating problem:', error);
            alert('Ошибка при создании заявки');
        }
    }

    async updateProblemStatus(newStatus) {
        if (!this.currentProblemId) return;

        try {
            const response = await fetch(`/api/problems/${this.currentProblemId}/status`, {
                method: 'PUT',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({ status: newStatus })
            });

            if (response.ok) {
                const modal = bootstrap.Modal.getInstance(document.getElementById('problemModal'));
                modal.hide();

                this.loadStats();
                this.loadProblems();

                alert(`Заявка #${this.currentProblemId} успешно обновлена!`);
            } else {
                alert('Ошибка при обновлении заявки');
            }
        } catch (error) {
            console.error('Error updating problem status:', error);
            alert('Ошибка при обновлении заявки');
        }
    }

    async deleteProblem() {
        if (!this.currentProblemId || !confirm('Вы уверены, что хотите удалить эту заявку?')) {
            return;
        }

        try {
            const response = await fetch(`/api/problems/${this.currentProblemId}`, {
                method: 'DELETE'
            });

            if (response.ok) {
                const modal = bootstrap.Modal.getInstance(document.getElementById('problemModal'));
                modal.hide();

                this.loadStats();
                this.loadProblems();

                alert('Заявка успешно удалена!');
            } else {
                alert('Ошибка при удалении заявки');
            }
        } catch (error) {
            console.error('Error deleting problem:', error);
            alert('Ошибка при удалении заявки');
        }
    }
}

// Инициализация при загрузке страницы
const adminPanel = new TaxiAdminPanel();